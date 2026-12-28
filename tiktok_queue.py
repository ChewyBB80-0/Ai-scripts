"""
tiktok_queue.py
Approval gate for TikTok. Rendered videos land here instead of going straight
to TikTok; the Discord bot DMs a preview with Approve / Skip buttons and only
publishes once the owner taps Approve.

Two reasons it works this way:
  1. TikTok's Direct Post UX guidelines expect the creator to review a post
     before it goes live. One tap on a phone satisfies that without having to
     open the TikTok app at posting time.
  2. It publishes the same way before and after the production audit --
     approve() direct-posts when the video.publish scope is actually granted
     and quietly falls back to the draft inbox until then. Nothing to rewire
     on the day the audit lands.

Queue lives in output/tiktok_queue.json. Statuses: pending -> posted / skipped
/ failed.
"""

import json
import re
import subprocess
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).parent
QUEUE_FILE = ROOT / "output" / "tiktok_queue.json"
KEEP = 60          # rows of history to retain


def _load() -> list:
    try:
        return json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save(rows: list):
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE_FILE.write_text(json.dumps(rows[-KEEP:], indent=1), encoding="utf-8")


def add(video_path: str | Path, title: str = "", caption: str = "") -> str:
    """Queue a rendered video for TikTok approval. Returns the queue id.
    Re-queuing the same file is a no-op so a retried run can't double-post."""
    video_path = Path(video_path)
    rows = _load()
    for r in rows:
        if Path(r["video"]).name == video_path.name and r["status"] in ("pending", "posted"):
            return r["id"]
    qid = uuid.uuid4().hex[:8]
    rows.append({
        "id": qid, "video": str(video_path),
        "title": title or video_path.stem.replace("_", " "),
        "caption": caption, "status": "pending", "notified": False,
        "queued": time.strftime("%Y-%m-%dT%H:%M:%S"), "note": "",
    })
    _save(rows)
    return qid


def get(qid: str) -> dict | None:
    return next((r for r in _load() if r["id"] == qid), None)


def pending() -> list:
    return [r for r in _load() if r["status"] == "pending"]


def unnotified() -> list:
    """Pending rows the owner hasn't been DM'd about yet."""
    return [r for r in _load() if r["status"] == "pending" and not r.get("notified")]


def mark_notified(qid: str):
    rows = _load()
    for r in rows:
        if r["id"] == qid:
            r["notified"] = True
    _save(rows)


def _set(qid: str, status: str, note: str = ""):
    rows = _load()
    for r in rows:
        if r["id"] == qid:
            r["status"], r["note"] = status, note
    _save(rows)


def _tk_paths():
    """Import the browser uploader. It lives under uploader/ and imports its own
    conf/utils modules, so uploader/ has to be on sys.path for the import to work."""
    import sys
    updir = str(ROOT / "uploader")
    if updir not in sys.path:
        sys.path.append(updir)
    from uploader.tk_uploader.main_chrome import TiktokVideo
    return TiktokVideo


def cookie_file() -> Path:
    """TikTok web session (storage_state). Synced to cookies/account.json; the
    repo default location is cookies/tk_uploader/account.json."""
    for p in (ROOT / "uploader" / "cookies" / "tk_uploader" / "account.json",
              ROOT / "uploader" / "cookies" / "account.json"):
        if p.exists():
            return p
    return ROOT / "uploader" / "cookies" / "account.json"


def can_direct_post(refresh: bool = False) -> bool:
    """True when approving publishes straight to TikTok with no manual tap.
    With the browser session that is always the case -- no API scope involved."""
    return cookie_file().exists()


def thumbnail(video_path: str | Path) -> Path | None:
    """Grab a frame so the Discord preview shows something even when the video
    itself is too big to attach. Returns None if ffmpeg isn't available."""
    video_path = Path(video_path)
    out = ROOT / "output" / f".thumb_{video_path.stem}.jpg"
    if out.exists():
        return out
    try:
        from ffmpeg_setup import ensure_ffmpeg
        ensure_ffmpeg()          # puts ffmpeg on PATH; the rest of the code
    except Exception:            # invokes it by name, same as assemble.py
        pass
    try:
        subprocess.run(["ffmpeg", "-y", "-ss", "1.5", "-i", str(video_path),
                        "-frames:v", "1", "-vf", "scale=360:-1", str(out)],
                       capture_output=True, timeout=60)
        return out if out.exists() else None
    except Exception:
        return None


