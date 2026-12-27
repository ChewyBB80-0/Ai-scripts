"""Turn an episode JSON into an "In This Town" reel.  No Blender, no 3D rendering, never posts.

    pip install -r town/requirements.txt
    python town/make.py town/episodes/french_fry.json [-o out.mp4]

Episode format: see town/README.md.
"""
import argparse, json, re, subprocess, sys, tempfile, urllib.request
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

TOWN = Path(__file__).resolve().parent
ROOT = TOWN.parent
FONT = str(ROOT / "fonts" / "Rubik-Black.ttf")
MODELS = TOWN / "models"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FPS, W, H = 30, 1080, 1920
PITCH, PACE = 1.45, 1.22                       # the approved voice ("C")
VOICE_MIX = {"am_fenrir": 0.5, "af_heart": 0.5}
COLORS = {"red": (255, 75, 66), "green": (62, 245, 122), "gold": (250, 204, 21), "white": (255, 255, 255)}

# shot -> (tag count, has mouth poses, camera start, camera end); camera = (centre x, centre y, zoom)
SHOTS = {
    "wide":   (3, True,  (.5, .48, 1.0),  (.5, .45, 1.04)),
    "shock":  (1, True,  (.5, .45, 1.02), (.53, .40, 1.18)),
    "fry":    (1, True,  (.5, .5, 1.0),   (.55, .47, 1.09)),
    "calm":   (1, True,  (.5, .45, 1.05), (.5, .43, 1.12)),
    "win":    (1, True,  (.5, .45, 1.05), (.5, .43, 1.12)),
    "rivals": (1, False, (.5, .52, 1.05), (.5, .48, 1.22)),
}


def check(ep):
    """Raise ValueError with a readable message if the episode can't be rendered."""
    if not isinstance(ep, dict) or not str(ep.get("title", "")).strip():
        raise ValueError("episode needs a 'title'")
    beats = ep.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("episode needs a list of 'beats'")
    for n, b in enumerate(beats, 1):
        if not str(b.get("say", "")).strip():
            raise ValueError(f"beat {n}: 'say' is empty")
        if b.get("shot") not in SHOTS:
            raise ValueError(f"beat {n}: 'shot' must be one of {', '.join(SHOTS)}")
        tags = b.get("tags", [])
        if len(tags) != SHOTS[b["shot"]][0]:
            raise ValueError(f"beat {n}: shot '{b['shot']}' needs {SHOTS[b['shot']][0]} tag(s)")
        for t in tags + ([b["flip"]] if b.get("flip") else []):
            if not 0 < len(str(t.get("text", ""))) <= 14 or t.get("color") not in COLORS:
                raise ValueError(f"beat {n}: each tag needs 'text' (1-14 characters) and 'color' ({', '.join(COLORS)})")


def load_voice():
    from kokoro_onnx import Kokoro
    MODELS.mkdir(exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (MODELS / name).exists():
            print(f"Downloading {name} (first run only)...")
            urllib.request.urlretrieve(MODEL_URL + name, MODELS / (name + ".part"))
            (MODELS / (name + ".part")).rename(MODELS / name)
    k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    mix = sum(k.get_voice_style(v) * w for v, w in VOICE_MIX.items())
    return k, mix


def say(k, mix, text, tmp):
    a, sr = k.create(text, voice=mix, speed=PACE / PITCH, lang="en-us")
    sf.write(tmp / "s.wav", a, sr)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "s.wav"), "-af",
                    f"asetrate={int(sr*PITCH)},aresample={sr}", str(tmp / "f.wav")], check=True)
    f, sr = sf.read(tmp / "f.wav", dtype="float32")
    loud = np.flatnonzero(np.abs(f) > 0.012)
    return f[max(0, loud[0] - 400):loud[-1] + 1200], sr


def chunks_of(beat):
    if beat.get("caption"):
        return [c.upper().split() for c in beat["caption"].split("|") if c.strip()]
    words = beat["say"].upper().split()
    return [words[i:i + 3] for i in range(0, len(words), 3)]


@lru_cache(maxsize=None)
def still(name):
    im = cv2.imread(str(TOWN / "shots" / f"{name}.jpg"))
    if im is None:
        raise FileNotFoundError(f"missing shot image {name}.jpg (run town/render_shots.py)")
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


@lru_cache(maxsize=None)
def tagged(name, tags):
    """The still with its signs filled in. tags = ((text, color), ...)."""
    rects = json.loads((TOWN / "shots" / "shots.json").read_text())[name]
    im = Image.fromarray(still(name))
    for (x0, y0, x1, y1), (text, color) in zip(rects, tags):
        w, h, s = x1 - x0, y1 - y0, 3           # drawn at 3x, then shrunk, for clean edges
        pad = round(h * 0.04)
        W_, H_ = (w + 2*pad) * s, (h + 2*pad) * s
        sign = Image.new("RGBA", (W_, H_))
        d = ImageDraw.Draw(sign)
        rgb = COLORS[color]
        d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=H_ * 0.13, fill=rgb)
        edge = H_ * 0.085
        d.rounded_rectangle((edge, edge, W_ - edge, H_ - edge), radius=H_ * 0.07, fill=(29, 30, 36))
        size = int(H_ * 0.62)
        while size > 8 and ImageFont.truetype(FONT, size).getlength(text) > W_ * 0.82:
            size -= 2
        font = ImageFont.truetype(FONT, size)
        d.text((W_/2, H_/2 + size*0.045), text, font=font, anchor="mm", fill=(8, 8, 10))   # drop shadow
        d.text((W_/2, H_/2), text, font=font, anchor="mm", fill=rgb)
        sign = sign.resize((w + 2*pad, h + 2*pad), Image.LANCZOS)
        im.paste(sign, (x0 - pad, y0 - pad), sign)
    return np.array(im), rects


