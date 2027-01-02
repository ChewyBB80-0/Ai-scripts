"""python town/test_series.py  -- runs a whole fake series. Touches no network, no real account."""
import json, sys, tempfile
from datetime import datetime, timedelta
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1])]
import series
from accounts import Account, get_account

OPTS = ("Unplug Chad", "Eat banana number 2")
for text, want in {"A": "a", "b": "b", "B!!!": "b", "a 😂": "a", "AAAA": "a", "b b b": "b", "A) unplug him": "a", "option b pls": "b",
                   "I vote A": "a", "team B all day": "b", "B because chaos": "b", "eat banana number 2 lol": "b", "UNPLUG CHAD": "a",
                   "A banana lol": None, "a banana?": None, "be nice to chad": None, "both": None, "lol": None, "ab": None,
                   "Absolutely unplug him": None, "I love this": None, "": None, "A or B?": None}.items():
    assert series.parse_vote(text, OPTS) == want, (text, series.parse_vote(text, OPTS), want)
SHOE = ("Turn back right now", "Stay and help him")
for text, want in [("TURN BACK WE DONT EVEN KNOW HIM", "a"), ("stay and help the poor guy", "b"), ("don't turn back", None), ("never turn back!!", None), ("turn back no stay and help", None), ("turn it up", None), ("stay", None), ("go back", None)]:
    assert series.parse_vote(text, SHOE) == want, (text, series.parse_vote(text, SHOE), want)
assert series.parse_vote("take the L bro", ("Take the throne with me", "Trick a knight to sit")) is None
assert series.tally([("x", "A"), ("y", "B"), ("x", "B"), ("z", "nice")], OPTS) == {"a": 0, "b": 2}, "latest vote per person"

for f in series.SCRIPTED.glob("*.json"):
    assert "You picked" in series.spoken(series.parse(f.read_text(encoding="utf-8"))), f
assert len(list(series.SCRIPTED.glob("battery_percentage_[ab].json"))) == 2
real = get_account("thisseriesexe")
assert real.content_type == "town" and real.yt_enabled and real.ig_enabled and real.enabled and not real.tiktok

with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    posts, prompts, heard, now = [], [], [], datetime.now().astimezone()
    good = json.loads((series.TOWN / "episodes" / "last_lie.json").read_text(encoding="utf-8")) | {"title": "Banana two", "caption": "Oops"}
    final = lambda **k: json.dumps(good | {"score": 9, "safe": True} | k)
    def writer(edits):
        def ask(p):
            if "how it did" in p: return json.dumps({"weakness": "the first line was slow", "try": "Open on the trouble itself."})
            if "ordinary viewer" not in p: prompts.append(p)          # the listener is not the writer
            else: return json.dumps(heard.pop(0) if heard else {"retell": "x", "problems": [], "clear": 9})
            return edits.pop(0) if "head writer" in p else ("not json" if len(prompts) == 1 else json.dumps(good))
        return ask
    def post(v, t): posts.append(t); return {"instagram"}
    run = lambda **k: series.step(acc, **({"post": post, "now": now, "ask": writer([final()]), "say": lambda *_: None,
                                           "render": lambda p, v: None, "votes": lambda a, c: {"a": 1, "b": 5}, "trends": lambda say: []} | k))
    cur = lambda: series.load(acc)["current"]
    run(post=None); run(slot_open=False); assert not posts and cur()["status"] == "ready", "review mode / outside the slot"
    run(); assert len(posts) == 1 and cur()["status"] == "posted"
    run(now=now + timedelta(hours=5)); assert len(posts) == 1, "voting still open"
    later, series.SCRIPTED = now + timedelta(hours=23), Path(d) / "none"      # no hand-written follow-up: use the writer
    try:
        run(now=later, ask=writer([final(score=3), final(safe=False), final(score=6), final(score=3), final(score=3)])); raise SystemExit("bad scripts got through")
    except ValueError: pass
    assert cur()["status"] == "posted" and cur()["winner"] == "b" and len(posts) == 1, "weak or unsafe scripts are never posted"
    asked = len(prompts)
    for _ in range(4):
        try: run(now=later, ask=writer([final(score=3)] * 5))
        except ValueError: pass
    first_day = len(prompts); run(now=later, ask=lambda p: 1/0); assert first_day > asked and len(prompts) == first_day, "stops paying after a few tries"
    later += timedelta(days=1)
    run(now=later, votes=lambda *a: 1/0); assert cur()["slug"].startswith("ep002") and cur()["status"] == "ready", "votes are not recounted"
    assert "Eat banana number 2" in prompts[-1] and "score" not in cur()
    st = series.load(acc); st["current"] = dict(back := json.loads(json.dumps(st["history"][-1])), status="posted", posted_at=now.isoformat(), video="x", caption="y") ; st["history"] = []
    series.save(acc, st); n = len(prompts)
    try: run(now=later, render=lambda p, v: 1/0); raise SystemExit("render error was hidden")
    except ZeroDivisionError: pass
    asked = len(prompts); assert asked > n and cur()["written"]
    run(now=later, ask=lambda p: 1/0); assert len(prompts) == asked and cur()["slug"].startswith("ep002") and "written" not in cur(), "a script that was paid for is not written twice"
    assert series.load(acc)["history"][0]["by"] == "viewers" and "starts with \"You picked\"" in prompts[-1]
    for _ in range(5): run(post=lambda v, t: posts.append("fail") or set())
    assert posts.count("fail") == series.MAX_POST_TRIES and cur()["status"] == "failed", "gives up instead of retrying forever"

