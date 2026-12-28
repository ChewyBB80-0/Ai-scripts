"""
anime_clip.py
One-shot renderer + private uploader for anime clip Shorts (Bonus Mammoth).

Renders each clip from a batch spec (JSON) as a 9:16 vertical short:
  - trims [in, out] from the downloaded source mp4
  - 1080x1920 blurred fill (no center crop -- wide fight frames survive)
  - hook text burned in for the first 3.5s
  - bottom title bar for the whole clip
  - original audio, 0.3s fade out
Then uploads each as PRIVATE to the spec's account (Krish reviews, then
publishes). Copyright is the operator's call, not this script's.

Usage (on the playbox, cwd=~/media_maker):
    ./venv/bin/python anime_clip.py --spec output/accounts/bonus_mammoth/anime_batch1.json

Spec shape:
{
  "account": "bonus_mammoth",
  "clips": [
    {"slug": "jjk_gojosukuna",
     "source": "/abs/path/to/source.mp4",
     "in": 25, "out": 80,
     "hook": "GOJO VS SUKUNA\\nTHE FIGHT THAT BROKE THE SCALE",
     "title": "JUJUTSU KAISEN",
     "yt_title": "Gojo vs Sukuna ... #shorts",
     "yt_description": "...",
     "tags": ["anime", "jujutsu kaisen"]}
  ]
}
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

from accounts import get_account, paths  # noqa: E402
from youtube_upload import upload_video  # noqa: E402
from video_check import BrokenVideo  # noqa: E402

HOOK_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TITLE_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def ffmpeg_available() -> bool:
    if shutil.which("ffmpeg"):
        return True
    import ffmpeg_setup
    return ffmpeg_setup.ensure_ffmpeg()


def has_audio(src: Path) -> bool:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(src)],
        capture_output=True, text=True)
    return "audio" in r.stdout


def render_clip(clip: dict, work_dir: Path) -> Path:
    src = Path(clip["source"])
    dur = round(clip["out"] - clip["in"], 3)
    out = work_dir / f"{clip['slug']}_short.mp4"
    hook_txt = work_dir / f"{clip['slug']}_hook.txt"
    title_txt = work_dir / f"{clip['slug']}_title.txt"
    hook_txt.write_text(clip["hook"].replace("\\n", "\n"))
    title_txt.write_text(clip["title"])

    fc = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,gblur=sigma=25,eq=brightness=-0.10[bg];"
        "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[base];"
        f"[base]drawtext=fontfile={HOOK_FONT}:textfile={hook_txt}:"
        "fontsize=64:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=16:"
        "x=(w-text_w)/2:y=h*0.08:enable='between(t,0,3.5)',"
        f"drawtext=fontfile={TITLE_FONT}:textfile={title_txt}:"
        "fontsize=40:fontcolor=white:borderw=3:bordercolor=black:"
        "x=(w-text_w)/2:y=h-130:enable='gte(t,0.5)'[vo]"
    )
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", str(clip["in"]), "-t", str(dur), "-i", str(src),
        "-filter_complex", fc,
        "-map", "[vo]",
    ]
    if has_audio(src):
        cmd += ["-map", "0:a", "-af", f"afade=t=out:st={dur - 0.3:.3f}:d=0.3"]
    else:
        cmd += ["-an"]
    cmd += [
        "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {clip['slug']}:\n{r.stderr[-2000:]}")
    return out


def build_description(clip: dict) -> str:
    """Thin AniDen-style description: name the source show, one hook line, #shorts,
    and a no-rights source credit. Shorts discovery lives in the title + first 3
    tags, not the description, so keep it lean but strike-safe."""
    hook = clip.get("hook", "").replace("\\n", "\n").strip()
    head = "\n".join([l for l in hook.splitlines() if l.strip()][:2])
    tags = [t for t in clip.get("tags", []) if t not in ("anime", "shorts")]
    show = clip.get("anime") or clip.get("show") or (tags[0] if tags else "")
    opener = f"Anime name: {show}" if show else "Anime name: (unlisted)"
    credit = f"Source: {show} (clip, fair use, no rights claimed)." if show else "Source: anime clip (fair use)."
    ht = " ".join(["#shorts", "#anime"] + [f"#{t.replace(' ', '_')}" for t in tags[:2]])
    return "\n\n".join(p for p in [opener, head, credit, ht] if p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--no-upload", action="store_true",
                    help="render only; skip the private upload")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text())

    acc = get_account(spec["account"])
    p = paths(acc)
    work = p["out_dir"] / "anime_clips"
    work.mkdir(parents=True, exist_ok=True)
    if not ffmpeg_available():
        raise SystemExit("ffmpeg not available")

    results = []
    for clip in spec["clips"]:
        print(f"\n=== rendering {clip['slug']} ({clip['in']}s->{clip['out']}s) ===")
        out = render_clip(clip, work)
        size_mb = out.stat().st_size // (1024 * 1024)
        print(f"    {out.name}  {size_mb} MB")
        row = {"slug": clip["slug"], "file": str(out), "size_mb": size_mb}
        if not args.no_upload:
            try:
                vid = upload_video(
                    str(out),
                    title=clip["yt_title"],
                    description=build_description(clip),
                    tags=clip.get("tags", []),
                    category_id="24",
                    privacy_status="private",
                    token_file=str(p["yt_token"]),
                    channel_id=spec.get("channel_id"),
                )
            except BrokenVideo as e:          # keep the ids of the ones already uploaded
                print(f"    NOT uploaded, the video is broken: {e}")
                results.append(row | {"error": str(e)})
                continue
            row["video_id"] = vid
            row["url"] = f"https://youtube.com/watch?v={vid}"
        results.append(row)

    out_json = work / "batch_results.json"
    out_json.write_text(json.dumps(results, indent=2))
    print(f"\n=== batch done -> {out_json} ===")
    for r in results:
        print(f"  {r['slug']:20s} {r.get('url', '(rendered, not uploaded)')}")


if __name__ == "__main__":
    main()
