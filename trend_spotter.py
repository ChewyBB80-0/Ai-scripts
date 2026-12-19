"""
trend_spotter.py
Spots niche-specific viral trends for trend-enabled channels and stages
them through a human approval gate before any video uses one.

Pipeline:
    discover   -> LLM web research (same pattern as trends.py) finds
                  3 rising topics per trend_enabled channel and stages
                  them as PENDING entries in output/trend_queue.json.
    approve    -> a human reviews pending entries and promotes the good
                  ones to APPROVED. Nothing is used until approved.
    pop        -> bot.py (run_once) calls pop_approved_trend() for a
                  channel with "trend_enabled": true and feeds the
                  oldest approved topic into that video as topic_hint,
                  marking it USED.

So the config flag "trend_enabled" in accounts.json is the only switch:
off = channel keeps its current generic topic flow, on = its videos are
topic'd by what trend_spotter staged and a human approved.

Usage:
    python3 trend_spotter.py discover            # stage new pending topics
    python3 trend_spotter.py list                # review pending/approved
    python3 trend_spotter.py approve <account> "<topic>"
    python3 trend_spotter.py pop <account>       # what bot.py calls; manual test

One source on purpose: LLM web search, like trends.py. It reports its own
state (which channel got topics, which failed, why) instead of degrading
quietly -- the silent-fallback lesson from trend_discovery.py.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import config  # noqa: F401  (loads .env; ANTHROPIC_API_KEY)
from accounts import Account, load_accounts

QUEUE_FILE = Path(__file__).parent / "output" / "trend_queue.json"
MAX_PENDING_PER_ACCOUNT = 5
TOPICS_PER_ACCOUNT = 3

_PROMPT = """Research what is trending RIGHT NOW (last 7 days) in this niche:
"{niche}".

Search for topics that are RISING in short-form video (YouTube Shorts,
TikTok, Instagram Reels) in this niche -- the kind a {channel} channel
could make a short video about today. Prefer topics with momentum
(people are searching/talking about them now) that have not yet peaked
in the mainstream.

Respond with ONLY this JSON (no other text):
{{"topics": [{{"topic": "one specific, video-ready topic angle",
               "why": "one line: what the signal is"}}, 3 items]}}

Topics must be specific enough to script a 60-second video from, not
broad categories."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def niche_for(acc: Account) -> str:
    """The niche phrase discover() researches for this channel."""
    parts = []
    cast = getattr(acc, "dialogue_cast", None) or {}
    if cast.get("about"):
        parts.append(cast["about"].split(".")[0].strip())
    tags = [t for t in (acc.yt_tags or ()) if t != "shorts"]
    if tags:
        parts.append(", ".join(tags[:5]))
    if getattr(acc, "genres", None):
        parts.append("story genres: " + ", ".join(acc.genres))
    return "; ".join(parts) or acc.name


def load_queue() -> dict:
    try:
        q = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        if isinstance(q, dict) and isinstance(q.get("entries"), list):
            return q
    except Exception:
        pass
    return {"updated": None, "entries": []}


def save_queue(q: dict) -> None:
    q["updated"] = _now()
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE_FILE.write_text(json.dumps(q, indent=1), encoding="utf-8")


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def discover() -> None:
    import anthropic

    accounts = [a for a in load_accounts()
                if getattr(a, "trend_enabled", False)]
    if not accounts:
        print("discover: no channel has trend_enabled=true in accounts.json "
              "-- nothing to do")
        return
    q = load_queue()
    seen = {_norm(e["topic"]) for e in q["entries"]}
    client = anthropic.Anthropic()

    for acc in accounts:
        niche = niche_for(acc)
        print(f"[{acc.id}] researching niche: {niche[:90]}")
        try:
            r = client.messages.create(
                model="claude-sonnet-5", max_tokens=3000,
                tools=[{"type": "web_search_20260209", "name": "web_search",
                        "max_uses": 4}],
                messages=[{"role": "user",
                           "content": _PROMPT.format(niche=niche,
                                                      channel=acc.name)}],
            )
            if r.stop_reason == "max_tokens":
                raise ValueError("truncated reply -- refusing to parse partial JSON")
            text = "\n".join(b.text for b in r.content
                             if getattr(b, "type", "") == "text")
            s, e = text.find("{"), text.rfind("}")
            if s < 0 or e <= s:
                raise ValueError(f"no JSON in response: {text[:120]!r}")
            topics = json.loads(text[s:e + 1])["topics"]
        except Exception as exc:
            print(f"[{acc.id}] discover FAILED ({exc}) -- queue untouched")
            continue
        added = 0
        for t in topics[:TOPICS_PER_ACCOUNT]:
            topic = str(t.get("topic", "")).strip()
            why = str(t.get("why", "")).strip()
            if not topic or _norm(topic) in seen:
                continue
            seen.add(_norm(topic))
            q["entries"].append({
                "account_id": acc.id, "topic": topic, "why": why,
                "niche": niche[:200], "source": "llm_web_search",
                "status": "pending", "ts": _now(),
            })
            added += 1
        print(f"[{acc.id}] staged {added} pending "
              f"({len([x for x in q['entries'] if x['account_id'] == acc.id
                      and x['status'] == 'pending'])} pending total)")
    # Cap pending per account so the review list stays short: oldest pending
    # for an account beyond the cap is dropped (approved/used survive).
    for acc_id in {e["account_id"] for e in q["entries"]}:
        pend = [e for e in q["entries"]
                if e["account_id"] == acc_id and e["status"] == "pending"]
        for e in pend[:-MAX_PENDING_PER_ACCOUNT]:
            q["entries"].remove(e)
    save_queue(q)


def list_queue() -> None:
    q = load_queue()
    by = {"pending": [], "approved": []}
    for e in q["entries"]:
        by.setdefault(e["status"], []).append(e)
    for status in ("pending", "approved", "used"):
        rows = by.get(status, [])
        if not rows and status != "pending":
            continue
        print(f"\n== {status} ({len(rows)}) ==")
        for e in rows:
            print(f"  [{e['account_id']}] {e['topic']}")
            if e.get("why"):
                print(f"      {e['why']}")
    if not any(by.get(s) for s in ("pending", "approved")):
        print("queue empty -- run discover first")


def approve(account_id: str, topic: str) -> None:
    q = load_queue()
    want = _norm(topic)
    for e in q["entries"]:
        if e["account_id"] == account_id and e["status"] == "pending" \
                and (_norm(e["topic"]) == want or want in _norm(e["topic"])
                     or _norm(e["topic"]) in want):
            e["status"] = "approved"
            save_queue(q)
            print(f"approved [{account_id}]: {e['topic']}")
            return
    print(f"no pending entry for [{account_id}] matching {topic!r} -- "
          f"run 'list' to see what is pending")


def pop_approved_trend(account_id: str) -> str:
    """The oldest APPROVED entry for the account, marked used. "" if none."""
    q = load_queue()
    for e in q["entries"]:
        if e["account_id"] == account_id and e["status"] == "approved":
            e["status"] = "used"
            save_queue(q)
            print(f"trend  used [{account_id}]: {e['topic']}")
            return e["topic"]
    return ""


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    if not args or args[0] == "list":
        list_queue()
    elif args[0] == "discover":
        discover()
    elif args[0] == "approve" and len(args) >= 3:
        approve(args[1], " ".join(args[2:]))
    elif args[0] == "pop" and len(args) >= 2:
        print(pop_approved_trend(args[1]))
    else:
        print(__doc__)
