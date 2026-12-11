"""Source anime clips into the Bonus Mammoth pool.

Searches YouTube per query, downloads a 60-second segment per new video, and
records it in sources/manifest.json. It never uploads - the spec step decides
what gets rendered and posted.

    ./venv/bin/python anime_source.py --limit 6
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "output/accounts/bonus_mammoth/sources"
MANIFEST = OUT / "manifest.json"
SEGMENT_END = 60


def load_manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return []


def save_manifest(entries):
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(entries, indent=2))


def search(query, n=6):
    cmd = [sys.executable, "-m", "yt_dlp", "--flat-playlist", "--skip-download",
           "--dump-single-json", f"ytsearch{n}:{query}"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        print(f"search timeout ({query})")
        return []
    try:
        info = json.loads(r.stdout)
    except ValueError:
        return []
    return info.get("entries") or []


def download(video_id, url):
    outtmpl = str(OUT / "%(id)s.%(ext)s")
    cmd = [sys.executable, "-m", "yt_dlp",
           "--download-sections", f"*0-{SEGMENT_END}",
           "--force-keyframes-at-cuts",
           "--socket-timeout", "20",
           "--retries", "2",
           "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
           "--merge-output-format", "mp4",
           "--no-playlist",
           "-o", outtmpl, url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        print(f"download timeout ({video_id})")
        return None
    mp4 = OUT / f"{video_id}.mp4"
    return mp4 if mp4.exists() else None


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 1)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--per-query", type=int, default=1)
    ap.add_argument("--queries", default="anime_queries.json")
    args = ap.parse_args()

    queries = json.loads(Path(args.queries).read_text())
    manifest = load_manifest()
    seen = {e["id"] for e in manifest}
    added = 0
    per_query = {}

    for q in queries:
        if added >= args.limit:
            break
        query = q["query"] if isinstance(q, dict) else q
        if per_query.get(query, 0) >= args.per_query:
            continue
        print(f"\n== {query}", flush=True)
        took = 0
        for entry in search(query):
            video_id = entry.get("id")
            if not video_id or video_id in seen:
                continue
            url = entry.get("url") or entry.get("webpage_url") or f"https://www.youtube.com/watch?v={video_id}"
            if entry.get("duration") and entry["duration"] < 20:
                continue
            path = download(video_id, url)
            if not path:
                continue
            dur = probe_duration(path)
            if dur is None or dur < 15:
                print(f"  skipped too short ({video_id})")
                continue
            item = {
                "id": video_id,
                "url": url,
                "title": entry.get("title", ""),
                "channel": entry.get("channel") or entry.get("uploader") or "",
                "duration": dur,
                "query": query,
                "file": str(path),
                "found": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            manifest.append(item)
            seen.add(video_id)
            save_manifest(manifest)
            added += 1
            took += 1
            per_query[query] = took
            print(f"  + {video_id}  {dur}s  {item['title'][:70]}", flush=True)
            if added >= args.limit or took >= args.per_query:
                break

    print(f"\n{added} new, {len(manifest)} total in sources/")


if __name__ == "__main__":
    main()