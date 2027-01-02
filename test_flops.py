"""python test_flops.py -- offline, asks no AI and posts nothing."""
import json
import sys
import tempfile
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import flops

now = datetime(2027, 1, 5, 17, tzinfo=timezone.utc)


def vids(rows, gap=6, newest=30):
    """rows oldest first: (topic, views)"""
    n = len(rows)
    return [{"videoId": f"v{i}", "topic": t, "title": t, "views": v, "privacy": "public",
             "publishedAt": (now - timedelta(hours=newest + gap * (n - 1 - i))).isoformat().replace("+00:00", "Z")} for i, (t, v) in enumerate(rows)]


topic = lambda v: {v["topic"]}
R = lambda rows, **k: set(flops.resting(vids(rows, **k), topic, now=now))
mix = [(f"x{i}", 100) for i in range(12)]
assert R(mix + [("bowl", 10), ("y", 100), ("bowl", 20)]) == {"bowl"}, "two flops in a row rest"
assert R(mix + [("bowl", 10)]) == set(), "one weak video is luck"
assert R(mix + [("bowl", 10), ("y", 100), ("bowl", 300)]) == set(), "a good one since then"
assert R([(f"x{i}", 500) for i in range(20)] + [(t, 20) for t in "abcdefgh"] + [("bowl", 20), ("i", 20), ("bowl", 22)] + [(t, 20) for t in "jklmnopq"]) == set(), \
    "a slow week for the whole channel is not one topic's fault"
assert R(mix + [("bowl", 10), ("y", 100), ("bowl", 20)], newest=24 * 15) == set(), "it may come back after two weeks"
assert R(mix + [("bowl", 0), ("bowl", 1)], newest=1, gap=1) == set(), "videos under a day old are not judged"
assert R([(f"x{i}", 4) for i in range(12)] + [("bowl", 0), ("bowl", 0)]) == set(), "tiny numbers decide nothing"
young = vids(mix + [("bowl", 10), ("y", 100), ("bowl", 20)]) + [{"videoId": "n", "topic": "bowl", "views": 150, "publishedAt": (now - timedelta(hours=5)).isoformat()}]
assert flops.resting(young, topic, now=now) == {}, "the newest one is already doing well"
young[-1]["views"] = 3
assert set(flops.resting(young, topic, now=now)) == {"bowl"}
often = vids(mix + [("bowl", 100)] * 4)
assert "bowl" in flops.resting(often, topic, often=True, now=now) and not flops.resting(often, topic, now=now)
assert flops.words("dog_bowl_placements_near_water") == {"bowl", "placement", "near", "water"}
assert flops.words("car_brakes_freshness") == {"brake", "freshness"}
assert flops.themes("The HOA fined my dad") == {"hoa", "family"} and flops.themes("Momentum") == set()

# whole channels, from files; anything missing means "cannot tell", never a crash
with tempfile.TemporaryDirectory() as d:
    flops.ROOT = Path(d)
    acc = types.SimpleNamespace(id="t", out_dir="o", post_log="o/post_log.csv", content_type="dialogue")
    assert flops.for_account(acc, now) == {}
    (Path(d) / "o").mkdir()
    rows = vids([(f"dog_{t}", v) for t, v in mix] + [("dog_leash_a1", 10), ("dog_other", 100), ("dog_leash_b2", 20), ("dog_plain", 100), ("dog_leash_c3", 15), ("dog_rare_d4", 5), ("dog_rare_e5", 5)])
    (Path(d) / "o/post_log.csv").write_text("timestamp,story_title,video_id,status\n" + "".join(f"x,{r['topic']},{r['videoId']},posted\n" for r in rows), encoding="utf-8")
    stats = lambda rows, at=now: (Path(d) / "o/channel_stats.json").write_text(json.dumps({"fetchedAt": at.isoformat(), "videos": rows}), encoding="utf-8")
    stats(rows)
    assert set(flops.for_account(acc, now)) == {"leash"}, flops.for_account(acc, now)
    stats(rows, now - timedelta(days=3))
    assert flops.for_account(acc, now) == {}, "old numbers are not used"
    acc.content_type = "anime"
    rows = vids([(f"x{i}", 100) for i in range(12)] + [("naruto", 5), ("bleach", 100), ("naruto", 8)])
    stats(rows)
    (Path(d) / "anime_queue.json").write_text(json.dumps([{"video_id": r["videoId"], "yt_title": f"A fight | {r['topic'].upper()} #shorts"} for r in rows]), encoding="utf-8")
    assert set(flops.for_account(acc, now)) == {"naruto"}
    acc.content_type = "town"
    assert flops.for_account(acc, now) == {}

