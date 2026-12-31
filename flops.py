"""
flops.py -- which topics a channel leaves alone for a while (owner's rule, 2026-12-31: a flop is not made again, move on).

A topic rests when its last two counted videos did under 60% of what the videos posted around the same days did, so a slow
week for the whole channel is not blamed on one topic. On the advice channels it also rests when it has taken over: 4 of
the last 12 videos. It may come back two weeks after its last video. Nothing is stored; it is worked out from the views.

    python flops.py            # what rests right now, for every channel

What a "topic" is: a word from the video's own subject (advice channels), a theme (stories), a show (anime clips).
The town channel has its own version in town/series.py, because there a whole story is dropped.
"""
import csv
import json
import re
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
FLOP = 0.6
REST_DAYS = 14
COUNTED_HOURS = 24         # younger videos are still collecting views
MIN_USUAL = 10             # below this many views, differences are pure luck
TOO_OFTEN, OF_THE_LAST = 4, 12
STALE_HOURS = 48           # never judge by old numbers

THEMES = {"family": r"dad|mom|mother|father|brother|sister|uncle|aunt|cousin|parents?|grand\w+|in-laws?",
          "hoa": r"hoa|neighbou?rs?", "wedding": r"wedding|fianc\w*|bride\w*|engagement", "landlord": r"landlord|lease|tenant"}
_DULL = set("""dog dogs car cars the and for with from your how why after before when not does are can its vs of in to on
myth myths prevention prevent frequency risk risks cost costs costly sign signs warning cause causes safe safety real fake best
common mistake mistakes timing time daily annual effectiveness necessity need use using avoid saves saving money owner owners
new brand old down off out gets still while over under first check checks wrong right too much many""".split())


def words(stem):
    """The subject words of a video's file name: dog_bowl_placement_near_water -> bowl, placement, near, water."""
    return {re.sub(r"(?<!s)s$", "", w) for w in re.findall(r"[a-z]+", str(stem).lower()) if len(w) > 2 and w not in _DULL}


def themes(title):
    return {k for k, p in THEMES.items() if re.search(rf"\b(?:{p})\b", str(title).lower())}


def show(clip):
    """The show an anime clip is from."""
    return str(clip.get("anime") or str(clip.get("yt_title", "")).split("|")[-1].split("#")[0]).strip().lower()


def resting(videos, topics_of, often=False, now=None, at_least=2):
    """{topic: why}. videos: rows of channel_stats.json. topics_of(video) -> set of topics. at_least: a word seen in fewer
    videos than this is not a topic of the channel."""
    now = now or datetime.now(timezone.utc)
    when = lambda v: datetime.fromisoformat(v["publishedAt"].replace("Z", "+00:00"))
    live = sorted((v for v in videos if v.get("publishedAt") and v.get("privacy", "public") == "public" and when(v) <= now), key=when)
    old = [v for v in live if when(v) <= now - timedelta(hours=COUNTED_HOURS)]
    seen, out, fresh_hit = {}, {}, set()
    for i, v in enumerate(old):
        near = [x["views"] for x in old[max(0, i - 8):i + 9] if x is not v]
        usual = statistics.median(near) if len(near) >= 5 else 0
        for t in topics_of(v):
            seen.setdefault(t, []).append((when(v), v["views"], v["views"] / usual if usual >= MIN_USUAL else None))
    usual = statistics.median(v["views"] for v in old[-9:]) if len(old) >= 5 else 0
    for v in live[len(old):]:                     # too young to call a flop, but a good start already counts
        if usual and v["views"] >= usual:
            fresh_hit |= topics_of(v)
    for t, rows in seen.items():
        last = rows[-2:]
        if (len(rows) >= at_least and len(last) == 2 and t not in fresh_hit and all(r[2] is not None for r in last) and last[-1][0] > now - timedelta(days=REST_DAYS)
                and statistics.mean(r[2] for r in last) < FLOP):
            out[t] = f"last two got {last[0][1]} and {last[1][1]} views, well under the videos around them"
    if often:
        for t, n in Counter(t for v in live[-OF_THE_LAST:] for t in topics_of(v)).items():
            if n >= TOO_OFTEN:
                out.setdefault(t, f"{n} of the last {OF_THE_LAST} videos were about it")
    return out


def for_account(acc, now=None):
    """What rests on this channel. {} whenever it cannot tell: this must never cost a post."""
    try:
        stats = json.loads((ROOT / Path(acc.out_dir) / "channel_stats.json").read_text(encoding="utf-8"))
        now = now or datetime.now(timezone.utc)
        if now - datetime.fromisoformat(stats["fetchedAt"]) > timedelta(hours=STALE_HOURS):
            return {}
        kind = getattr(acc, "content_type", "story")
        if kind == "story":
            return resting(stats["videos"], lambda v: themes(v.get("title")), now=now)
        if kind == "dialogue":
            with open(ROOT / Path(acc.post_log), encoding="utf-8", newline="") as f:
                stem = {r["video_id"]: r["story_title"] for r in csv.DictReader(f) if r.get("video_id")}
            return resting(stats["videos"], lambda v: words(stem.get(v["videoId"], "")), often=True, now=now, at_least=3)
        if kind == "anime":
            clips = {c["video_id"]: show(c) for c in json.loads((ROOT / "anime_queue.json").read_text(encoding="utf-8")) if c.get("video_id")}
            return resting(stats["videos"], lambda v: {clips[v["videoId"]]} if clips.get(v["videoId"]) else set(), now=now)
    except Exception as e:
        print(f"[{getattr(acc, 'id', '?')}] flops: cannot tell ({type(e).__name__}: {e})")
    return {}


if __name__ == "__main__":
    from accounts import load_accounts
    for a in load_accounts():
        print(a.id, for_account(a) or "-- nothing rests")
