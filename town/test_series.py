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
assert series.tally([("x", "A"), ("y", "B"), ("x", "B"), ("z", "nice")], OPTS) == {"a": 0, "b": 2}, "latest vote per person"

for f in series.SCRIPTED.glob("*.json"):
    series.parse(f.read_text(encoding="utf-8"))
assert len(list(series.SCRIPTED.glob("battery_percentage_[ab].json"))) == 2
real = get_account("thisseriesexe")
assert real.content_type == "town" and real.yt_enabled and real.ig_enabled and real.enabled and not real.tiktok

with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.ig_hashtags = "fake", d, "#x"
    posts, prompts, now = [], [], datetime.now().astimezone()
    good = json.loads(series.FIRST.read_text(encoding="utf-8")) | {"title": "Banana two", "caption": "Oops"}
    final = lambda **k: json.dumps(good | {"score": 9, "safe": True} | k)
    def writer(edits):
        def ask(p):
            prompts.append(p)
            return edits.pop(0) if "head writer" in p else ("not json" if len(prompts) == 1 else json.dumps(good))
        return ask
    def post(v, t): posts.append(t); return {"instagram"}
    run = lambda **k: series.step(acc, **({"post": post, "now": now, "ask": writer([final()]), "say": lambda *_: None,
                                           "render": lambda p, v: None, "votes": lambda a, c: {"a": 1, "b": 5}} | k))
    cur = lambda: series.load(acc)["current"]
    run(post=None); run(slot_open=False); assert not posts and cur()["status"] == "ready", "review mode / outside the slot"
    run(); assert len(posts) == 1 and cur()["status"] == "posted"
    run(now=now + timedelta(hours=5)); assert len(posts) == 1, "voting still open"
    later, series.SCRIPTED = now + timedelta(hours=23), Path(d) / "none"      # no hand-written follow-up: use the writer
    try:
        run(now=later, ask=writer([final(score=3), final(safe=False), final(score=6)])); raise SystemExit("bad scripts got through")
    except ValueError: pass
    assert cur()["status"] == "posted" and cur()["winner"] == "b" and len(posts) == 1, "weak or unsafe scripts are never posted"
    run(now=later, votes=lambda *a: 1/0); assert cur()["slug"].startswith("ep002") and cur()["status"] == "ready", "votes are not recounted"
    assert "Eat banana number 2" in prompts[-1] and "score" not in cur()
    for _ in range(5): run(post=lambda v, t: posts.append("fail") or set())
    assert posts.count("fail") == series.MAX_POST_TRIES and cur()["status"] == "failed", "gives up instead of retrying forever"

# --- learning which stories work
def ep(season, views, **k): return {"season": season, "views": views, "premise": f"p{season}", "spoken": f"s{season}-{views}", "title": "t",
                                    "winner": "a", "winner_text": "Lies", "vote": {"a": "Lies", "b": "Tabs"}} | k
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
for h, p, want in ((hit_then_flop, plan(*hit_then_flop) | {"twist": "race"}, ["LAST EPISODE", "feet turn into wheels", "bring back the favourite: p1", "WATCHED LEAST"]),
                   ([ep(1, 9, finale=True)], {"kind": "new", "back": None, "premise": "Lies"}, ["STARTS A NEW STORY", "picked by viewers: Lies", "THE BAR"]),
                   ([ep(1, 9)], None, ["CONTINUES A SERIES"])):
    text = series.next_prompt(h, p)
    assert all(w in text for w in want), want
    assert ("CONTINUES A SERIES" in text) == (p is None or p["kind"] != "new")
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
print("series ok")
