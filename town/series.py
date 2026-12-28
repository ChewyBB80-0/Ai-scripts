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
import json, os, random, re, statistics, sys
from datetime import datetime, timedelta
from pathlib import Path

TOWN = Path(__file__).resolve().parent
sys.path[:0] = [p for p in (str(TOWN), str(TOWN.parent)) if p not in sys.path]
FIRST = TOWN / "episodes" / "battery_percentage.json"
SCRIPTED = TOWN / "episodes" / "next"      # <slug>_<winner>.json: a hand-written follow-up, used instead of the AI writer
VOTE_HOURS = 22            # a little under a day, so a daily slot does not creep later
MAX_POST_TRIES = 3
# One "season" is one town rule. Views are compared at the same age (when votes are counted), so an old
# episode is not favoured for having had longer to collect them.
SEASON_MIN, SEASON_MAX, SEASON_HIT_MAX = 3, 7, 14      # one episode a day: a story is a week, a hit gets two
QUIET_LENGTHS = (3, 4, 5)  # until people vote, stories are short and random, to find out what catches on
AWAKE = 5                  # votes over the last two episodes that count as an audience
FLOP, HIT = 0.6, 1.3       # against the channel's usual day-one views
ENOUGH_VIEWS = 100         # below this, differences are luck, so views decide nothing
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


# ---------------------------------------------------------------- what works
def day_one(acc, cur):
    """Views on both platforms right now, from the stats files the hourly run refreshes. None if unknown."""
    out, found = TOWN.parent / acc.out_dir, []
    line = cur["caption"].strip().splitlines()[0][:60]
    for m in _read(out / "ig_stats.json", {}).get("media", []):
        if m.get("caption", "").strip() == line.strip():
            found.append(int(m.get("views") or 0))
            break
    for v in _read(out / "channel_stats.json", {}).get("videos", []):
        if v.get("title", "").strip() == cur["title"].strip():
            found.append(int(v.get("views") or 0))
            break
    return sum(found) if found else None


def _views(episodes):
    return [h["views"] for h in episodes if h.get("views") is not None]


def seasons(history):
    out = {}
    for h in history:
        out.setdefault(h.get("season", 1), []).append(h)
    return out


def awake(history):
    return sum(sum((h.get("counts") or {}).values()) for h in history[-2:]) >= AWAKE


def plan_next(history):
    """What the next episode is: {"kind": "continue"}, {"kind": "finale", ...} or {"kind": "new", ...}."""
    last, by = history[-1], seasons(history)
    if last.get("finale"):
        back = (last.get("returns") or {}).get(last["winner"])
        return {"kind": "new", "back": back, "premise": by[back][0].get("premise", "") if back else last["winner_text"]}
    here = by[last.get("season", 1)]
    recent, before = _views(here[-2:]), _views(history[:-2])
    usual = statistics.median(before) if before else 0
    known = len(recent) == 2 and usual >= ENOUGH_VIEWS
    flop = known and len(here) >= SEASON_MIN and statistics.mean(recent) < FLOP * usual
    hit = known and statistics.mean(recent) >= HIT * usual
    quiet = random.Random(str(here[0].get("slug"))).choice(QUIET_LENGTHS)      # fixed for the whole story
    if not flop and len(here) + 1 < (SEASON_HIT_MAX if hit else SEASON_MAX if awake(history) else quiet):
        return {"kind": "continue"}
    # Offer a proven favourite again, when there is one that is not this story.
    everyone = _views(history)
    best = max(((statistics.median(_views(e)), n) for n, e in by.items() if n != last.get("season", 1) and len(_views(e)) >= 2), default=None)
    back = best[1] if best and best[0] >= max(ENOUGH_VIEWS, HIT * statistics.median(everyone)) else None
    return {"kind": "finale", "back": back, "why": "views dropped" if flop else "long enough"}


def pick_towns(history, rng=random):
    """Two random rules nobody has seen yet, offered while there is no audience to ask."""
    from write_episode import TOWNS
    seen = {h.get("premise") for h in history} | {t for h in history if h.get("finale") for t in h["vote"].values()}
    fresh = [t for t in TOWNS if t not in seen]
    return rng.sample(fresh if len(fresh) >= 2 else list(TOWNS), 2)