# Bonus Mammoth: a flopped show gives its slot to the next other show, and nothing goes out when there is none
from anime_auto_poster import skip_flops
c = lambda slug, name: {"slug": slug, "anime": name}
n1, n2, j, b = c("n1", "NARUTO"), c("n2", "NARUTO"), c("j", "JUJUTSU KAISEN"), c("b", "BLEACH")
assert skip_flops([n1], [n1, n2, j, b], {"naruto": "w"}) == [j] and skip_flops([n1], [n1, n2], {"naruto": "w"}) == []
assert skip_flops([n1, b], [n1, b, j], {"naruto": "w"}) == [b] and skip_flops([n1], [n1, j], {}) == [n1]

# and the shows are mixed: never the same one twice in a row while another is queued, and a clip pulled forward swaps its time
from anime_auto_poster import mix, swap_times
assert mix([n1], [n1, n2, j, b], ["naruto", "bleach"])[0] == j and mix([n1], [n1, n2], ["naruto"]) == [n1]
assert mix([n1, b, j], [n1, b, j], ["naruto", "jujutsu kaisen", "bleach"]) == [b, j, n1] and mix([b, n1], [b, n1], ["bleach"])[0] == n1
assert mix([], [n1], ["bleach"]) == [] and mix([n1], [n1, j], []) == [n1]
d1, w1 = c("d", "NARUTO") | {"post_at": "t1"}, c("w", "BLEACH") | {"post_at": "t2"}
swap_times(w1, [d1]); assert (d1["post_at"], w1["post_at"]) == ("t2", "t1"); swap_times(d1, [d1]); assert d1["post_at"] == "t2"
def week(queue, hours):                     # one run an hour, as on the playbox, with one clip at most
    shown, out = [], []
    for h in range(hours):
        todo = [x for x in queue if not x.get("done")]; due = [x for x in todo if x["post_at"] <= h]
        pick = mix(skip_flops(due, todo, {}), todo, shown)[:1] if due else []
        for x in pick:
            name = x["anime"].lower(); x["done"] = True; swap_times(x, due); out.append((h, name)); shown = [name] + [s for s in shown if s != name]
    return out
got = week([c(f"n{i}", "NARUTO") | {"post_at": i*6} for i in range(4)] + [c("o", "ONE PIECE") | {"post_at": 24}, c("s", "BLEACH") | {"post_at": 30}, c("t", "HAIKYU") | {"post_at": 36}], 40)
assert [h for h, _ in got] == [0, 6, 12, 18, 24, 30, 36] and all(a[1] != b[1] for a, b in zip(got, got[1:])), got

# the weekly batch: finished videos of this_series.exe, one a day, each once, a day after they went out there, and no update videos
import anime_auto_poster as ap, json as js
with tempfile.TemporaryDirectory() as d:
    d = Path(d); real = ap.SERIES, ap.CLIPS, ap.datetime; ap.SERIES, ap.CLIPS = d / "s", d / "clips"; ap.SERIES.mkdir()
    class Clock(datetime):
        at = None
        @classmethod
        def now(cls, tz=None): return cls.at
    ap.datetime = Clock
    at = lambda day, hour: Clock(2027, 1, day, hour, 1, tzinfo=ap.TZ)
    names = [f"e{i:02}" for i in range(12)] + ["update_video"]
    (ap.SERIES / "town_series_x.json").write_text(js.dumps({"history": [{"slug": n, "title": f"Title {n}", "premise": "Story " + n[-1]} for n in names], "current": None}))
    (ap.SERIES / "post_log.csv").write_text("2026-12-31T12:00:00-05:00,town_e11,y,posted\r\n" + "".join(f"2027-01-0{1 + i // 9}T{12 + i % 9}:00:00-05:00,town_{n},y,posted\r\n2027-01-01T12:00:00-05:00,town_{n},,posted_instagram\r\n" for i, n in enumerate(names) if n != "e11"))
    for n in names: (ap.SERIES / f"town_{n}.mp4").write_bytes(b"v"); (ap.SERIES / f"town_{n}_caption.txt").write_text(f"Lead {n}\n\nA) x\nComment A or B.", encoding="utf-8")
    clip = [{"slug": "old", "post_at": "2027-01-02T21:00:00-05:00"}]
    Clock.at = at(2, 20); assert ap.fill_week(clip, Clock.at) == 0, "clips are still waiting"
    clip[0]["done"] = True; Clock.at = at(2, 22)
    assert ap.fill_week(clip, Clock.at) == 1 and clip[-1]["slug"] == "series_town_e00" and clip[-1]["post_at"].startswith("2027-01-03T15:00"), clip
    assert ap.fill_week(clip, Clock.at) == 0
    Clock.at = at(4, 0); assert ap.fill_week(clip, Clock.at, copy=False) == 7 and ap.fill_week(clip, at(4, 1)) == 0
    week = clip[-7:]
    assert [x["slug"][-2:] for x in week] == [f"{i:02}" for i in range(1, 8)] and [x["post_at"][8:13] for x in week] == [f"{n:02}T15" for n in range(4, 11)], week
    assert (ap.CLIPS / "series_town_e00_short.mp4").exists() and not (ap.CLIPS / "series_town_e01_short.mp4").exists()
    assert week[0]["description"].startswith("Lead e01\n") and "Comment A" not in week[0]["description"] and "this_series.exe" in week[0]["description"] and week[0]["yt_title"] == "Title e01 #shorts"
    for x in clip: x["done"] = True
    Clock.at = at(11, 0); assert ap.fill_week(clip, Clock.at) == 3 and not any("update" in x["slug"] or "e11" in x["slug"] for x in clip), "only what is there, and nothing twice"
    ap.SERIES, ap.CLIPS, ap.datetime = real