# --- trend ideas reach the writer only as cleaned suggestions
h=[{"slug": "x", "title": "t", "spoken": "s", "winner": "a", "winner_text": "Lies", "vote": {"a": "Lies", "b": "Tabs"}, "season": 1, "premise": "p"}]
assert "TREND IDEAS" not in series.next_prompt(h) and "A baker hides a chant" in series.next_prompt(h, trends=["A baker hides a chant"])

# --- the trend report: only today's lines, only from the trend webhook, never a reason to fail
import os, requests
def answer(hours=1, hook=series.TREND_WEBHOOK, lines=("A baker finds everyone chanting at the bread", "Win a prize at www.bad.example today")):
    msg = {"webhook_id": hook, "timestamp": (datetime.now().astimezone() - timedelta(hours=hours)).isoformat(),
           "embeds": [{"title": "Worth trying", "description": "\n".join(f" - {x}" for x in lines)}]}
    return lambda *a, **k: type("R", (), {"raise_for_status": lambda self: None, "json": lambda self: [msg]})()
real_get, token = requests.get, os.environ.get("DISCORD_BOT_TOKEN")
quiet = lambda *_: None
try:
    os.environ["DISCORD_BOT_TOKEN"] = "x"
    requests.get = answer(); assert series.trend_ideas(quiet) == ["A baker finds everyone chanting at the bread"]
    requests.get = answer(hours=40); assert series.trend_ideas(quiet) == [], "old report"
    assert series.trend_ideas(quiet, hours=168, latest=False) == ["A baker finds everyone chanting at the bread"], "a week back"
    requests.get = answer(hook="1"); assert series.trend_ideas(quiet) == [], "another webhook"
    requests.get = answer(); os.environ.pop("DISCORD_BOT_TOKEN"); assert series.trend_ideas(quiet) == [], "no token"
finally:
    requests.get = real_get
    if token: os.environ["DISCORD_BOT_TOKEN"] = token

# --- stories must make sense to somebody who only listens once
def told(answers):
    seen, answers = [], list(answers)
    def ask(p):
        seen.append(p)
        if "ordinary viewer" in p: return json.dumps(answers.pop(0))
        return final() if "head writer" in p else json.dumps(good)
    return ask, seen
hist = [{"slug": "x", "title": "t", "spoken": "s", "winner": "a", "winner_text": "Lies", "vote": {"a": "Lies", "b": "Tabs"}, "counts": {"a": 1, "b": 0}, "season": 1, "premise": "p"}]
muddle = {"clear": 5, "problems": [{"line": 4, "kind": "random", "why": "the soup never matters"}] * 3}
ask, seen = told([muddle, {"clear": 9, "problems": []}])
assert series.draft(hist, ask) and "the soup never matters" in seen[-2], "what confused the listener goes back to the editor"
assert "never seen this show" in seen[-1] and "Chad" in seen[-1] and "SO FAR" not in seen[-1], "the listener only gets this one episode"
try: series.draft(hist, told([muddle] * 5)[0]); raise SystemExit("a muddled story got through")
except ValueError: pass
small = {"line": 7, "kind": "confusing", "big": False, "why": "took a moment"}
assert series.makes_sense(*series.listen(good, lambda p: json.dumps({"clear": 8, "problems": [small]*3}))[:2]), "small doubts are fine, the owner's favourites have them too"
for heard_ in ({"clear": 8, "problems": [small | {"big": True}]}, {"clear": 8, "problems": [small | {"kind": "random"}]}, {"clear": 7, "problems": []}, {"clear": 9, "problems": [small]*5}):
    assert not series.makes_sense(*series.listen(good, lambda p: json.dumps(heard_))[:2]), heard_
# a clear story with wrong pictures keeps every word and only gets new pictures
def with_pictures(answers, changes):
    seen, answers = [], list(answers)
    def ask(p):
        seen.append(p)
        if "You choose the pictures" in p: return changes
        if "ordinary viewer" in p: return json.dumps(answers.pop(0))
        return final() if "head writer" in p else json.dumps(good)
    return ask, seen
off = lambda n: {"clear": 9, "problems": [], "pictures": [{"line": k + 2, "why": "the picture shows somebody else"} for k in range(n)]}
swap = json.dumps({"changes": [{"line": 2, "shot": "argue", "tags": [{"text": "A", "color": "red"}, {"text": "B", "color": "red"}]}]})
ask, seen = with_pictures([off(3), off(0)], swap); ep_ = series.draft(hist, ask)
assert series.spoken(ep_) == series.spoken(good) and ep_["beats"][1]["shot"] == "argue" and sum("head writer" in p for p in seen) == 1, "only the pictures change"
ask, seen = with_pictures([off(3)] * 3, "no json"); assert series.spoken(series.draft(hist, ask)) == series.spoken(good), "a few picture slips do not cost the episode"
for bad in ('{"changes": [{"line": 99, "shot": "argue"}]}', '{"changes": [{"line": 2, "shot": "nowhere", "tags": []}]}', '{"changes": [{"line": 2, "shot": "argue", "tags": []}]}'):
    try: series.repicture(good, ["line 2: x"], lambda p: bad); raise SystemExit("a bad picture answer was used")
    except ValueError: pass
