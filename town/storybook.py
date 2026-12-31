"""Every story of the town show in one readable file: what was posted, how it did, and what is written ahead.

    python town/storybook.py --account thisseriesexe > stories.md

A story that does very well becomes one long YouTube video. LONG_VIEWS and LONG_PARTS say when that is worth it."""
import json, sys
from datetime import datetime
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import series

LONG_VIEWS, LONG_PARTS = 10_000, 5
NAMES = {"": "🔋", "hugs": "🤗", "lies": "🤥", "kingdom": "👑", "planet": "🪐", "hotel": "🗝️", "vending": "🗡️", "shoe": "👞", "school": "📄"}


def numbers(acc, part, stats):
    """(views today or on day one, link) of one posted part."""
    out = series.TOWN.parent / acc.out_dir
    try:
        caption = (out / f"town_{part['slug']}_caption.txt").read_text(encoding="utf-8")
    except OSError:
        caption = part.get("caption") or " "
    now = series.day_one(acc, {"title": part["title"], "caption": caption})
    vid = next((v["videoId"] for v in stats.get("videos", []) if v.get("title", "").strip() == part["title"].strip()), None)
    return max(now or 0, part.get("views") or 0), f"https://youtube.com/shorts/{vid}" if vid else None


def written(lane, slug, vote, used, number, winners="ab", seen=None):
    """The parts written ahead, in order, each once: [(part number, what it follows, episode)]."""
    seen, out = set() if seen is None else seen, []
    for w in winners:
        ep = series.prepped(lane, slug, w, vote[w], used, lambda _: None)
        if ep is None:
            if (number, vote[w]) not in seen:
                seen.add((number, vote[w]))
                out.append((number, vote[w], None))
        elif (number, ep["title"]) not in seen:
            seen.add((number, ep["title"]))
            out.append((number, vote[w], ep))
            out += written(lane, "", ep["vote"], used | {ep["title"]}, number + 1, seen=seen)
    return out


def book(acc, now=None, trends=series.trend_ideas):
    stats = series._read(series.TOWN.parent / acc.out_dir / "channel_stats.json", {})
    top = [f"# In This Town: every story\n\nUpdated {(now or datetime.now()):%Y-%m-%d %H:%M}\n",
           "| Story | Parts posted | Views | Votes | Parts ready | Long video? |", "|---|---|---|---|---|---|"]
    body = []
    for lane, (first, premise) in series.LANES.items():
        state = series.load(acc, lane)
        cur = state["current"]
        parts = [{"premise": premise, "season": 1} | {k: v for k, v in h.items() if v is not None} for h in state["history"] + ([cur] if cur else [])]
        live = max([p["season"] for p in parts], default=1)
        for season in sorted({p["season"] for p in parts} or {1}):
            here = [p for p in parts if p["season"] == season]
            posted = [p for p in here if p.get("posted_at")]
            name = f"{NAMES.get(lane, '🏘️')} {here[0]['premise'] if here else premise}"
            found = [numbers(acc, p, stats) for p in posted]
            views, votes = sum(v for v, _ in found), sum(sum((p.get("counts") or {}).values()) for p in posted)
            good = views >= LONG_VIEWS and len(posted) >= LONG_PARTS
            top.append(f"| {name} | {len(posted)} | {views:,} | {votes} | {series.ahead(acc, lane) if season == live else 'finished'} | "
                       + ("**YES, make it!**" if good else f"not yet: {views:,} of {LONG_VIEWS:,} views, {len(posted)} of {LONG_PARTS} parts") + " |")
            body.append(f"\n---\n\n# {name}\n")
            for n, p in enumerate(here, 1):
                views, link = found[posted.index(p)] if p in posted else (0, None)
                body.append(f"## Part {n}: {p['title']}\n")
                body.append((f"Posted {p['posted_at'][:10]} · {views:,} views" + (f" · [watch]({link})" if link else "")) if p in posted else "Video made, waiting for its turn")
                body.append(f"\n{p.get('spoken', '')}\n")
                body.append(f"**Vote:** A) {p['vote']['a']} · B) {p['vote']['b']}" + (f" → **{p['winner'].upper()} won** ({p['counts']['a']} to {p['counts']['b']}"
                            + (", the pigeon broke the tie)" if p.get("by") != "viewers" else ")") if p.get("winner") else "") + "\n")
            if season == live and here:
                for n, follows, ep in written(lane, here[-1]["slug"], here[-1]["vote"], {p["title"] for p in parts}, len(here) + 1, here[-1].get("winner") or "ab"):
                    if ep is None:
                        body.append(f"## Part {n}, if \"{follows}\" wins\n\n⚠️ Not written yet\n")
                    else:
                        body.append(f"## Part {n}, if \"{follows}\" wins: {ep['title']}\n\nWritten, not posted\n\n{series.spoken(ep)}\n\n**Vote:** A) {ep['vote']['a']} · B) {ep['vote']['b']}\n")
    failed = []
    ideas = trends(failed.append, most=10, hours=24 * 7, latest=False)         # to use when writing the next parts
    if failed:
        body.append(f"\n---\n\n# Trend ideas this week\n\nCould not be read ({failed[-1]}).")
    elif ideas:
        body.append("\n---\n\n# Trend ideas this week\n\nFrom an automatic web scrape. Use one only if it belongs in a story; "
                    "a part that does can say so with a \"trend\" line in its file.\n\n" + "\n".join(f"- {i}" for i in ideas))
    return "\n".join(top + body) + "\n"


if __name__ == "__main__":
    import argparse
    from accounts import get_account
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--account", required=True)
    sys.stdout.reconfigure(encoding="utf-8")
    import env_file
    env_file.load()                       # a run by hand has no credentials otherwise
    print(book(get_account(ap.parse_args().account)))