# trends: an automatic pick about a resting topic is passed over, one the owner approved is not
import trend_spotter as ts
with tempfile.TemporaryDirectory() as d:
    ts.QUEUE_FILE = Path(d) / "q.json"
    e = lambda t, by: {"account_id": "a", "topic": t, "status": "approved", "approved_by": by, "ts": datetime.now(timezone.utc).isoformat()}
    ts.save_queue({"entries": [e("Clean the food bowl", "auto"), e("Winter paws", "auto")]})
    assert ts.pop_approved_trend("a", {"bowl": "w"}) == "Winter paws"
    ts.save_queue({"entries": [e("Clean the food bowl", "owner")]})
    assert ts.pop_approved_trend("a", {"bowl": "w"}) == "Clean the food bowl"

# the writers are told; a fake AI client catches the prompt
seen = []


class Stop(Exception):
    pass


def create(**k):
    seen.append(json.dumps(k["messages"], ensure_ascii=False))
    raise Stop


_errors = {n: type(n, (Exception,), {}) for n in ("RateLimitError", "APIStatusError", "APIConnectionError", "APIError", "BadRequestError")}
sys.modules["anthropic"] = types.SimpleNamespace(**_errors, Anthropic=lambda **k: types.SimpleNamespace(messages=types.SimpleNamespace(create=create, stream=create)))
import dialogue_video
import story_bank
from accounts import get_account


def asked(f):
    try:
        f()
    except Stop:
        return seen.pop()
    raise AssertionError("the writer was not asked")


assert "TAKE A BREAK FROM THESE" in asked(lambda: dialogue_video.write_episode(acc=get_account("duke_biscuit"), rest={"bowl": "w"}))
assert "TAKE A BREAK" not in asked(lambda: dialogue_video.write_episode(acc=get_account("duke_biscuit")))
for _ in range(40):
    p = asked(lambda: story_bank.generate_story_via_claude(api_key="x", rest={"wedding": "w"}))
    assert "TAKE A BREAK FROM: weddings" in p and "centre this story on a WEDDING" not in p
assert "TAKE A BREAK" not in asked(lambda: story_bank.generate_story_via_claude(api_key="x"))
# StoryPulse's one-week try-out: mostly short revenge stories, back to normal by itself afterwards
from collections import Counter
from datetime import date
t = get_account("storypulseofficial").story_test
assert not get_account("duke_biscuit").story_test and abs(sum(t["genres"].values()) - 1) < 1e-9
assert story_bank.test_running(t, date(2027, 1, 7)) == t and story_bank.test_running(t, date(2027, 1, 8)) == {} == story_bank.test_running({}) == story_bank.test_running({"genres": {}})


def kinds(test, n=400):
    k = Counter()
    for _ in range(n):
        p = asked(lambda: story_bank.generate_story_via_claude(api_key="x", test=test))
        k["revenge"] += "malicious compliance" in p
        k["short"] += "about 25 seconds" in p or "about 30 seconds" in p
    return k["revenge"] / n, k["short"] / n


on, off = kinds(t | {"until": "2999-01-01"}), kinds(t | {"until": "2020-01-01"})
assert on[0] > 0.5 and on[1] > 0.75 and off[0] < 0.36 and off[1] < 0.4, (on, off)
print("flops ok")