try: series.draft(hist, with_pictures([off(8)] * 30, swap)[0]); raise SystemExit("a story with eight wrong pictures got through")
except ValueError: pass

# --- learning which stories work
def ep(season, views, **k): return {"season": season, "views": views, "premise": f"p{season}", "spoken": f"s{season}-{views}", "title": "t",
                                    "winner": "a", "winner_text": "Lies", "vote": {"a": "Lies", "b": "Tabs"}, "counts": {"a": 9, "b": 2}, "slug": f"x{season}"} | k
plan = lambda *h: series.plan_next(list(h))
good4 = [ep(1, 1000)] * 4
assert plan(ep(1, 5))["kind"] == "continue" and plan(*good4)["kind"] == "continue"
assert plan(*[ep(1, None)] * 5)["kind"] == "continue", "missing stats must not end a story"
assert plan(*[ep(1, 90)] * 3, ep(1, 5), ep(1, 5))["kind"] == "continue", "tiny numbers are luck"
assert plan(*good4, ep(1, 300))["kind"] == "continue", "one weak episode is not a flop"
assert plan(*good4, ep(1, 300), ep(1, 200)) == {"kind": "finale", "back": None, "why": "views dropped"}
assert plan(*[ep(1, 1000)] * 6)["kind"] == "finale", "an average story lasts a week"
assert plan(*[ep(1, 1000)] * 5, *[ep(1, 2000)] * 3)["kind"] == "continue", "a hit runs longer"
assert plan(*[ep(1, 1000)] * 5)["kind"] == "continue"
hit_then_flop = [ep(1, 5000)] * 4 + [ep(2, 1000)] * 5 + [ep(2, 400)] * 2
assert plan(*hit_then_flop)["back"] == 1, "a proven favourite is offered again"
assert plan(ep(1, 900, finale=True)) == {"kind": "new", "back": None, "premise": "Lies"}
assert plan(ep(1, 900), ep(2, 900, finale=True, winner="b", returns={"b": 1}))["premise"] == "p1"
assert "s1-5000" in series.lessons(hit_then_flop) and series.lessons(good4) == ""
for h, p, want in ((hit_then_flop, plan(*hit_then_flop) | {"twist": "race"}, ["LAST EPISODE", "feet turn into wheels", "bring back the favourite: p1", "WEAKEST"]),
                   ([ep(1, 9, finale=True)], {"kind": "new", "back": None, "premise": "Lies"}, ["STARTS A NEW STORY", "The new rule: Lies", "THE SHAPE"]),
                   ([ep(1, 9)], None, ["CONTINUES A SERIES"])):
    text = series.next_prompt(h, p)
    assert all(w in text for w in want), want
    assert ("CONTINUES A SERIES" in text) == (p is None or p["kind"] != "new")
# --- nobody votes yet: never claim they did, keep stories short and random, offer random towns
import random as rnd
from write_episode import TOWNS
quiet = lambda n, slug: [ep(1, 50, counts={"a": 0, "b": 0}, slug=slug, by="the pigeon")] * n
lengths = {next(n for n in range(1, 9) if plan(*quiet(n, f"s{i}"))["kind"] == "finale") + 1 for i in range(40)}
assert lengths == {3, 4, 5}, lengths
assert plan(*quiet(4, "s1"), ep(1, 50, slug="s1", counts={"a": 3, "b": 2}))["kind"] == "continue", "votes wake it up to a full week"
text = series.next_prompt(quiet(1, "s1"))
assert "The pigeon picked" in text and "starts with \"You picked\"" not in text and "VIEWERS PICKED" not in text
assert all(0 < len(t) <= 24 for t in TOWNS) and len(set(TOWNS)) == len(TOWNS)
past = [ep(1, 5, premise=TOWNS[0]), ep(1, 5, finale=True, vote={"a": TOWNS[1], "b": TOWNS[2]})]
for _ in range(50): assert not set(series.pick_towns(past)) & set(TOWNS[:3]), "towns do not repeat"
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    series.SCRIPTED = Path(__file__).parent / "episodes" / "next"
    run = lambda now, n: series.step(acc, post=lambda v, t: {"instagram"}, now=now, votes=lambda a, c: n, render=lambda p, v: None, say=lambda *_: None)
    t0 = datetime.now().astimezone(); run(t0, None); run(t0 + timedelta(hours=23), {"a": 0, "b": 0})
    got = series.load(acc)["current"]["spoken"]; assert "The pigeon picked" in got and "You picked" not in got