def _video_path(row: dict) -> Path:
    """Absolute patath to a queued render. Rows created on the PC carry Windows
    backslashes and relative paths; rebuild them against ROOT so they resolve
    on the playbox."""
    raw = str(row.get("video", "")).replace("\\", "/")
    p = Path(raw)
    return p if p.is_absolute() else (ROOT / p)


def _tags_from_caption(caption: str) -> list[str]:
    """Hashtags live in the caption text; the browser uploader types the title
    as plain text and appends each tag as '#tag ', so split them out. Returned
    without the leading '#' (the uploader adds it back)."""
    return [w[1:] for w in (caption or "").split() if w.startswith("#") and len(w) > 1]


def _caption_title(row: dict) -> tuple[str, list[str]]:
    """Title text for the TikTok caption box + its hashtags. The queue stores the
    full caption the channel wrote for the post (paragraphs + trailing hashtags).
    Strip the standalone hashtag tokens, keep the line structure intact."""
    caption = (row.get("caption") or "").strip()
    if not caption:
        return row.get("title", ""), []
    tags = _tags_from_caption(caption)
    paras = []
    for para in re.split(r"\n\s*\n", caption):
        words = [w for w in para.split() if not (w.startswith("#") and len(w) > 1)]
        if words:
            paras.append(" ".join(words))
    return ("\n\n".join(paras) or row.get("title", "")), tags


def approve(qid: str) -> str:
    """Publish an approved video through the logged-in TikTok web session.
    Blocks while the browser uploads and posts. Returns a human-readable result."""
    row = get(qid)
    if not row:
        return "That video is no longer in the queue."
    if row["status"] != "pending":
        return f"Already {row['status']} — nothing to do."
    path = _video_path(row)
    if not path.exists():
        _set(qid, "failed", "file deleted")
        return f"The render is gone ({path.name}) — it was probably cleaned up."
    cookie = cookie_file()
    if not cookie.exists():
        _set(qid, "failed", "no TikTok session")
        return ("No TikTok web session on the playbox — log in on the PC and "
                "copy cookies/account.json across.")
    import asyncio
    try:
        TiktokVideo = _tk_paths()
        title, tags = _caption_title(row)
        app = TiktokVideo(title=title, file_path=str(path), tags=tags,
                          publish_date=0, account_file=str(cookie))
        res = asyncio.run(app.main())
    except Exception as e:
        _set(qid, "failed", str(e)[:300])
        return f"TikTok upload failed: {e}"
    if not (res or {}).get("published"):
        _set(qid, "failed", "browser did not confirm publish")
        return (f"TikTok didn't confirm the post for {row['title']} — check "
                "TikTok Studio, then re-approve if it's missing.")
    vid = res.get("video_id") or ""
    _set(qid, "posted", vid or "posted (no video id)")
    return f"Posted to TikTok — {row['title']}" + (f" (video {vid})" if vid else "")


def skip(qid: str) -> str:
    row = get(qid)
    if not row:
        return "That video is no longer in the queue."
    if row["status"] != "pending":
        return f"Already {row['status']}."
    _set(qid, "skipped")
    return f"Skipped — {row['title']} won't go to TikTok."


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for r in _load()[-15:]:
            print(f"{r['id']}  {r['status']:8} {r['title'][:55]}")
        print(f"\ndirect posting available: {can_direct_post()}")
    elif cmd == "add" and len(sys.argv) > 2:
        print("queued:", add(sys.argv[2]))
    elif cmd == "approve" and len(sys.argv) > 2:
        print(approve(sys.argv[2]))
    elif cmd == "skip" and len(sys.argv) > 2:
        print(skip(sys.argv[2]))
    else:
        print("usage: tiktok_queue.py [list | add <video> | approve <id> | skip <id>]")
