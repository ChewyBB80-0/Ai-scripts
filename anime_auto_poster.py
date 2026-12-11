"""Auto-poster for Bonus Mammoth anime clips.

Renders a queued clip if needed, uploads it, and logs it. Posts up to --max
per run, caps at 4 per day, and only between --after and --before (EST).
Idempotent: a slug already in the log is skipped.

    ./venv/bin/python anime_auto_poster.py --dry-run
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent
ACC = ROOT / "output/accounts/bonus_mammoth"
QUEUE = ROOT / "anime_queue.json"
LOG = ACC / "auto_poster.jsonl"
STATE = ACC / "auto_poster_state.json"
CLIPS = ACC / "anime_clips"
TZ = ZoneInfo("America/New_York")
DAILY_CAP = 4
TOKEN = ROOT / "token_bonus_mammoth.json"
CHANNEL = "UC6y42q3Q90GpXqqM57nZPZA"
SYSTEM = "anime_auto_poster"


def load(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def save(p, obj):
    p.write_text(json.dumps(obj, indent=2))


def already_posted(slug):
    if not LOG.exists():
        return False
    for line in LOG.read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("slug") == slug and e.get("ok"):
            return True
    return False


def today_key():
    return datetime.now(TZ).strftime("%Y-%m-%d")


def posted_today():
    return int(load(STATE, {}).get(today_key(), 0))


def bump():
    st = load(STATE, {})
    k = today_key()
    st[k] = int(st.get(k, 0)) + 1
    save(STATE, st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=1)
    ap.add_argument("--after", type=int, default=12)
    ap.add_argument("--before", type=int, default=21)
    ap.add_argument("--privacy", default="public")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    now = datetime.now(TZ)
    if not (args.after <= now.hour < args.before):
        print(f"outside window ({args.after:02d}:00-{args.before:02d}:00 EST)")
        return
    if posted_today() >= DAILY_CAP:
        print(f"daily cap reached ({DAILY_CAP})")
        return

    queue = load(QUEUE, [])
    todo = [c for c in queue if not c.get("done") and not already_posted(c["slug"])]
    if not todo:
        print("queue empty")
        return
    room = DAILY_CAP - posted_today()
    todo = todo[: min(args.max, room)]
    if args.dry_run:
        for c in todo:
            print(f"would post [{SYSTEM}] {c['slug']} <- {c['source']}")
        return

    sys.path.insert(0, str(ROOT))
    import anime_clip
    from youtube_upload import upload_video
    from googleapiclient.discovery import build
    from google.oauth2.credentials import Credentials

    tok = json.load(open(TOKEN))
    yt = build("youtube", "v3", credentials=Credentials.from_authorized_user_info(tok, tok["scopes"]))

    for c in todo:
        out = CLIPS / f"{c['slug']}_short.mp4"
        if not out.exists():
            anime_clip.render_clip(c, CLIPS)
        try:
            vid = upload_video(
                str(out),
                title=c["yt_title"],
                description=anime_clip.build_description(c),
                tags=c.get("tags", []),
                category_id="24",
                privacy_status=args.privacy,
                token_file=str(TOKEN),
                channel_id=CHANNEL,
            )
        except Exception as e:
            print(f"FAIL {c['slug']}: {str(e)[:200]}")
            continue
        with LOG.open("a") as f:
            f.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "system": SYSTEM,
                "slug": c["slug"], "ok": True, "video_id": vid,
                "url": f"https://youtube.com/watch?v={vid}",
                "privacy": args.privacy,
            }) + "\n")
        c["done"] = True
        c["video_id"] = vid
        save(QUEUE, queue)
        bump()
        print(f"posted {c['slug']} -> {vid}")


if __name__ == "__main__":
    main()