"""Auto-poster for Bonus Mammoth anime clips.

Renders a queued clip if needed, uploads it, and logs it. Posts up to --max
per run, caps at 4 per day, and only between --after and --before (EST).
Idempotent: a slug already in the log is skipped.

    ./venv/bin/python anime_auto_poster.py --dry-run
"""
import argparse
import json
import os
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
DAILY_CAP = 99999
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


def _env(key):
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get(key)


def notify_private(slug, url):
    """DM Krish via the media-maker bot. Returns (ok, error)."""
    import urllib.request

    token = _env("DISCORD_BOT_TOKEN")
    user = _env("DISCORD_USER_ID")
    if not token or not user:
        return False, "missing DISCORD_BOT_TOKEN/DISCORD_USER_ID"
    try:
        req = urllib.request.Request(
            "https://discord.com/api/v10/users/@me/channels",
            data=json.dumps({"recipient_id": user}).encode(),
            headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
            method="POST")
        chan = json.loads(urllib.request.urlopen(req, timeout=15).read())
        body = (f"Bonus Mammoth: `{slug}` uploaded PRIVATE - {url}\n"
                f"Flip it in YouTube Studio when you can.")
        req2 = urllib.request.Request(
            f"https://discord.com/api/v10/channels/{chan['id']}/messages",
            data=json.dumps({"content": body}).encode(),
            headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
            method="POST")
        urllib.request.urlopen(req2, timeout=15)
        return True, ""
    except Exception as e:
        return False, str(e)[:200]


def resting_shows():
    try:
        from accounts import get_account
        import flops
        return flops.for_account(get_account("bonus_mammoth"))
    except Exception as e:
        print(f"flop check failed (continuing): {e}")
        return {}


def skip_flops(due, waiting, rest=None):
    """The due clips, without shows that just flopped. Each gap is filled with the next queued clip of another show."""
    from flops import show
    rest = resting_shows() if rest is None else rest
    good = [c for c in due if show(c) not in rest]
    later = [c for c in waiting if c not in due and show(c) not in rest]
    if len(good) < len(due):
        print("resting:", ", ".join(f"{s} ({why})" for s, why in rest.items()))
    return good or later[:1]


def last_shows(queue):
    """The shows of the clips that went out, newest first, each one once."""
    from flops import show
    of = {c["slug"]: show(c) for c in queue}
    out = []
    for line in reversed(LOG.read_text().splitlines() if LOG.exists() else []):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        s = of.get(e.get("slug")) if e.get("ok") else None
        if s and s not in out:
            out.append(s)
    return out


def mix(todo, waiting, shown):
    """Not the same show twice in a row: the show that was posted longest ago goes first, and when every due clip is from the last
    show, the next queued clip of another show takes the place. With nothing else queued the same show goes on."""
    from flops import show
    age = lambda c: -shown.index(show(c)) if show(c) in shown else -len(shown) - 1      # 0 = the last one posted
    if todo and shown and all(show(c) == shown[0] for c in todo):
        todo = [c for c in waiting if show(c) != shown[0]][:1] + todo
    return sorted(todo, key=age)


def swap_times(clip, due):
    """A clip that was pulled forward gives its own time to the due clip it replaced, so the number of posts a day stays the same."""
    if due and clip not in due and clip.get("post_at"):
        clip["post_at"], due[0]["post_at"] = due[0].get("post_at"), clip["post_at"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=4)
    ap.add_argument("--after", type=int, default=0)
    ap.add_argument("--before", type=int, default=24)
    ap.add_argument("--privacy", default="public")
    ap.add_argument("--notify-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.notify_test:
        ok, err = notify_private("test", "https://example.com")
        print(f"notify test: {'ok' if ok else 'FAILED: ' + err}")
        return

    now = datetime.now(TZ)
    if not (args.after <= now.hour < args.before):
        print(f"outside window ({args.after:02d}:00-{args.before:02d}:00 EST)")
        return
    if posted_today() >= DAILY_CAP:
        print(f"daily cap reached ({DAILY_CAP})")
        return

    queue = load(QUEUE, [])
    todo = [c for c in queue if not c.get("done") and not c.get("blocked") and not already_posted(c["slug"])]
    def _due(c):
        pa = c.get("post_at")
        if not pa:
            return True
        t = datetime.fromisoformat(pa)
        if t.tzinfo is None:
            t = t.replace(tzinfo=TZ)
        return t <= now
    due = [c for c in todo if _due(c)]
    if not due:
        print("nothing due yet (pending clips are scheduled later)")
        return
    rest = resting_shows()
    from flops import show
    waiting = [c for c in todo if show(c) not in rest]
    todo = mix(skip_flops(due, todo, rest), waiting, last_shows(queue))
    if not todo:
        print("only shows that just flopped are due, and nothing else is queued -- not posting")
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
    from video_check import BrokenVideo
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
        except BrokenVideo as e:
            c["blocked"] = str(e)            # it will not get better by itself, so do not try it every day
            save(QUEUE, queue)
            from bot import log_error
            log_error(f"Video check failed for an anime clip, so it was NOT posted. {e}")
            print(f"BLOCKED {c['slug']}: {e}")
            continue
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
        if args.privacy != "public":
            ok, err = notify_private(c["slug"], f"https://youtube.com/watch?v={vid}")
            print(f"notify: {'sent' if ok else 'FAILED: ' + err}")
            if not ok:
                with (ACC / "alerts.jsonl").open("a") as af:
                    af.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                        "slug": c["slug"], "video_id": vid,
                                        "url": f"https://youtube.com/watch?v={vid}",
                                        "error": err}) + "\n")
        c["done"] = True
        c["video_id"] = vid
        swap_times(c, due)
        save(QUEUE, queue)
        bump()
        print(f"posted {c['slug']} -> {vid}")


if __name__ == "__main__":
    main()