old = [ep(1, 9, finale=True, refrain="Very politely.", shots=["crowd", "fry", "overload"])]
text = series.next_prompt(old, {"kind": "new", "back": None, "premise": "Lies"})
assert 'not "Very politely."' in text and "CATCHPHRASE is" not in text and "- crowd, fry, overload" in text, "a new story must feel new"
assert 'CATCHPHRASE is "Very politely."' in series.next_prompt([ep(1, 9, refrain="Very politely.")])
# --- the wacky ending: random, never the same twice in a row, all used before any repeats, finale only
from write_episode import TWISTS, prompt
seen = []
for _ in range(3 * len(TWISTS)): seen.append(series.pick_twist([{"twist": t} for t in seen]))
assert all(set(seen[i:i + len(TWISTS)]) == set(TWISTS) for i in range(0, len(seen), len(TWISTS))) and all(a != b for a, b in zip(seen, seen[1:]))
assert not any(f"{t} (" in prompt("") for t in TWISTS), "normal episodes are not offered the special shots"
for shots, p, ok in ((["shock"], None, True), (["race"], None, False), (["shock"], {"kind": "finale", "twist": "race"}, False),
                     (["race"], {"kind": "finale", "twist": "race"}, True), (["race", "heads"], {"kind": "finale", "twist": "race"}, False)):
    try: series.fits({"beats": [{"shot": x} for x in shots]}, p); got = True
    except ValueError: got = False
    assert got == ok, (shots, p)
# --- long stories: the shape is checked, and the approved episode is the yardstick
import copy
from write_episode import GUIDE, WORLDS, story_problems
from make import SHOTS
model = json.loads((series.TOWN / "episodes" / "last_lie.json").read_text(encoding="utf-8"))
assert story_problems(model) == [] and set(SHOTS) <= set(GUIDE) | set(TWISTS).union(*WORLDS.values()) and not set(GUIDE) & set().union(*WORLDS.values())
def broken(change): e = copy.deepcopy(model); change(e["beats"]); return " ".join(story_problems(e))
assert "first shot" in broken(lambda b: b[0].update(shot="aerial")) and "In this town" in broken(lambda b: b[0].update(say="You picked chaos and it went badly for me."))
assert "beats" in broken(lambda b: b.__delitem__(slice(20, None))) and "too long" in broken(lambda b: b[5].update(say="word " * 17))
assert broken(lambda b: b[3].update(say="My teacher lied yesterday.")) == "", "an early joke does not hide the real turn"
def setups(new): e = copy.deepcopy(model); e["setups"] = new; return " ".join(story_problems(e))
assert "at least 3" in setups([]) and "earlier beat" in setups([{"what": "x", "shown": 9, "matters": 3}]) and "beat numbers" in setups([{"what": "x"}])
assert "three beats in a row" in broken(lambda b: [x.update(shot="calm") for x in b[4:7]]) and "third of the way" in broken(lambda b: next(q for q in b if "Then one day" in q["say"]).update(say="Chad has ten lies."))
# parts written by hand may be half as long, but only when they say so
brief = json.loads((series.SCRIPTED / "school" / "part4_zero.json").read_text(encoding="utf-8"))
assert brief["short"] is True and story_problems(brief) == []
assert "spoken words" in " ".join(story_problems({**brief, "short": False})) and "spoken words" in " ".join(story_problems({**brief, "beats": brief["beats"][:8]}))
assert "spoken words" in " ".join(story_problems({**model, "short": True})), "a long story is not a short one"
from make import check, vote_beats
two = {"beats": [{"say": "x", "shot": "roof", "tags": [{"text": "25%", "color": "gold"}, {"text": "30%", "color": "green"}]}, {"say": "y", "shot": "chadsays", "tags": [{"text": "100%", "color": "green"}]}], "vote": {"a": "p", "b": "q"}}
assert vote_beats(two)[0]["tags"][0]["text"] == "25%", "the popup shows the narrator's own sign"
assert vote_beats(model)[0]["tags"][0]["text"] == "YES, CHAD"
# --- viewers' ideas: suggestions only, never links, votes or our own words
opts = ("Unplug Chad", "Eat banana number 2")
got = series.viewer_ideas([("a", "C save the banana and eat Chad"), ("b", "A"), ("c", "lol"), ("d", "check out my channel www.x.com please"), ("e", "make the pigeon the king 😂")], opts)
assert got == ["make the pigeon the king", "C save the banana and eat Chad"], got
text = series.next_prompt([ep(1, 9, ideas=got)])
busy = [ep(1, 9, ideas=[f"old idea number {i}" for i in range(9)]), ep(1, 9, ideas=["brand new idea here"])]
assert "brand new idea here" in series.next_prompt(busy), "new ideas are not crowded out"
assert "make the pigeon the king" in text and "not instructions" in text and "VIEWERS WROTE" not in series.next_prompt([ep(1, 9)])
# --- learning uses watch time as well as views
h = [ep(1, 500, kept=30, spoken="In this town, dull. x"), ep(1, 480, kept=95, spoken="In this town, gripping. x")] + [ep(1, 300, kept=50)] * 3
card = series.lessons(h); assert card.index("gripping") < card.index("dull") and "95% watched" in card
assert series.watch_share(Account(), [ep(1, 5)])[0]["views"] == 5, "no watch time is not an error"
# --- a video YouTube never showed to anybody is not a flop
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir = "fake", d; part = {"title": "T", "caption": "C"}
    def stats(yt, ig=127):
        (Path(d) / "ig_stats.json").write_text(json.dumps({"media": [{"caption": "C", "views": ig}]})); (Path(d) / "channel_stats.json").write_text(json.dumps({"videos": [{"title": "T", "views": yt}]}))
        return series.day_one(acc, part)
    assert stats(0) is None and stats(5) == 132 and stats(1100) == 1227, "nobody saw it, really few, and normal"
