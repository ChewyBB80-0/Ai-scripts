"""Runs the "In This Town" series by itself: post -> count the A/B votes -> write the next episode -> post it.

bot.py calls step() once an hour. The owner chose no manual approval (2026-12-27), so quality is
checked here instead: three drafts per episode, then an editor pass that picks one, punches it up
and refuses the lot if none is funny, clear and safe for kids.

    python town/series.py --account thisseriesexe --status
    python town/series.py --account thisseriesexe --posted     # "I uploaded the current one by hand"

Everything it writes lives in the account's out_dir, never in the repo:
    town_series.json     current episode, winners so far
    town_episodes/       scripts it wrote
"""
import json, os, random, re, sys
from datetime import datetime, timedelta
from pathlib import Path

TOWN = Path(__file__).resolve().parent
sys.path[:0] = [p for p in (str(TOWN), str(TOWN.parent)) if p not in sys.path]
FIRST = TOWN / "episodes" / "battery_percentage.json"
SCRIPTED = TOWN / "episodes" / "next"      # <slug>_<winner>.json: a hand-written follow-up, used instead of the AI writer
VOTE_HOURS = 22            # a little under a day, so a daily slot does not creep later
MAX_POST_TRIES = 3
MIN_SCORE = 7              # the editor pass scores its own final version; below this it is reworked


# ---------------------------------------------------------------- state
def _read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def load(acc):
    return _read(TOWN.parent / acc.out_dir / "town_series.json", {"current": None, "history": []})


def save(acc, state):
    _write(TOWN.parent / acc.out_dir / "town_series.json", state)


# ---------------------------------------------------------------- votes
def parse_vote(text, options):
    """'a', 'b' or None for one comment. options = (option A text, option B text)."""
    t = " ".join(str(text).split())
    bare = re.sub(r"[^\w\s]", " ", t).strip()
    if re.fullmatch(r"(?:([ab])\s*)+", bare, re.I) and len(set(re.sub(r"\s", "", bare.lower()))) == 1:
        return bare[0].lower()
    m = re.search(r"\b(?:option|team|vote|voting|pick|picking|choose|choosing|going|go with|its|it's|def|definitely)\s+(?:for\s+)?([ab])\b(?!\s+(?:lot|bit|few|good|great|banana)\b)", t, re.I)
    if m:
        return m.group(1).lower()
    m = re.match(r"\W*([AB])(?:\b(?=[\s]*[^\w\s])|\s+(?=\S))", t)       # "B!! do it", "B because...", "A) unplug him"
    if m and not re.match(r"\W*A\s+[a-z]", t):                          # "A banana lol" is a sentence, not a vote
        return m.group(1).lower()
    hits = [k for k, opt in zip("ab", options) if opt.lower() in t.lower()]
    return hits[0] if len(hits) == 1 else None


def tally(comments, options):
    """comments: oldest first [(user, text)]. One vote per person; their latest one counts."""
    votes = {}
    for user, text in comments:
        v = parse_vote(text, options)
        if v:
            votes[user] = v
    return {"a": sum(v == "a" for v in votes.values()), "b": sum(v == "b" for v in votes.values())}


def instagram_comments(acc, caption):
    import requests
    from comment_replies import IG_GRAPH
    if not (acc.ig_user_id and acc.ig_token):
        return []
    r = requests.get(f"{IG_GRAPH}/{acc.ig_user_id}/media", timeout=30,
                     params={"fields": "id,caption", "limit": 25, "access_token": acc.ig_token})
    r.raise_for_status()
    first = caption.strip().splitlines()[0].strip()
    media = next((m["id"] for m in r.json().get("data", []) if (m.get("caption") or "").strip().startswith(first)), None)
    if not media:
        raise LookupError("could not find the last episode on Instagram")
    out, url = [], f"{IG_GRAPH}/{media}/comments"
    params = {"fields": "id,text,username,timestamp", "limit": 50, "access_token": acc.ig_token}
    for _ in range(20):
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        page = r.json()
        out += [(c.get("timestamp", ""), "ig:" + c.get("username", c["id"]), c.get("text", "")) for c in page.get("data", [])]
        url, params = page.get("paging", {}).get("next"), None
        if not url:
            break
    return [(u, t) for _, u, t in sorted(out)]


def youtube_comments(acc, stem):
    import csv
    if not getattr(acc, "yt_enabled", True) or not Path(acc.yt_token).exists() or not Path(acc.post_log).exists():
        return []
    with open(acc.post_log, encoding="utf-8") as f:
        vid = next((r[2] for r in csv.reader(f) if len(r) > 3 and r[1] == stem and r[2] and r[3].startswith("posted")), None)
    if not vid:
        return []
    from youtube_upload import get_authenticated_service
    api = get_authenticated_service(acc.yt_token).commentThreads()
    out, req = [], api.list(part="snippet", videoId=vid, maxResults=100, order="time", textFormat="plainText")
    while req and len(out) < 1000:
        resp = req.execute()
        for item in resp.get("items", []):
            s = item["snippet"]["topLevelComment"]["snippet"]
            out.append((s.get("publishedAt", ""), "yt:" + s.get("authorDisplayName", item["id"]), s.get("textOriginal", "")))
        req = api.list_next(req, resp)
    return [(u, t) for _, u, t in sorted(out)]