def pick_twist(history, rng=random):
    """A random whole-town ending, not used again until all of them have been."""
    from write_episode import TWISTS
    used = [h["twist"] for h in history if h.get("twist")]
    fewest = min(used.count(t) for t in TWISTS)
    return rng.choice([t for t in TWISTS if used.count(t) == fewest and t not in used[-1:]] or list(TWISTS))


def lessons(history):
    """The writer's report card, once there is enough to mean something."""
    seen = sorted((h for h in history if h.get("views") is not None), key=lambda h: h["views"])
    if len(seen) < 5 or seen[-1]["views"] < ENOUGH_VIEWS:
        return ""
    show = lambda hs: "\n".join(f"- {h['views']} views: {h['spoken']}" for h in hs)
    return ("\n\nWHAT VIEWERS WATCHED MOST:\n" + show(seen[:-3:-1]) + "\nWATCHED LEAST:\n" + show(seen[:2]) +
            "\nDo more of what the top ones have in common (hook, pace, kind of joke). Do not repeat their jokes.\n")


# ---------------------------------------------------------------- writing
def ask_claude(prompt):
    import anthropic
    r = anthropic.Anthropic().messages.create(model="claude-opus-5-6", max_tokens=12000,
                                              messages=[{"role": "user", "content": prompt}])
    return next(b.text for b in r.content if b.type == "text")


def spoken(ep):
    return " ".join(b["say"] for b in ep["beats"])