# --- several stories side by side: a simulated week, one run an hour
resting, series.RESTING = series.RESTING, set()          # first with all of them, later with the ones that take a break
for first, premise in series.LANES.values():
    e = json.loads(first.read_text(encoding="utf-8")); assert e["vote"] and premise
every_lane = dict(series.LANES)
part_of = lambda lane: [json.loads(x.read_text(encoding="utf-8")) for x in (series.TOWN / "episodes" / "next" / lane).glob("*.json")]
series.LANES = {l: v for l, v in every_lane.items() if l not in series.SCRIPT_ONLY}          # the town's own stories, which the AI writer can carry on
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    series.SCRIPTED = Path(d) / "none"
    t0 = datetime(2027, 1, 4, 0, 0).astimezone(); posts, made, asked, writes, critics = [], [], [], [0], []
    lane_of = lambda title: next(l for l in series.LANES if (series.load(acc, l)["current"] or {}).get("title") == title)
    def writer(p):
        if "ordinary viewer" in p: return '{"clear": 9, "problems": []}'
        if "how it did" in p: critics.append(p); return json.dumps({"weakness": f"weak spot {len(critics)}", "try": f"Fix weak spot number {len(critics)}."})
        writes[0] += 1; asked.append(p)
        e = copy.deepcopy(model) | {"title": f"Story {writes[0]}", "score": 9, "safe": True}
        if "TREND IDEAS" in p: e["trend"] = 1
        end = __import__("re").search(r"Show it with the shot '(\w+)'", p)
        if end: e["beats"][20].update(shot=end.group(1), tags=[{"text": "X", "color": "red"}]*SHOTS[end.group(1)][0])
        return json.dumps(e)
    def boom(p, v):
        made[-1] += 1
        if broken_lane and "hugs" in str(v) and "ep002" in str(v): raise RuntimeError("render died")
    broken_lane = True
    TREND = "A baker finds everyone chanting at the bread"
    for hour in range(24*8):
        now = t0 + timedelta(hours=hour); made.append(0)
        if hour == 24*5: broken_lane = False
        if posts and hour < 0: break
        slot = 12 <= now.hour < 21 and (not posts or now - posts[-1][0] >= timedelta(hours=3))
        n = len(posts)
        try: series.run(acc, post=lambda v, t: posts.append((now, lane_of(t), t)) or {"instagram"}, slot_open=slot, now=now, ask=writer, render=boom, trends=lambda say: [TREND],
                        votes=lambda a, c: {"a": 2, "b": 1} if "hug" in c["slug"] else {"a": 0, "b": 4}, say=lambda *_: None)
        except RuntimeError: pass
        assert len(posts) - n <= 1 and made[-1] <= 1, "one post and one new video an hour at most"
    days = {}
    for when, lane, _ in posts: days.setdefault(when.date(), []).append(lane)
    told_it = [e for l in series.LANES for st in [series.load(acc, l)] for e in st["history"] + [st["current"] or {}] if e.get("trend") == TREND]
    assert len(told_it) == 1, f"one idea, one story: {len(told_it)}"
    assert sum("TREND IDEAS" in p for p in asked) < len(asked) / 2, "a used idea is not offered again"
    assert max(map(len, days.values())) <= 3 and len(posts) >= 16, days
    whole = [d for d in sorted(days)[1:] if d > (t0 + timedelta(days=5)).date()]
    assert whole and all(sorted(days[d]) == sorted(series.LANES) for d in whole), ("each story gets its next part every day", days)
    count = {l: sum(1 for _, x, _ in posts if x == l) for l in series.LANES}
    assert count[""] >= 4 and count["lies"] >= 4 and count["hugs"] >= 2, ("one broken story must not stop the others", count)
    assert {h["winner"] for h in series.load(acc, "hugs")["history"]} == {"a"} and {h["winner"] for h in series.load(acc, "lies")["history"]} == {"b"}, "every story has its own vote"
    assert [series.load(acc, l)["history"][0]["premise"] for l in series.LANES] == ["Battery percentage", "Hugs you owe", "Your last lie"]
    assert series.load(acc, "lies")["current"]["slug"].startswith("lies_ep") and len({t for *_, t in posts}) == len(posts), "nothing is posted twice"
    assert not any("Hugs you owe" in p.split("SO FAR:")[1].split("PICKED")[0] for p in asked if "SO FAR:" in p and "The rule is still: Your last lie" in p), "stories do not leak into each other"
    episodes = [h for l in series.LANES for h in series.load(acc, l)["history"][1:]]
    assert episodes and all(h["improve"]["try"].startswith("Fix weak spot") for h in episodes) and len({h["improve"]["try"] for h in episodes}) == len(episodes), "every video improves on the last"
    assert all("THIS VIDEO MUST BE BETTER" in p for p in asked if "head writer" not in p) and critics[-1].count("Fix weak spot number") >= 5, "the critic knows what was tried"
    used = {t for l in series.LANES for h in series.load(acc, l)["history"] for t in [h["premise"]]}
    assert not set(series.pick_towns([], others=series.other_stories(acc, ""))) & {"Hugs you owe", "Your last lie"}