def count_votes(acc, cur):
    opts = (cur["vote"]["a"], cur["vote"]["b"])
    return tally(instagram_comments(acc, cur["caption"]) + youtube_comments(acc, Path(cur["video"]).stem), opts)


# ---------------------------------------------------------------- writing
def ask_claude(prompt):
    import anthropic
    r = anthropic.Anthropic().messages.create(model="claude-opus-5-6", max_tokens=12000,
                                              messages=[{"role": "user", "content": prompt}])
    return next(b.text for b in r.content if b.type == "text")


def spoken(ep):
    return " ".join(b["say"] for b in ep["beats"])


def next_prompt(history):
    import write_episode
    last = history[-1]
    cast = (TOWN / "STORY.md").read_text(encoding="utf-8").split("| # |")[0]
    past = "\n".join(f"- {h['title']}: {h['spoken']} Viewers then picked: {h['winner_text']}." for h in history[-4:])
    bar = "\n".join(f"- {spoken(_read(p, None))}" for p in sorted(SCRIPTED.glob("*.json")))
    extra = (
        "\n\nTHIS EPISODE CONTINUES A SERIES, which changes two rules above: the first beat starts with \"You picked\" "
        "and names what the viewers chose, not \"In this town\", and the 'title' is a short funny line about this "
        "episode, not \"In this town\".\n"
        f"{cast}\nSO FAR:\n{past}\n\nVIEWERS PICKED: {last['winner_text']}. Do exactly that, and it must backfire in a "
        "surprising way that makes both new vote options tempting.\n"
        f"THE BAR. These were written by hand. Match how clear and how funny they are, but reuse none of the jokes:\n{bar}\n"
        "What makes them work: one strange cause, then concrete effects you can picture, each worse than the last. "
        "Short plain sentences. The joke is the last word or two. Nothing vague like 'somehow', 'haunted' or 'bad vibes'.\n"
        "WHOSE SIGN IS IT: in calm, shock, fry, win, overload and plugged it is the narrator's own number. In rivals and "
        "flamingo it is Chad's. In jogger it is the jogger's or his pigeon's. crowd and wide show three signs: the narrator, "
        "then two others (crowd: Granny, Chad. wide: Chad, Brad). Keep each number consistent from beat to beat.\n"
        "Be funny and weird. Specific beats generic (\"since Monday\", \"to his mailbox\"). Most sentences under 10 "
        "words. Every line must match what its shot shows, because no other pictures exist. Use at least five "
        "different shots. Harmless only: nobody licks sockets, eats batteries or gets hurt, because kids watch.\n"
        "Set \"fx\": true. A beat may have \"sfx\" (zap, boom, powerdown or pop) and \"shake\": true at the big moment.\n"
        "Also add \"caption\": one funny line for the post, no hashtags.")
    return write_episode.prompt("continue the series") + extra


def parse(raw):
    """The episode in a model's answer, checked. Raises ValueError if it cannot be rendered."""
    import make
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError("no JSON in the answer")
    ep = json.loads(m.group(0))
    try:
        make.check(ep)
        words = len(spoken(ep).split())
    except (AttributeError, KeyError, TypeError) as e:
        raise ValueError(f"wrong structure: {e!r}") from e
    if not ep.get("vote"):
        raise ValueError("the 'vote' is missing")
    if not 45 <= words <= 95:
        raise ValueError(f"{words} spoken words; it must be 60 to 80")
    if len({b["shot"] for b in ep["beats"]}) < 5:
        raise ValueError("use at least five different shots")
    ep["fx"] = True
    return ep


EDITOR = """You are the head writer of this series, and hard to impress. Below are {n} drafts of the same episode.

Pick the funniest, steal the best lines from the others, and punch it up. Then judge it honestly.
- Would a 14-year-old send this to a friend? The first line must hook, the middle must go badly wrong, and the
  twist must be a surprise that still makes sense.
- Cut anything generic, explained, or that needs a second read. Every sentence must be natural English.
- Every line must match the only picture its shot can show.
- It must do what the viewers picked: {winner}.
- Both vote options must be tempting, silly, clearly different, and 24 characters or fewer.
- Reject anything a kid could copy and get hurt, anything mean about real people or groups, brands, politics,
  romance, or gore.

Reply with JSON only: the final episode in the same structure as the drafts, plus "score" (1 to 10 for how funny it
is; 7 means you would post it on your own channel) and "safe" (true or false).

RULES THE DRAFTS WERE WRITTEN TO:
{rules}

DRAFTS:
{drafts}"""