def next_prompt(history, plan=None):
    import write_episode
    from make import SHOTS
    from write_episode import TWISTS
    last = history[-1]
    cast = (TOWN / "STORY.md").read_text(encoding="utf-8").split("| # |")[0]
    past = "\n".join(f"- {h['title']}: {h['spoken']} {'Viewers' if h.get('by', 'viewers') == 'viewers' else 'The pigeon'} then picked: {h['winner_text']}." for h in history[-4:])
    used = [h["shots"] for h in history[-3:] if h.get("shots")]
    orders = ("Recent episodes ran in this order of shots, so use a clearly different order, and a different cause for the disaster:\n"
              + "\n".join("- " + ", ".join(s) for s in used) + "\n") if used else ""
    bar = "\n".join(f"- {spoken(_read(p, None))}" for p in sorted(SCRIPTED.glob("*.json")))
    plan = plan or {"kind": "continue"}
    if plan["kind"] == "new":
        old = "\n".join(f"- {spoken_}" for spoken_ in (h["spoken"] for h in seasons(history).get(plan["back"], [])[-4:]))
        opening = (
            f"\n\nTHIS EPISODE STARTS A NEW STORY in the same town with the same cast. The new rule: "
            f"{plan['premise']}. It must work for someone who has never seen this channel, with the sound off: the first beat uses "
            "'crowd' or 'wide', where three signs show the rule at a glance. Everyone else copes with the rule; the narrator is the one "
            "exception, or has it worst. Give the story a catchphrase of 2 to 5 words the narrator says once, and add it as \"refrain\". It must be new" + "".join(f", not \"{r}\"" for r in sorted({h["refrain"] for h in history if h.get("refrain")})) + ". "
            f" The first beat starts with \"In this town\" and explains the rule in one short line, so a "
            "first-time viewer gets it. Every sign now shows the new thing, not the old one. The old story is over, so do not mention it.\n"
            + (f"It is a sequel to an old favourite. What happened then:\n{old}\n" if old else ""))
    else:
        opening = None
    extra = (
        "\n\nTHIS EPISODE CONTINUES A SERIES, which changes two rules above: the first beat starts with "
        + ("\"You picked\" and names what the viewers chose" if last.get("by", "viewers") == "viewers" else
           "\"The pigeon picked\" and names what was chosen. Nobody voted, so the pigeon decides. Never say viewers picked") +
        ", not \"In this town\", and the 'title' is a short funny line about this "
        "episode, not \"In this town\".\n"
        f"{cast}\nSO FAR:\n{past}\n\n{'VIEWERS' if last.get('by', 'viewers') == 'viewers' else 'THE PIGEON'} PICKED: {last['winner_text']}. Do exactly that, and it must backfire in a "
        "surprising way that makes both new vote options tempting.\n"
        f"THE BAR. These were written by hand. Match how clear and how funny they are, but reuse none of the jokes:\n{bar}\n"
        "What makes them work: one strange cause, then concrete effects you can picture, each worse than the last. "
        "Short plain sentences. The joke is the last word or two. Nothing vague like 'somehow', 'haunted' or 'bad vibes'.\n"
        "WHOSE SIGN IS IT: in calm, shock, fry, win, overload and plugged it is the narrator's own number. In rivals and "
        "flamingo it is Chad's. In jogger it is the jogger's or his pigeon's. crowd and wide show three signs: the narrator, "
        "then two others (crowd: Granny, Chad. wide: Chad, Brad). Keep each number consistent from beat to beat.\n"
        "HOW IT IS BUILT. Give one small example with a number, then a huge one. Early on, show one ordinary little detail; "
        "the twist comes from that detail, so a second watch pays off. The line before the vote is a punchline that leaves the "
        "problem wide open, so the two options feel urgent. Do not explain, sum up, or ask for likes.\n"
        + (f"THIS STORY'S CATCHPHRASE is \"{last['refrain']}\" Use it once, at the best moment.\n" if last.get("refrain") and plan["kind"] != "new" else "") +
        orders +
        "Be funny and weird. Specific beats generic (\"since Monday\", \"to his mailbox\"). Most sentences under 10 "
        "words. Every line must match what its shot shows, because no other pictures exist. Use at least five "
        "different shots. Harmless only: nobody licks sockets, eats batteries or gets hurt, because kids watch.\n"
        "Set \"fx\": true. A beat may have \"sfx\" (zap, boom, powerdown or pop) and \"shake\": true at the big moment.\n"
        "Also add \"caption\": one funny line for the post, no hashtags.")
    if opening:
        i, j = extra.index("\n\nTHIS EPISODE"), extra.index("Be funny and weird")
        keep = extra[extra.index("THE BAR."):j]
        extra = f"{opening}\n{cast}\nMake the rule go badly wrong for the narrator.\n{keep}" + extra[j:]
    if plan["kind"] == "finale":
        extra += (
            "\n\nTHIS IS THE LAST EPISODE OF THIS STORY. Do what viewers picked, and then, out of nowhere, the wacky "
            f"ending: {TWISTS[plan['twist']]}. Show it with the shot '{plan['twist']}' ({SHOTS[plan['twist']][0]} tags), which is only allowed "
            "now. Use it for one or two beats near the end, the first with \"sfx\": \"boom\" and \"shake\": true. It must come from the "
            "story in a silly way, hit everyone in town, and be the biggest moment of the whole story. End on a last joke about it. The vote is now about the NEXT story: \"ask\" is \"Which town next?\" and each option names a new rule for what "
            "floats over everyone's head, for example \"Your last lie\" or \"Open browser tabs\". Pick rules that are easy to picture, "
            "embarrassing, and fit on a small sign. Never one already used: "
            + ", ".join(sorted({h.get("premise", "Battery percentage") for h in history})) + "."
            + (f" Use exactly these two: a is \"{plan['towns'][0]}\", b is \"{plan['towns'][1]}\"." if plan.get("towns") else "")
            + (f" Except option b, which must bring back the favourite: {seasons(history)[plan['back']][0].get('premise')}." if plan.get("back") else ""))
    extra += lessons(history)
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
- {must}
- Both vote options must be tempting, silly, clearly different, and 24 characters or fewer.
- Reject anything a kid could copy and get hurt, anything mean about real people or groups, brands, politics,
  romance, or gore.

Reply with JSON only: the final episode in the same structure as the drafts, plus "score" (1 to 10 for how funny it
is; 7 means you would post it on your own channel) and "safe" (true or false).

RULES THE DRAFTS WERE WRITTEN TO:
{rules}