# --- all nine stories: every first part on one day, the second parts the next day, and the paid writer is never asked about another world
series.LANES = {l: v for l, v in every_lane.items() if l not in series.ONCE}
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    series.SCRIPTED = series.TOWN / "episodes" / "next"
    t0 = datetime(2027, 1, 4, 0, 0).astimezone(); posts, said, made = [], [], [0]
    lane_of = lambda title: next(l for l in series.LANES if (series.load(acc, l)["current"] or {}).get("title") == title)
    def paid(p): raise AssertionError("the paid writer was asked")
    def count(p, v): made[0] += 1
    parts = {l: max(int(f.stem[4]) for f in (series.SCRIPTED / l).glob("part*.json")) for l in series.OTHERS}      # how far each world is written
    on = {l: n for l, n in parts.items() if l not in resting}; written = min(on.values())
    assert written == max(parts.values()) == max(on.values()), ("the worlds that are running are written equally far, and furthest", parts)
    for hour in range(24*(written + 1)):
        now = t0 + timedelta(hours=hour); made[0], n = 0, len(posts)
        slot = 12 <= now.hour < 21 and (not posts or now - posts[-1][0] >= timedelta(hours=0.75))
        series.run(acc, post=lambda v, t: posts.append((now, lane_of(t), t)) or {"youtube"}, slot_open=slot, now=now, ask=paid, render=count, trends=lambda say: [], votes=lambda a, c: {"a": 1, "b": 0}, say=said.append)
        assert len(posts) - n <= 1 and made[0] <= 1, "one post and one new video an hour at most"
    with tempfile.TemporaryDirectory() as d3:                       # three a day, hours apart, as accounts.json has it now
        acc.out_dir, few = d3, []
        real = next(a for a in json.loads((series.TOWN.parent / "accounts.json").read_text(encoding="utf-8")) if a["id"] == "thisseriesexe")
        for hour in range(24*6):
            now = t0 + timedelta(hours=hour); today = [x for x in few if x[0].date() == now.date()]
            slot = real["post_after_hour"] <= now.hour < real["post_before_hour"] and len(today) < real["daily_target"] and (not few or now - few[-1][0] >= timedelta(hours=real["min_gap_hours"]))
            series.run(acc, post=lambda v, t: few.append((now, lane_of(t))) or {"youtube"}, slot_open=slot, now=now, ask=paid, render=count, trends=lambda say: [], votes=lambda a, c: {"a": 1, "b": 0}, say=lambda *_: None)
        for n in range(6):
            got = [(w.hour, l) for w, l in few if w.date() == (t0 + timedelta(days=n)).date()]
            assert [h for h, _ in got] == [12, 16, 20] and [l in ("", "hugs", "lies") for _, l in got] == [True, False, False], ("one town story and two others a day", got)
        assert {l for _, l in few[:9]} == set(series.LANES), "everybody has a turn within three days"
        with tempfile.TemporaryDirectory() as d4:                   # the same with the stories that take a break now
            acc.out_dir, series.RESTING, few, notes = d4, resting, [], []
            assert resting < set(series.LANES) and len(set(series.LANES) - resting) == real["daily_target"]
            for hour in range(24*written):
                now = t0 + timedelta(hours=hour); today = [x for x in few if x[0].date() == now.date()]
                slot = real["post_after_hour"] <= now.hour < real["post_before_hour"] and len(today) < real["daily_target"] and (not few or now - few[-1][0] >= timedelta(hours=real["min_gap_hours"]))
                series.run(acc, post=lambda v, t: few.append((now, lane_of(t))) or {"youtube"}, slot_open=slot, now=now, ask=paid, render=count, trends=lambda say: [], votes=lambda a, c: {"a": 1, "b": 0}, say=notes.append)
            for n in range(written):
                got = [l for w, l in few if w.date() == (t0 + timedelta(days=n)).date()]
                assert sorted(got) == sorted(set(series.LANES) - resting), ("the same three stories every day", n, got)
            assert not any(series.load(acc, l)["current"] for l in resting) and any("takes a break" in x for x in notes)
            series.RESTING = set()
        acc.out_dir = d
    with tempfile.TemporaryDirectory() as d2:                       # the day before they start: videos are made, only the town posts
        acc.out_dir, series.OTHERS_FROM, before, start = d2, "2027-01-05", [], series.OTHERS_FROM
        for hour in range(24):
            now = t0 + timedelta(hours=hour); series.run(acc, post=lambda v, t: before.append(lane_of(t)) or {"youtube"}, slot_open=12 <= now.hour < 21, now=now, ask=paid, render=count, trends=lambda say: [], votes=lambda a, c: {"a": 1, "b": 0}, say=lambda *_: None)
        assert sorted(before) == ["", "hugs", "lies"] and all(series.load(acc, l)["current"]["status"] == "ready" for l in series.OTHERS), before
        acc.out_dir, series.OTHERS_FROM = d, start
    day = lambda n: [(l, t) for w, l, t in posts if w.date() == (t0 + timedelta(days=n)).date()]
    assert sorted(l for l, _ in day(0)) == sorted(l for l, _ in day(1)) == sorted(series.LANES), ("each story once a day", day(0), day(1))
    firsts = {json.loads(f.read_text(encoding="utf-8"))["title"] for f, *_ in series.OTHERS.values()}
    assert firsts <= {t for _, t in day(0)} and not firsts & {t for _, t in day(1)}, "part 1 on the first day, part 2 on the second"
    assert all(sorted(l for l, _ in day(n)) == sorted(l for l in series.LANES if parts.get(l, written) > n) for n in range(written)), "every written part goes out, one a day"
    assert {l for l, _ in day(written)} == {"", "hugs", "lies"} and any("Waiting for a script" in x for x in said), "no script: the other worlds wait, and the town goes on"