def draft(history, ask=None):
    """Three drafts, one editor. Raises ValueError when nothing is good enough, so the next run tries again."""
    ask, rules, drafts, problem = ask or ask_claude, next_prompt(history), [], "none"
    for _ in range(5):
        try:
            drafts.append(parse(ask(rules + (f"\n\nTake a different angle from these:\n" + "\n".join(spoken(d) for d in drafts) if drafts else ""))))
        except ValueError as e:
            problem = e
        if len(drafts) == 3:
            break
    if not drafts:
        raise ValueError(f"no usable draft: {problem}")
    request = EDITOR.format(n=len(drafts), winner=history[-1]["winner_text"], rules=rules,
                            drafts="\n\n".join(json.dumps(d, ensure_ascii=False) for d in drafts))
    fix = ""
    for _ in range(3):
        try:
            ep = parse(ask(request + fix))
        except ValueError as e:
            fix = f"\n\nYour last answer could not be used: {e}. Reply with corrected JSON only."
            continue
        if ep.pop("safe", False) is not True:
            fix = "\n\nYour last version was not safe for kids. Write a safe one."
        elif float(ep.pop("score", 0) or 0) < MIN_SCORE:
            fix = f"\n\nYour last version was not funny enough. Rework it from scratch:\n{spoken(ep)}"
        else:
            return ep
    raise ValueError("the editor did not approve any version")


def caption_for(acc, ep):
    v = ep["vote"]
    return (f"{ep.get('caption') or ep['title']}\n\nA) {v['a']}\nB) {v['b']}\n"
            f"Comment A or B. The winner happens next episode.\n\n{acc.ig_hashtags}")


# ---------------------------------------------------------------- one hourly step
def prepare(acc, ep, slug, render=None):
    """Render a draft and return it as the new current episode."""
    out = TOWN.parent / acc.out_dir
    path = out / "town_episodes" / f"{slug}.json"
    _write(path, ep)
    video = out / f"town_{slug}.mp4"
    if render is None:
        from make import render
    render(path, video)
    caption = caption_for(acc, ep)
    (out / f"{video.stem}_caption.txt").write_text(caption, encoding="utf-8")
    return {"slug": slug, "status": "ready", "title": ep["title"], "spoken": spoken(ep),
            "vote": {"a": ep["vote"]["a"], "b": ep["vote"]["b"]}, "caption": caption, "video": str(video), "tries": 0}


def step(acc, post=None, slot_open=True, now=None, votes=count_votes, ask=None, render=None, say=print):
    """Move the series on by one stage. post(video, title) -> set of platforms, or None to never post."""
    now = now or datetime.now().astimezone()
    state = load(acc)
    cur, history = state["current"], state["history"]

    if cur is None:
        cur = prepare(acc, json.loads(FIRST.read_text(encoding="utf-8")), FIRST.stem, render)
        state["current"] = cur
        save(acc, state)
        say(f"[{acc.id}] episode 1 rendered")

    if cur["status"] == "ready":
        if post is None or not slot_open:
            return say(f"[{acc.id}] next episode is ready, waiting for the posting slot")
        cur["tries"] += 1
        save(acc, state)                      # counted before posting, so a crash cannot retry forever
        did = post(cur["video"], cur["title"])
        if did:
            cur.update(status="posted", posted_at=now.isoformat())
        elif cur["tries"] >= MAX_POST_TRIES:
            cur["status"] = "failed"
        save(acc, state)
        return say(f"[{acc.id}] posted to {sorted(did) or 'NOTHING'} (try {cur['tries']})")

    if cur["status"] == "failed":
        return say(f"[{acc.id}] posting failed {cur['tries']} times, stopped. See output/errors.log")

    # posted: wait for the votes, then make the next one
    left = datetime.fromisoformat(cur["posted_at"]) + timedelta(hours=VOTE_HOURS) - now
    if "winner" not in cur:
        if left.total_seconds() > 0:
            return say(f"[{acc.id}] voting is open for {left.total_seconds()/3600:.0f} more hour(s)")
        n = votes(acc, cur)
        cur["counts"], cur["winner"] = n, random.choice("ab") if n["a"] == n["b"] else max("ab", key=n.get)
        cur["winner_text"] = cur["vote"][cur["winner"]]
        save(acc, state)                      # saved first: a failed write must not re-count or re-flip a tie
    done = history + [{k: cur[k] for k in ("slug", "title", "spoken", "vote", "counts", "winner", "winner_text")}]
    scripted = SCRIPTED / f"{cur['slug']}_{cur['winner']}.json"
    ep = parse(scripted.read_text(encoding="utf-8")) if scripted.exists() else draft(done, ask)
    slug = f"ep{len(done) + 1:03d}_" + re.sub(r"[^a-z0-9]+", "_", ep["title"].lower()).strip("_")[:40]
    state["current"] = prepare(acc, ep, slug, render)
    state["history"] = done
    save(acc, state)
    say(f"[{acc.id}] {cur['winner'].upper()} won {cur['counts']['a']}-{cur['counts']['b']}. Next episode is ready")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--account", required=True)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--posted", action="store_true")
    a = ap.parse_args()
    from accounts import get_account
    account = get_account(a.account)
    st = load(account)
    if a.posted:
        if not st["current"] or st["current"]["status"] == "posted":
            sys.exit("Nothing waiting to be marked as posted.")
        st["current"].update(status="posted", posted_at=datetime.now().astimezone().isoformat())
        save(account, st)
    print(json.dumps(st, indent=1, ensure_ascii=False))