@lru_cache(maxsize=None)
def caption(chunk, active):
    size = 104
    while ImageFont.truetype(FONT, size).getlength(" ".join(chunk)) > W * .88:
        size -= 2
    font = ImageFont.truetype(FONT, size)
    im = Image.new("RGBA", (W, 220))
    d = ImageDraw.Draw(im)
    px = (W - font.getlength(" ".join(chunk))) / 2
    for j, word in enumerate(chunk):
        d.text((px, 110), word, font=font, anchor="lm", fill="#FACC15" if j == active else "white",
               stroke_width=11, stroke_fill="black")
        px += font.getlength(word + " ")
    a = np.array(im)
    return a[..., :3].astype(np.uint16), a[..., 3:].astype(np.uint16)


def build(ep, out, tmp):
    check(ep)
    beats = ep["beats"]
    k, mix = load_voice()
    audio, times, words, flips, t = [], [], [], {}, 0.0
    for i, b in enumerate(beats):
        a, sr = say(k, mix, b["say"], tmp)
        tail = 0.9 if i == len(beats) - 1 else 0.07
        a = np.concatenate([a, np.zeros(int(sr*tail), "float32")])
        spoken = len(a)/sr - tail - 0.05
        times.append((t, t + len(a)/sr))
        # caption timing is estimated from word length
        chunks = chunks_of(b)
        total, at, mine = sum(len(w) + 1 for c in chunks for w in c), t, []
        for c in chunks:
            for j, w in enumerate(c):
                d = spoken * (len(w) + 1) / total
                mine.append((at, at + d, tuple(c), j))
                at += d
        words += mine
        if b.get("flip"):
            at_word = re.sub(r"\W", "", str(b["flip"].get("at", ""))).upper()
            flips[i] = next((w[0] for w in mine if re.sub(r"\W", "", w[2][w[3]]) == at_word), mine[-1][0])
        t += len(a)/sr
        audio.append(a)
    voice = np.concatenate(audio)
    x = np.arange(int(sr*0.5)) / sr
    ding = ((np.sin(2*np.pi*1319*x) + np.sin(2*np.pi*1976*x)) * np.exp(-x*9) * 0.16).astype("float32")
    for at in flips.values():
        i0 = int(at*sr)
        voice[i0:i0 + len(ding)] += ding[:len(voice) - i0]
    sf.write(tmp / "voice.wav", voice, sr)

    hop = sr // FPS
    level = np.array([np.sqrt(np.mean(voice[n*hop:(n+1)*hop]**2) + 1e-12) for n in range(int(t*FPS))])
    talk = level > np.percentile(level, 90) * 0.28

    out.parent.mkdir(parents=True, exist_ok=True)
    partial = out.with_suffix(".part.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", str(tmp / "voice.wav"), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(partial)], stdin=subprocess.PIPE)
    for n in range(len(level)):
        now = n / FPS
        i = next((i for i, (a, b_) in enumerate(times) if a <= now < b_), len(beats) - 1)
        b, (start, end) = beats[i], times[i]
        shot = b["shot"]
        _, has_mouth, c0, c1 = SHOTS[shot]
        flipped = i in flips and now >= flips[i]
        tags = [(str(tg["text"]), tg["color"]) for tg in b["tags"]]
        if flipped:
            tags[0] = (str(b["flip"]["text"]), b["flip"]["color"])
        if shot == "rivals":
            name = "rivals_a" if int((now - start) / 0.28) % 2 == 0 else "rivals_b"
        else:
            mouth = "open" if has_mouth and talk[n] and (n // 3) % 2 == 0 else "closed"
            # before a flip into the "win" pose, hold the calm pose
            base = "calm" if shot == "win" and i in flips and not flipped else shot
            name = f"{base}_{mouth}"
        frame, rects = tagged(name, tuple(tags))
        u = min(1, (now - start) / (end - start))
        u = u*u*(3 - 2*u)
        cx, cy, z = (a + (c - a)*u for a, c in zip(c0, c1))
        if b.get("zoom") == "tag":              # tight on the first sign
            x0_, y0_, x1_, y1_ = rects[0]
            cx, cy, z = (x0_ + x1_)/2/W, (y0_ + y1_)/2/H + .06, 1.55 + .2*u
        if flipped:
            z += 0.22 * max(0, 1 - (now - flips[i]) / 0.25)
        x0 = min(max(cx*W - W/z/2, 0), W - W/z)
        y0 = min(max(cy*H - H/z/2, 0), H - H/z)
        img = cv2.warpAffine(frame, np.float32([[z, 0, -x0*z], [0, z, -y0*z]]), (W, H),
                             flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if flipped and now - flips[i] < 0.1:
            img = cv2.addWeighted(img, 0.6, np.full_like(img, 255), 0.4, 0)
        word = next((w for w in reversed(words) if w[0] <= now), None)
        if word and now < word[1] + 0.35:
            rgb, al = caption(word[2], word[3])
            band = img[1420:1640]
            band[:] = ((rgb*al + band*(255 - al)) // 255).astype(np.uint8)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    partial.replace(out)
    return t


def render(episode_path, out=None):
    episode_path = Path(episode_path)
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    out = Path(out) if out else ROOT / "output" / "pending_review" / f"town_{episode_path.stem}.mp4"
    with tempfile.TemporaryDirectory() as d:
        seconds = build(ep, out, Path(d))
    print(f"Rendered {out} ({seconds:.1f}s). Nothing was posted.")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("episode")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    try:
        render(a.episode, a.out)
    except (ValueError, FileNotFoundError) as e:
        sys.exit(f"Error: {e}")