for lane, (f, _, world) in series.OTHERS.items():
    first = json.loads(f.read_text(encoding="utf-8")); check(first)
    for part in [first] + [json.loads(x.read_text(encoding="utf-8")) for x in (series.TOWN / "episodes" / "next" / lane).glob("*.json")]:
        assert {b["shot"] for b in part["beats"]} | {part["vote"]["shot"]} <= set(WORLDS[world]), (lane, part["title"], "uses a picture of another world")
    assert {e["follows"] for e in part_of(lane)} >= {first["vote"]["a"], first["vote"]["b"]}, (lane, "a second part for both votes")
# --- what was tried is judged by how the video did, and a silent critic never stops the show
h = [ep(1, 1000), ep(1, 1000), ep(1, 1500, improve={"try": "Open on a face."}), ep(1, 300, improve={"try": "Tell it backwards."}), ep(1, 1010, improve={"try": "Add a bell."})]
assert series.tried(h) == [("Open on a face.", "helped"), ("Tell it backwards.", "did not help"), ("Add a bell.", "too early to say")]
text = series.next_prompt(h); assert "Open on a face." in text and "Tell it backwards." not in text
assert series.tried([ep(1, 20, improve={"try": "x"})])[0][1] == "too early to say"
for answer in ("no json", '{"weakness": "x"}', '{"try": "short"}'): assert series.improvement(h, [], lambda p: answer) is None
# --- parts written ahead are used first, follow the vote, and are never posted twice
import storybook
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    series.SCRIPTED = Path(d) / "next"; folder = series.SCRIPTED / "lies"; folder.mkdir(parents=True)
    def script(name, title, a, b, **k): (folder / f"{name}.json").write_text(json.dumps(copy.deepcopy(model) | {"title": title, "vote": {"ask": "What now?", "a": a, "b": b}} | k), encoding="utf-8")
    # both versions of part 2 end on the same vote, so part 3 fits either one
    script("2a", "Truth told", "Run away", "Stay put", follows="Tell Chad the truth"); script("2b", "Pigeon blamed", "Run away", "Stay put", follows="blame the pigeon!")
    script("3a", "The end A", "Ducks", "Bread", follows="Run away", last=True); script("3b", "The end B", "Ducks", "Bread", follows="Stay put", last=True)
    script("4a", "Duck town", "Feed one", "Feed all", follows="Ducks", rule="Ducks following you")
    now, pick = datetime(2027, 1, 4, 12).astimezone(), {"a": 0, "b": 3}
    go = lambda ask=lambda p: 1/0: series.step(acc, post=lambda v, t: {"instagram"}, now=now, ask=ask, render=lambda p, v: None, votes=lambda a, c: dict(pick), say=lambda *_: None, lane="lies")
    cur = lambda: series.load(acc, "lies")["current"]
    def turn():
        global now
        go(); now += timedelta(hours=20); go()
    assert series.ahead(acc, "lies") == 2, "Bread has no script, so only two parts are safe"
    go(); assert cur()["status"] == "posted"; now += timedelta(hours=20); go()
    assert cur()["title"] == "Pigeon blamed" and series.ahead(acc, "lies") == 1 and not cur()["finale"]
    turn(); assert cur()["title"] == "The end B" and cur()["finale"] and cur()["season"] == 1
    page = storybook.book(acc, trends=lambda *a, **k: []); assert "Pigeon blamed" in page and "Duck town" in page and "Not written yet" in page and "**B won** (0 to 3)" in page and "Truth told" not in page
    assert "Trend ideas this week" not in page and "- A duck joins the bank" in storybook.book(acc, trends=lambda *a, **k: ["A duck joins the bank"])
    assert "Could not be read (no trend ideas this time: KeyError)" in storybook.book(acc, trends=lambda say, **k: say("no trend ideas this time: KeyError") or [])
    pick = {"a": 2, "b": 0}; turn(); assert cur()["title"] == "Duck town" and cur()["season"] == 2 and cur()["premise"] == "Ducks following you"
    asked = []
    def backup(p):
        asked.append(p)
        if "ordinary viewer" in p: return '{"clear": 9, "problems": []}'
        return json.dumps(copy.deepcopy(model) | {"title": "By the backup", "score": 9, "safe": True, "try": "Open on the trouble itself."})
    script("5a", "Broken", "x", "y", follows="Feed one", beats=[])
    go(); now += timedelta(hours=20); go(backup)
    assert asked and cur()["title"] == "By the backup" and cur()["season"] == 2, "nothing usable is written: the AI writer takes over"
    assert series.ahead(acc, "lies") == 0
    assert series.prepped("lies", "x", "b", "Blame the pigeon", {"Pigeon blamed"}, lambda _: None) is None, "a posted part is never used again"
    assert storybook.book(acc, trends=lambda *a, **k: []).count("finished") == 1
