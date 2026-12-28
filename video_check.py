"""Last look at a finished video before it is posted, on every channel.

    python video_check.py output/some_video.mp4 [more.mp4 ...]     # report only, changes nothing

prepare(path) is what the posting code calls. It
  1. refuses a video that is plainly broken (black, stuck on one picture, silent, cut off), and
  2. sets the volume to TARGET_LUFS, the level other Shorts and Reels play at.

Only clear faults are refused: a wrong "no" stops a channel, so anything arguable goes out. If the check itself
cannot run (ffmpeg missing, a timeout), the video is posted as it is and the reason is logged.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

TARGET_LUFS, TOLERANCE, PEAK_DB = -15.0, 1.5, -1.5
MIN_SECONDS = 4.0
MAX_BLACK, MAX_BLACK_SHARE = 3.0, 0.25      # seconds in one go, share of the whole video
MAX_FROZEN = 12.0                           # seconds without a single visible change
MAX_SILENCE = 6.0                           # seconds in one go
MAX_DECODE_ERRORS = 20
TOO_QUIET = -45.0                           # LUFS: as good as no sound
MAX_BLOCKS_A_DAY = 2                        # then the channel waits, so a fault cannot render all day


class BrokenVideo(Exception):
    """The video must not be posted. The message says why, in plain words."""


def _run(cmd, timeout):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def inspect(path, picture: bool = True) -> dict:
    """What is in the file, from one quick pass over it. picture=False reads only the sound."""
    r = _run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", str(path)], 60)
    if r.returncode < 0 or r.returncode >= 126:           # the tool died; that says nothing about the video
        raise RuntimeError(f"ffprobe stopped with code {r.returncode}")
    info = json.loads(r.stdout or "{}")
    kinds = {s.get("codec_type") for s in info.get("streams", [])}
    seconds = float(info.get("format", {}).get("duration") or 0)
    out = {"seconds": seconds, "video": "video" in kinds, "audio": "audio" in kinds, "black": [], "frozen": [], "silence": [],
           "lufs": None, "peak": None, "decoded": 0.0, "unplayable": False}
    if not kinds or not seconds:
        return out
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-skip_loop_filter", "all", "-i", str(path)]     # skipping: faster, and fine for this
    if out["video"] and picture:
        cmd += ["-map", "0:v:0", "-vf", "fps=5,scale=180:-2,blackdetect=d=0.4:pix_th=0.06,freezedetect=n=-50dB:d=2,showinfo"]
    if out["audio"]:
        cmd += ["-map", "0:a:0", "-af", "silencedetect=n=-45dB:d=1,ebur128=peak=true"]
    r = _run(cmd + ["-f", "null", "-"], 1200)
    log = r.stderr
    # 69 is ffmpeg's own code for "most of this cannot be decoded". A healthy file gives no decoding errors at all.
    out["unplayable"] = r.returncode == 69 or log.count("Error submitting packet to decoder") > MAX_DECODE_ERRORS
    if r.returncode and not out["unplayable"]:
        raise RuntimeError(f"ffmpeg stopped with code {r.returncode}: {log.strip()[-160:]}")
    out["black"] = [float(x) for x in re.findall(r"black_duration:([\d.]+)", log)]
    for key, word in (("frozen", "freeze"), ("silence", "silence")):
        out[key] = [float(x) for x in re.findall(word + r"_duration: ([\d.]+)", log)]
        starts, ends = re.findall(word + r"_start: (-?[\d.]+)", log), re.findall(word + r"_end: ([\d.]+)", log)
        if len(starts) > len(ends):                       # still going when the file ends
            out[key].append(round(seconds - float(starts[-1]), 2))
    times = re.findall(r"pts_time:([\d.]+)", log)
    out["decoded"] = float(times[-1]) if times else 0.0 if picture else seconds
    tail = log[log.rfind("Summary:"):] if "Summary:" in log else ""
    for key, pat in (("lufs", r"I:\s+(-?[\d.]+|-inf) LUFS"), ("peak", r"Peak:\s+(-?[\d.]+|-inf) dBFS")):
        m = re.search(pat, tail)
        out[key] = float(m.group(1)) if m else None
    return out


def problems(i: dict) -> list[str]:
    """Reasons not to post it. Empty when it is fine."""
    if not i["video"]:
        return ["it has no picture"]
    if not i["audio"]:
        return ["it has no sound"]
    if i["unplayable"]:
        return ["most of the file is damaged"]
    bad = []
    if i["seconds"] < MIN_SECONDS:
        bad.append(f"it is only {i['seconds']:.1f} seconds long")
    if i["decoded"] < i["seconds"] - 3:
        bad.append(f"the picture stops at {i['decoded']:.0f} of {i['seconds']:.0f} seconds")
    if max(i["black"], default=0) > MAX_BLACK or sum(i["black"]) > MAX_BLACK_SHARE * i["seconds"]:
        bad.append(f"the screen is black for {sum(i['black']):.0f} seconds")
    if max(i["frozen"], default=0) > MAX_FROZEN:
        bad.append(f"the picture is stuck for {max(i['frozen']):.0f} seconds")
    if i["lufs"] is None or i["lufs"] < TOO_QUIET:
        bad.append("there is no sound you could hear")
    elif max(i["silence"], default=0) > MAX_SILENCE:
        bad.append(f"it goes silent for {max(i['silence']):.0f} seconds")
    return bad


def level_filter(gain: float) -> str:
    """ffmpeg audio filter: this much louder, with the peaks held under PEAK_DB."""
    return (f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** (PEAK_DB / 20):.4f}:level=false:attack=3:release=60,"
            "aresample=48000")


def gain_for(path) -> float:
    """How many dB this file is from TARGET_LUFS; 0 if that cannot be told or it is close enough."""
    try:
        lufs = inspect(path, picture=False)["lufs"]
    except Exception:
        return 0.0
    if lufs is None or lufs < TOO_QUIET or abs(TARGET_LUFS - lufs) <= TOLERANCE:
        return 0.0
    return TARGET_LUFS - lufs


def fix_volume(path, info: dict) -> float | None:
    """Bring the file to TARGET_LUFS in place, leaving the picture untouched. Returns the new level, or None if unchanged."""
    gain = TARGET_LUFS - info["lufs"]
    if abs(gain) <= TOLERANCE:
        return None
    path, best = Path(path), None
    tmp = path.with_name(f".{path.stem}.volume{path.suffix}")
    try:
        for _ in range(2):            # the limiter takes a little off loud voices, so one correction may follow
            r = _run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
                      "-af", level_filter(gain), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)], 1200)
            if r.returncode:
                raise RuntimeError(f"ffmpeg could not set the volume: {r.stderr.strip()[-200:]}")
            new = inspect(tmp, picture=False)          # the picture was copied, not touched
            if problems(new) or abs(new["seconds"] - info["seconds"]) > 0.3:
                raise RuntimeError("the louder copy did not come out right")
            best = new["lufs"]
            if abs(TARGET_LUFS - best) <= 0.7:
                break
            gain += TARGET_LUFS - best
        os.replace(tmp, path)
        return best
    finally:
        tmp.unlink(missing_ok=True)


_passed: dict = {}            # path -> (size, time) when it passed, so the same file is not read again for each platform


def _stamp(path):
    s = Path(path).stat()
    return s.st_size, s.st_mtime_ns


def prepare(path, log=print) -> None:
    """Check a video and set its volume. Raises BrokenVideo when it must not be posted."""
    name, key = Path(path).name, str(Path(path).resolve())
    if not Path(path).exists():
        raise BrokenVideo(f"{name}: the file is missing")
    if _passed.get(key) == _stamp(path):
        return
    try:
        info = inspect(path)
    except Exception as e:
        return log(f"Video check could not run on {name}, posting it unchecked: {e}")
    bad = problems(info)
    if bad:
        raise BrokenVideo(f"{name}: " + ", and ".join(bad))
    try:
        new = fix_volume(path, info)
        print(f"Video check ok: {name}" + (f", volume {info['lufs']:.1f} -> {new:.1f} LUFS" if new is not None else ""))
    except Exception as e:
        log(f"Volume could not be set on {name}, posting it as it is: {e}")
    _passed[key] = _stamp(path)


# ---------------------------------------------------------------- do not render all day into a fault
def _blocks(out_dir) -> list[float]:
    try:
        return [t for t in json.loads((Path(out_dir) / "blocked_videos.json").read_text(encoding="utf-8")) if time.time() - t < 86400]
    except (OSError, ValueError):
        return []


def note_block(out_dir) -> None:
    path = Path(out_dir) / "blocked_videos.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_blocks(out_dir) + [time.time()]), encoding="utf-8")


def on_hold(out_dir) -> bool:
    return len(_blocks(out_dir)) >= MAX_BLOCKS_A_DAY


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = time.time(); i = inspect(f); bad = problems(i)
        print(f"{'BROKEN' if bad else 'ok':6} {i['seconds']:6.1f}s  {i['lufs']} LUFS peak {i['peak']}  black {max(i['black'], default=0):.1f} frozen {max(i['frozen'], default=0):.1f} "
              f"silent {max(i['silence'], default=0):.1f}  ({time.time()-t:.0f}s) {Path(f).name[:44]}  {'; '.join(bad)}")