DRAFTS:
{drafts}"""


def fits(ep, plan):
    """The wacky ending appears in the last episode of a story, and only there."""
    from write_episode import TWISTS
    have = {b["shot"] for b in ep["beats"]} & set(TWISTS)
    want = {plan["twist"]} if plan and plan["kind"] == "finale" else set()
    if have != want:
        raise ValueError(f"use the shot '{plan['twist']}' and no other special one" if want else f"the shot '{have.pop()}' is only for the last episode of a story")
    return ep


def draft(history, ask=None, plan=None):
    """Three drafts, one editor. Raises ValueError when nothing is good enough, so the next run tries again."""
    ask, rules, drafts, problem = ask or ask_claude, next_prompt(history, plan), [], "none"
    for _ in range(5):
        try:
            drafts.append(fits(parse(ask(rules + (f"\n\nTake a different angle from these:\n" + "\n".join(spoken(d) for d in drafts) if drafts else ""))), plan))
        except ValueError as e:
            problem = e
        if len(drafts) == 3:
            break
    if not drafts:
        raise ValueError(f"no usable draft: {problem}")
    request = EDITOR.format(n=len(drafts), rules=rules,
                            must=(f"It starts a new story about this rule: {plan['premise']}." if plan and plan["kind"] == "new"
                                  else f"It must do what was picked: {history[-1]['winner_text']}."),
                            drafts="\n\n".join(json.dumps(d, ensure_ascii=False) for d in drafts))
    fix = ""
    for _ in range(3):
        try:
            ep = fits(parse(ask(request + fix)), plan)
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
    return {"slug": slug, "status": "ready", "title": ep["title"], "spoken": spoken(ep), "shots": [b["shot"] for b in ep["beats"]],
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
        cur["by"] = "viewers" if n["a"] != n["b"] else "the pigeon"      # no votes, or a tie
        cur["winner_text"] = cur["vote"][cur["winner"]]
        cur["views"] = day_one(acc, cur)
        save(acc, state)                      # saved first: a failed write must not re-count or re-flip a tie
    done = history + [{k: cur[k] for k in ("slug", "title", "spoken", "vote", "counts", "winner", "winner_text", "views", "by")}
                      | {"season": cur.get("season", 1), "premise": cur.get("premise", "Battery percentage"),
                         "finale": cur.get("finale", False), "returns": cur.get("returns"), "twist": cur.get("twist"), "refrain": cur.get("refrain"), "shots": cur.get("shots")}]
    plan = plan_next(done)
    if plan["kind"] == "finale":
        plan["twist"] = pick_twist(done)
        if not awake(done):
            plan["towns"] = pick_towns(done)
    scripted = SCRIPTED / f"{cur['slug']}_{cur['winner']}.json"
    ep = parse(scripted.read_text(encoding="utf-8")) if scripted.exists() else draft(done, ask, plan)
    if scripted.exists():
        plan = {"kind": "continue"}
        if cur["by"] != "viewers":
            first = ep["beats"][0]
            first["say"] = first["say"].replace("You picked", "The pigeon picked", 1)
    if plan.get("towns"):
        ep["vote"].update(zip("ab", plan["towns"]))
    slug = f"ep{len(done) + 1:03d}_" + re.sub(r"[^a-z0-9]+", "_", ep["title"].lower()).strip("_")[:40]
    new = plan["kind"] == "new"
    state["current"] = prepare(acc, ep, slug, render) | {
        "season": max(seasons(done)) + 1 if new else done[-1]["season"],
        "refrain": ep.get("refrain") if new else done[-1].get("refrain"),
        "premise": plan["premise"] if new else done[-1]["premise"],
        "finale": plan["kind"] == "finale", "twist": plan.get("twist"), "returns": {"b": plan["back"]} if plan.get("back") and not new else None}
    state["history"] = done
    save(acc, state)
    say(f"[{acc.id}] {cur['winner'].upper()} won (chosen by {cur['by']}) {cur['counts']['a']}-{cur['counts']['b']}. {cur['views']} views. Next: "
        f"{ {'continue': 'the story goes on', 'finale': 'last one of this story', 'new': 'a new story'}[plan['kind']]}")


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