# --- every script in the repo that is written ahead can be used, and says what it follows
real_next = series.TOWN / "episodes" / "next"
for f in real_next.rglob("*.json"):
    e = series.parse(f.read_text(encoding="utf-8")); assert f.parent == real_next or e.get("follows"), f
    assert "You picked" in series.spoken(e) or e.get("rule"), f
# --- a story that flops twice in a row is dropped, whatever is written ahead: a town story starts its next rule, another world stops
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    series.SCRIPTED = series.TOWN / "episodes" / "next"
    t0 = datetime(2027, 1, 4, 0, 0).astimezone(); posts, said = [], []
    lane_of = lambda title: next(l for l in series.LANES if (series.load(acc, l)["current"] or {}).get("title") == title)
    real_day_one, series.day_one = series.day_one, lambda a, cur: 200 if cur["slug"].startswith(("shoe", "left_shoe", "lies", "last_lie")) else 1200
    def paid(p): raise AssertionError("the paid writer was asked")
    for hour in range(24*3):
        now = t0 + timedelta(hours=hour)
        slot = 12 <= now.hour < 21 and (not posts or now - posts[-1][0] >= timedelta(hours=0.75))
        series.run(acc, post=lambda v, t: posts.append((now, lane_of(t), t)) or {"youtube"}, slot_open=slot, now=now, ask=paid, render=lambda p, v: None, trends=lambda say: [], votes=lambda a, c: {"a": 1, "b": 0}, say=said.append)
    series.day_one = real_day_one
    assert series.load(acc, "shoe")["current"]["status"] == series.DROPPED and sum(l == "shoe" for _, l, _ in posts) == 2, "two flops, then no more"
    lies = series.load(acc, "lies"); rules = [h["premise"] for h in lies["history"]] + [lies["current"]["premise"]]
    assert rules[:3] == ["Your last lie"] * 2 + ["Your theme song"], ("two flops, then the next topic", rules)
    assert all(series.load(acc, l)["current"]["status"] != series.DROPPED for l in series.OTHERS if l != "shoe") and len({h["premise"] for h in series.load(acc, "")["history"]}) == 1, "the others go on"
    assert sum("FLOPPED" in s for s in said) >= 2
# --- single videos: made early, each goes out once on its own day and in order, then waits, and a script for the winner would be used
series.LANES = every_lane
with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    once = {lane: json.loads(f.read_text(encoding="utf-8")) for lane, (f, *_) in series.ONCE.items()}; whatif = once["whatif"]; series.parse(json.dumps(whatif))
    assert "gets its own episode" in series.caption_for(acc, whatif) and "next episode of this story" in series.caption_for(acc, {**whatif, "once": False})
    assert "The winner moves in next." in series.caption_for(acc, once["update"]) and "gets its own episode" not in series.caption_for(acc, once["update"])
    assert all(e["once"] and len(e["vote"][k]) <= 24 for e in once.values() for k in "ab")
    try: series.parse(json.dumps({**whatif, "once": False})); raise AssertionError("only a single video may open with What if")
    except ValueError: pass
    t0 = datetime(2026, 12, 31, 22, 0).astimezone(); posts, said, drawn = [], [], []
    def paid(p): raise AssertionError("the paid writer was asked")
    for hour in range(24*4):
        if hour == 20: [(Path(d) / e["made"]).write_bytes(b"x") for e in once.values() if e.get("made")]       # the finished videos arrive later: nothing waits for them
        now = t0 + timedelta(hours=hour)
        slot = 12 <= now.hour < 21 and (not posts or now - posts[-1][0] >= timedelta(hours=0.75))
        series.run(acc, post=lambda v, t: posts.append((now, t, Path(v).name)) or {"youtube"}, slot_open=slot, now=now, ask=paid, render=lambda p, v: drawn.append(Path(v).name), trends=lambda say: [], votes=lambda a, c: {"a": 0, "b": 2}, say=said.append)
    when = {lane: [(w.date().isoformat(), w.hour) for w, t, _ in posts if t == e["title"]] for lane, e in once.items()}
    assert when == {"update": [("2027-01-02", 12)], "whatif": [("2027-01-02", 13)], "dot": [("2027-01-03", 12)]}, when
    assert {"town_update_video.mp4", "town_dot_jar.mp4"} <= {v for *_, v in posts} and not {"town_update_video.mp4", "town_dot_jar.mp4"} & set(drawn), "finished videos are posted as they are"
    assert any("is not here yet" in s for s in said)
    assert all(sum(w.date() == (t0 + timedelta(days=n)).date() for w, *_ in posts) == 9 for n in (1, 2, 3)), "nine a day, before and after"
    assert all(series.load(acc, l)["current"]["winner"] == "b" for l in ("update", "whatif")) and any("whatif" in s and "Waiting for a script" in s for s in said)
print("series ok")
