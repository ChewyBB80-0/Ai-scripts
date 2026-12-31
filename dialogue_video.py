"""
dialogue_video.py
Two-character dialogue videos, one renderer shared by every dialogue channel.

Format (the Brian/Peter structure, with original characters): a grizzled
veteran explains something while a rookie asks the questions a real person
would actually ask. Every question is a micro-hook, and the series is
numbered so following it is how you get the next one. Started as a
carveteran-only prototype; the cast, voices, face art and prompt framing now
come from the account's own `dialogue_cast` (see accounts.py), so a second
dialogue channel gets its own characters instead of rendering as Rusty and
Sparky talking about someone else's topic. An account with no `dialogue_cast`
still renders through carveteran's original hardcoded one -- see _CARVETERAN_CAST.

Why this is a separate module: the main pipeline (bot.py) narrates one story
with one voice. This needs a per-line voice, merged word timings across many
audio clips, and a speaker-aware caption style -- different enough that bolting
it onto bot.run_once would tangle both.

    python dialogue_video.py                          # carveteran, one episode
    python dialogue_video.py --account duke_biscuit --footage footage/duke_biscuit
    python dialogue_video.py --topic "..."             # force the subject
    python dialogue_video.py --episode 3               # set the episode number
"""

import argparse
import asyncio
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import config
from captions import build_caption_file
from ffmpeg_setup import ensure_ffmpeg

ROOT = Path(__file__).parent
# The car channel's own out_dir, matching accounts.json. It used to be
# output/car_channel/, which the bot never wrote to -- _run_dialogue passes the
# account's out_dir -- so hand-run renders landed somewhere the pipeline could
# not see. The topic dedup reads the account's directory, so six earlier
# episodes were invisible to it and their subjects could be chosen again.
def _default_account():
    """The first DIALOGUE account, or None. Fallback only -- bot passes the
    account's own out_dir, handle and logo. Resolving it rather than hardcoding
    the car channel means a third two-voice channel calling render() bare does
    not quietly write into, and brand itself as, channel 2."""
    try:
        from accounts import all_accounts
        for a in all_accounts():
            if getattr(a, "content_type", "") == "dialogue":
                return a
    except Exception:
        pass
    return None


_DEF = _default_account()
OUT = (ROOT / _DEF.out_dir) if _DEF else (ROOT / "output" / "carveteran")

# --- the cast ---------------------------------------------------------------
# Original characters, deliberately archetypes rather than identifiable models:
# "beat-up 70s muscle" and "shiny modern compact". A recognisable real car given
# a face is two protected things at once -- vehicle trade dress, which makers do
# enforce, plus the anthropomorphised-car look that reads as a certain film. The
# joke is the MISMATCH, not the badge. Faces put the eyes in the HEADLIGHTS,
# which is the older convention and visually distinct from windscreen-eyes.
#
# VOICES: the first pass used two US male neural voices and pitch-shifted them
# +/-25Hz. They still blurred together -- a shared timbre survives pitch
# shifting. Changing the ACCENT is the lever that actually works: you can tell
# them apart inside one word.
# Rusty's rate has come up twice, -8% then -3% and now positive: the slower the
# delivery, the longer every comma and full stop is held, and his lines carry the
# most punctuation of the two. The accent split and the -18Hz do the "older,
# heavier" work on their own, so the rate does not have to.
#
# carveteran's accounts.json entry has never carried a dialogue_cast field, so
# this dict is what it still renders from -- cast_for() falls back to it for any
# account whose JSON entry has none. A second dialogue channel gets its own
# cast entirely in its own accounts.json entry (see Duke & Biscuit) rather
# than editing this one, which is why nothing here has become a parameter.
_CARVETERAN_CAST = {
    "vet": {
        "name": "Rusty", "voice": "en-US-ChristopherNeural",
        "rate": "+5%", "pitch": "-18Hz",
        "faces": ["deadpan", "smug", "eyeroll", "explaining"],
        "default_face": "deadpan",
        "bio": ("an old, worn-out muscle car. Decades on the road, seen "
                "every scam, dry and blunt but never mean. He is the one "
                "who KNOWS things."),
        "face_hints": {
            "deadpan": "flat, unimpressed -- his default",
            "smug": "he is about to reveal the catch",
            "eyeroll": "the industry has done something stupid again",
            "explaining": "delivering the actual information",
        },
    },
    "rookie": {
        "name": "Sparky", "voice": "en-GB-RyanNeural",
        "rate": "+12%", "pitch": "+30Hz",
        "faces": ["happy", "question", "shocked", "delighted"],
        "default_face": "happy",
        "bio": ("a brand-new compact car, eager and a bit naive. He asks "
                "the questions a real person would actually ask -- "
                "including the dumb ones."),
        "face_hints": {
            "happy": "his default",
            "question": "he is ASKING -- use this for any line ending in a question mark",
            "shocked": "he just heard a number he did not like",
            "delighted": "he just learned something great",
        },
    },
    "about": "cars. The channel teaches everyday drivers things that save them money.",
    "default_topic_hint": "pick one specific way drivers waste money or damage their car",
    "safety_rail": (
        "SAFETY RAIL, and this one outranks the format. This channel's premise is "
        "\"don't let the shop overcharge you\", which pulls every script toward "
        "telling the viewer NOT to get something looked at. Sometimes paying is "
        "the correct answer, and on a safety system being wrong hurts someone.\n"
        "  * If a symptom has BOTH a harmless and a dangerous cause, you must give "
        "the test that tells them apart. Never present the harmless cause as what "
        "it \"usually\" is and stop there.\n"
        "  * Never tell the viewer to ignore, wait out, or skip inspection of "
        "brakes, steering, tyres, airbags, or anything else that stops or steers "
        "the car. Saving money is the topic; the viewer's safety is the constraint.\n"
        "  * Real failure this rule exists for: an episode said a brake squeal is "
        "\"usually just surface rust\", said to drive it off and not call the "
        "shop, and never mentioned that pads have a metal wear indicator designed "
        "to squeal exactly like that when they are nearly gone. A working "
        "mechanic publicly replied that it was bad advice and would let someone "
        "cut into their rotors. He was right."
    ),
    "end_cta_line": "Want to learn more? Hit that subscribe button.",
    "stem_prefix": "car_",
    # bot.py's Instagram caption writer (_dialogue_caption) reads this --
    # one line naming the cast and what the channel does, used as the
    # follow-ask under the episode's payoff line.
    "follow_line": ("Rusty and Sparky break down one dealership upsell at a "
                    "time, so you stop paying for work you can do yourself. "
                    "Follow for the next one."),
}


def cast_for(acc) -> dict:
    """acc's own dialogue_cast, or carveteran's original hardcoded one when it
    has none. Keeps every pre-existing dialogue account rendering exactly as
    it always did -- only an account that opts in with its own dialogue_cast
    gets different characters, voices, prompt framing or face art."""
    c = getattr(acc, "dialogue_cast", None) if acc else None
    return c or _CARVETERAN_CAST


def _speakers(cast: dict) -> dict:
    """VET/ROOKIE speaker dicts for one cast, with their fixed screen side
    attached. Side is not part of the JSON schema -- VET stays left and
    ROOKIE stays right for every channel, so it is not a thing a new
    channel's config can get wrong or leave out."""
    v = dict(cast["vet"]); v["side"] = "left"
    r = dict(cast["rookie"]); r["side"] = "right"
    return {"VET": v, "ROOKIE": r}


def _face_dir(acc) -> Path:
    """branding/<account id>/faces -- same convention accounts.footage_root()
    uses for footage/<id>/. carveteran's id IS "carveteran", so this
    reproduces its existing path with no special-casing."""
    aid = acc.id if acc else "carveteran"
    return ROOT / "branding" / aid / "faces"


# Module-level fallbacks for the bare CLI (`python dialogue_video.py` with no
# --account) and any caller that still invokes build_audio/overlay_faces
# without a resolved cast. Computed from _DEF exactly once, same as OUT above
# -- when _DEF is carveteran (the only dialogue account until a second one
# exists), these reproduce the original hardcoded VET/ROOKIE/FACE_DIR values
# byte for byte.
SPEAKERS = _speakers(cast_for(_DEF))
FACE_DIR = _face_dir(_DEF)

# Fraction of frame width the character occupies. 0.42 read as small and
# pasted-on at phone size; 0.60 makes them feel like they are in the scene.
# Captions moved to the vertical middle to make room.
FACE_SCALE = 0.60
SLIDE_S = 0.22        # how long a character takes to slide in when their turn starts
MARGIN = 30           # gap from the frame edge
BOTTOM_PAD = 160      # gap from the bottom; captions now sit centred, above this

# Beat between lines. Was 180ms; a big part of "it sounds slow" was not the
# voices at all but the dead air between turns, and tightening this speeds the
# whole thing up without pushing either voice into sounding rushed.
GAP_MS = 120

# How long one background clip is held. assemble_video_dynamic defaults to
# 3.5-5.5s, which is almost exactly the length of one spoken line, so the
# background appeared to cut every time the speaker changed and the two edits
# fought each other. Holding a clip across two or three turns decouples them, so
# the character swap is the thing that reads as the change.
CUT_MIN, CUT_MAX = 8.0, 13.0

# Whether to append a closing subscribe ask, spoken by VET after the last
# line. An explainer channel earns subscribers differently from a story
# channel: a story is finished when it ends, but a tip implies there are more
# tips -- so the ask (each cast's own end_cta_line) names the ongoing value
# ("learn more") rather than just asking for the click. This toggle is shared
# by every channel; the line itself is per-cast.
END_CTA = True


@dataclass
class Line:
    speaker: str
    text: str
    emotion: str = ""       # which face to show; falls back to the default


def write_episode(topic: str = "", episode: int = 1, api_key: str | None = None,
                  avoid: list[str] | None = None, acc=None, rest=()) -> dict:
    """Ask Claude for a dialogue script. Returns {title, topic, lines[]}.

    avoid: subjects already covered. Without this an unattended run picks its own
    topic with no memory and re-covers the oil-change markup every few days,
    which reads as a channel that has run out of things to say.

    rest: subjects that flopped or took over lately (flops.py).

    acc: which dialogue channel this is for -- resolves its cast, voices and
    prompt framing via cast_for(). None (the bare-CLI default) falls back to
    carveteran's.
    """
    import anthropic

    cast = cast_for(acc or _DEF)
    vet, rookie = cast["vet"], cast["rookie"]

    client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
    subject = topic or cast["default_topic_hint"]
    if avoid:
        # NO slice below. A second [-40:] cap sat here on top of the one in
        # _used_topics(), so raising that limit changed nothing: a 45-entry list
        # still arrived, was trimmed to the newest 40, and silently dropped the
        # 5 OLDEST -- one being "automatic car wash damage", which the model then
        # re-picked on 2026-08-30. Bound the list in ONE place, upstream.
        subject += ("\n\nALREADY COVERED -- pick something genuinely different, "
                    "not a rewording of these:\n- " + "\n- ".join(avoid))
    if rest:
        subject += ("\n\nTAKE A BREAK FROM THESE -- the latest videos about them did badly, or there were too many. "
                    "Nothing about: " + ", ".join(rest) + ". Pick a clearly different part of the subject.")

    def _face_line(spk):
        hints = spk.get("face_hints", {})
        return ", ".join(f"{f} ({hints[f]})" if hints.get(f) else f for f in spk["faces"])

    prompt = f"""Write a short two-character dialogue for a vertical short-form video
about {cast['about']}

CHARACTERS (use these exact speaker tags):
- VET, called {vet['name']}: {vet['bio']}
- ROOKIE, called {rookie['name']}: {rookie['bio']}

TOPIC: {subject}

RULES:
- 8 to 12 lines total, alternating, starting with ROOKIE or VET.
- Each line is ONE or TWO short sentences. This is spoken aloud -- keep it tight.
- Line 1 must be a HOOK: open a loop or state something surprising and specific
  in the first sentence. No throat-clearing, no greetings, no "hey guys".
- Include at least one CONCRETE number (a real dollar amount, interval, or
  percentage). Specificity is what makes it feel true.
- The information must be genuinely accurate and useful -- real, checkable
  advice. Never invent a fake statistic.
- {cast['safety_rail']}
- VET gets the payoff line. End on ONE short line that either lands the value
  or baits a comment (e.g. "How many of you are guilty of this?").
- Keep it PG. Dry humour, not insults.
- Correct grammar and punctuation -- this is displayed on screen as captions.
- Write for the ear. Every full stop and comma becomes a real pause when this is
  spoken, so a line stacked out of short clipped fragments ("Normal for them. A
  quick shop does it. For forty.") comes out choppy. Prefer one sentence that
  runs, and when a line needs two, make the FIRST one the short one so the line
  opens and then flows instead of stopping halfway. This matters most for VET,
  who speaks more slowly.

EXPRESSIONS -- every line also carries the face that character pulls while
saying it. This is what makes the characters feel alive, so pick the one that
actually fits the line rather than defaulting.
- VET ({vet['name']}) may use: {_face_line(vet)}.
- ROOKIE ({rookie['name']}) may use: {_face_line(rookie)}.

Return ONLY JSON, no other text:
{{"title": "<scroll-stopping title, under 80 chars, curiosity-driven>",
  "topic": "<3-5 word subject label>",
  "lines": [{{"speaker": "ROOKIE", "text": "...", "emotion": "question"}},
            {{"speaker": "VET", "text": "...", "emotion": "smug"}}]}}"""

    r = client.messages.create(model="claude-sonnet-5", max_tokens=1200,
                               thinking={"type": "disabled"},
                               messages=[{"role": "user", "content": prompt}])
    raw = next(b.text for b in r.content if b.type == "text").strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    data = json.loads(raw)
    data["episode"] = episode
    return data


# Edge TTS is a free shared endpoint and throttles with a 429 at the websocket
# handshake. Measured 2026-10-20: even a SINGLE isolated call gets 429 roughly
# two times in three, so this is not a burst problem that pacing alone fixes --
# every call needs to be retried. tts.py has had this backoff for a while, but
# dialogue_video calls edge_tts.Communicate directly and so never used it, which
# is why both channels still died on the first throttled line.
#
# Do not match on the exception text: aiohttp raises WSServerHandshakeError
# whose message is always "Invalid response status" and never contains "429".
# The code is only on the .status attribute.
TTS_MAX_RETRIES = 8
TTS_INITIAL_DELAY = 4.0
TTS_MAX_DELAY = 60.0


async def _speak_once(text: str, spk: dict, out_path: Path):
    """A single synthesis attempt. Truncates out_path, so a failed attempt
    leaves no partial audio behind for the next one."""
    import edge_tts

    c = edge_tts.Communicate(text, spk["voice"], rate=spk["rate"],
                             pitch=spk["pitch"], boundary="WordBoundary")
    words = []
    got_audio = False
    with open(out_path, "wb") as f:
        async for chunk in c.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
                got_audio = True
            elif chunk["type"] == "WordBoundary":
                words.append({"word": chunk["text"],
                              "start_ms": int(chunk["offset"] / 10_000),
                              "end_ms": int((chunk["offset"] + chunk["duration"]) / 10_000)})
    # A handshake can succeed and still stream nothing; that silent mp3 would
    # otherwise become a silent stretch of finished video.
    if not got_audio:
        raise RuntimeError("Edge TTS returned no audio for this line")
    return words


async def _speak(text: str, spk: dict, out_path: Path):
    """One line -> mp3 + word timings (relative to that line), retrying through
    Edge TTS rate limits with exponential backoff and jitter."""
    import asyncio as _asyncio
    import random
    import sys

    delay = TTS_INITIAL_DELAY
    last = None
    for attempt in range(TTS_MAX_RETRIES + 1):
        try:
            return await _speak_once(text, spk, out_path)
        except Exception as e:
            last = e
            status = getattr(e, "status", None)
            retryable = status in (429, 503) or isinstance(e, RuntimeError)
            if not retryable or attempt >= TTS_MAX_RETRIES:
                break
            # Jitter: every line of an episode retries on the same schedule
            # otherwise, so they all come back and collide again.
            wait = delay + random.uniform(0, 0.4 * delay)
            print(f"edge-tts throttled (status={status}), retry "
                  f"{attempt + 1}/{TTS_MAX_RETRIES} in {wait:.1f}s",
                  file=sys.stderr, flush=True)
            await _asyncio.sleep(wait)
            delay = min(delay * 2, TTS_MAX_DELAY)
    out_path.unlink(missing_ok=True)
    raise last


def _duration_ms(path: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return int(float(r.stdout.strip()) * 1000)
    except ValueError:
        return 0


def build_audio(lines: list[Line], stem: str, out: Path | None = None,
                speakers: dict | None = None) -> tuple[Path, list[dict]]:
    """Render every line in its speaker's voice, concatenate with a beat
    between them, and shift each line's word timings by where it actually
    starts -- otherwise captions would restart at zero on every line.

    speakers: this channel's resolved VET/ROOKIE dicts (see _speakers()).
    Defaults to the module-level fallback for a caller that has not resolved
    an account's cast itself."""
    speakers = speakers or SPEAKERS
    # resolve(): the concat demuxer resolves the paths INSIDE its list file
    # relative to that file's own directory, not the process CWD. A relative
    # out dir therefore produced output/<acc>/output/<acc>/... , the concat
    # failed, and because that call does not check its exit code the only
    # symptom was a missing voice track much later.
    OUT_ = Path(out).resolve() if out else OUT.resolve()
    OUT_.mkdir(parents=True, exist_ok=True)
    parts, all_words, offset = [], [], 0

    # Everything is joined as WAV, not MP3. Concatenating MP3s with -c copy
    # carries each file's encoder delay and padding into the join: with a line
    # and a gap per turn that is ~20 seams, each adding a few tens of ms of dead
    # air the decoder was supposed to trim. It reads as a stutter between words,
    # and it also drifts the real timeline away from the per-file durations that
    # the captions and the faces are positioned from, so the further into an
    # episode you get the further the mouth is from the words.
    #
    # WAV has no such framing, so the concat is sample-exact and _duration_ms is
    # the truth. One encode at the very end is then the only lossy step.
    silence = OUT_ / "_gap.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=24000:cl=mono", "-t", f"{GAP_MS/1000}",
                    "-c:a", "pcm_s16le", str(silence)], capture_output=True)

    spans = []          # (speaker, emotion, start_ms, end_ms) -- drives the faces
    for i, ln in enumerate(lines):
        mp3 = OUT_ / f"_{stem}_{i:02d}.mp3"
        words = asyncio.run(_speak(ln.text, speakers[ln.speaker], mp3))
        p = OUT_ / f"_{stem}_{i:02d}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3),
                        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le",
                        str(p)], capture_output=True)
        mp3.unlink(missing_ok=True)
        for w in words:
            all_words.append({"word": w["word"],
                              "start_ms": w["start_ms"] + offset,
                              "end_ms": w["end_ms"] + offset})
        dur = _duration_ms(p)
        spk = speakers[ln.speaker]
        face = ln.emotion if ln.emotion in spk["faces"] else spk["default_face"]
        # Hold the face through the trailing gap so the character does not blink
        # out between lines -- it should feel like they are waiting their turn.
        spans.append((ln.speaker, face, offset, offset + dur + GAP_MS))
        offset += dur + GAP_MS
        parts += [p, silence]

    listf = OUT_ / f"_{stem}_concat.txt"
    listf.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    voice = OUT_ / f"{stem}.mp3"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", str(listf), "-c:a", "libmp3lame", "-q:a", "2",
                        str(voice)], capture_output=True, text=True)
    if r.returncode != 0 or not voice.exists():
        raise RuntimeError(f"voice concat failed: {r.stderr.strip()[-300:]}")

    for p in set(parts):
        p.unlink(missing_ok=True)
    listf.unlink(missing_ok=True)
    return voice, all_words, spans


def overlay_faces(video: Path, spans: list, out: Path,
                  speakers: dict | None = None, face_dir: Path | None = None) -> Path:
    """Composite the speaking character onto the finished video.

    A second ffmpeg pass rather than a change to assemble_video_dynamic: that
    function is shared with the story pipeline, and timed per-line overlays are
    specific to dialogue. Keeping it here means the main channel cannot break
    because of this.

    Each speaker keeps a FIXED side (VET left, ROOKIE right, set in
    _speakers()) so position becomes a second cue for who is talking, on top
    of the voice and the face. Returns the original video untouched if
    anything is missing or ffmpeg fails; a missing PNG must not cost the
    whole render.

    speakers/face_dir: this channel's resolved cast and its face-art
    directory. Default to the module-level fallback for a caller that has
    not resolved an account's cast itself.
    """
    speakers = speakers or SPEAKERS
    face_dir = face_dir or FACE_DIR
    used = sorted({(sp, face) for sp, face, _, _ in spans})
    paths = {}
    for sp, face in used:
        p = face_dir / f"{speakers[sp]['name'].lower()}_{face}.png"
        if not p.exists():
            print(f"  (missing face {p.name} -- skipping the overlay pass)")
            return video
        paths[(sp, face)] = p
    if not paths:
        return video

    idx = {k: i + 1 for i, k in enumerate(paths)}      # input 0 is the video
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video)]
    for k in paths:
        cmd += ["-i", str(paths[k])]

    # Scale each face once, then split it into one copy per line that uses it --
    # an ffmpeg filter output can only be consumed once, and every line needs its
    # own overlay so it can animate independently.
    #
    # Sized off config.RENDER_WIDTH rather than main_w: scale cannot reference
    # the main input's dimensions, and this stays correct on the low-spec
    # 720-wide profile as well as 1080.
    fw = int(config.RENDER_WIDTH * FACE_SCALE)
    uses = {k: sum(1 for s, f, _, _ in spans if (s, f) == k) for k in idx}
    fc = []
    for k, i in idx.items():
        n_uses = uses[k]
        labels = "".join(f"[f{i}_{j}]" for j in range(n_uses))
        if n_uses > 1:
            fc.append(f"[{i}:v]scale={fw}:-1,split={n_uses}{labels}")
        else:
            fc.append(f"[{i}:v]scale={fw}:-1{labels}")

    # One overlay per line, each sliding in from its own side. The slide is the
    # cue that the speaker CHANGED -- without it the two characters just swap
    # instantly and the eye misses the handover.
    taken = {k: 0 for k in idx}
    last = "0:v"
    for n, (sp, face, a, b) in enumerate(spans):
        i = idx[(sp, face)]
        j = taken[(sp, face)]; taken[(sp, face)] += 1
        t0, t1 = a / 1000, b / 1000
        s = SLIDE_S
        if speakers[sp]["side"] == "left":
            x = (f"if(lt(t-{t0:.2f},{s}),-overlay_w+((t-{t0:.2f})/{s})*(overlay_w+{MARGIN}),{MARGIN})")
        else:
            x = (f"if(lt(t-{t0:.2f},{s}),main_w-((t-{t0:.2f})/{s})*(overlay_w+{MARGIN}),"
                 f"main_w-overlay_w-{MARGIN})")
        nxt = f"v{n}"
        fc.append(f"[{last}][f{i}_{j}]overlay=x='{x}':y=main_h-overlay_h-{BOTTOM_PAD}:"
                  f"enable='between(t,{t0:.2f},{t1:.2f})'[{nxt}]")
        last = nxt

    cmd += ["-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "copy", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        print(f"  (face overlay failed, keeping the plain render: "
              f"{r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '?'})")
        return video
    return out


def stem_for(script: dict, acc=None) -> str:
    """The output filename stem for an episode, derived from its TOPIC.

    Exposed so callers can know the stem BEFORE paying for a render. The topic
    alone decides it, so a re-picked topic collides even when the LLM writes a
    fresh title -- which is exactly how car_automatic_car_wash_damage was
    regenerated on 2026-08-30 under a new title, rendered for 7m41s of CPU, and
    then refused by both platforms' dedupe.

    acc: whose stem_prefix to use (each channel gets its own, e.g. "car_" vs
    "dog_", so two channels' episodes never collide on the same stem).
    """
    prefix = cast_for(acc or _DEF).get("stem_prefix", "episode_")
    s = re.sub(r"[^a-z0-9]+", "_", script["topic"].lower()).strip("_")[:40] or "episode"
    return f"{prefix}{s}"


def render(script: dict, footage: list[Path], out: Path | None = None,
           handle: str = "", avatar: str = "", acc=None) -> Path:
    from assemble import assemble_video_dynamic

    acc = acc or _DEF
    cast = cast_for(acc)
    speakers = _speakers(cast)
    face_dir = _face_dir(acc)

    lines = [Line(l["speaker"], l["text"], l.get("emotion", "")) for l in script["lines"]]
    # VET delivers the closing subscribe ask -- he's the authority voice, so it
    # lands as an offer of more knowledge rather than a plea for a click.
    if END_CTA:
        lines.append(Line("VET", cast["end_cta_line"], "smug"))
    stem = stem_for(script, acc)

    OUT_ = Path(out).resolve() if out else OUT.resolve()
    OUT_.mkdir(parents=True, exist_ok=True)
    voice, words, spans = build_audio(lines, stem, OUT_, speakers=speakers)
    ass = OUT_ / f"{stem}_captions.ass"
    build_caption_file(words, ass, centre=True)

    # Title card, same device as the story channel: it states the promise before
    # anyone has heard a word, which is what stops the scroll. Held until the
    # first line's narration ends rather than a fixed duration, so it never cuts
    # a question in half.
    card = None
    card_seconds = None
    try:
        from hook_card import build_hook_card, format_hook_for_display
        card = str(OUT_ / f"{stem}_card.png")
        build_hook_card(format_hook_for_display(script.get("title") or script["topic"]),
                        card,
                        handle=(handle or (acc.handle if acc else
                                           "@thecarveteran")),
                        # Resolved here rather than by the caller: accounts.json
                        # stores logo as a repo-relative path, and this renders
                        # from whatever CWD the scheduler happened to use.
                        avatar_path=str(ROOT / (
                            avatar or (acc.logo if acc else "")
                            or "branding/logo_carveteran.png")))
        first = next((b for _, _, a, b in spans[:1]), None)
        card_seconds = (first / 1000 + 0.4) if first else 3.5
    except Exception as e:
        print(f"  (title card skipped: {e})")
        card = None

    plain = OUT_ / f"{stem}_plain.mp4"
    assemble_video_dynamic([str(f) for f in footage], str(voice), str(ass), str(plain),
                           cut_min=CUT_MIN, cut_max=CUT_MAX,
                           hook_card_path=card, hook_card_seconds=card_seconds)

    out_path = OUT_ / f"{stem}.mp4"
    final = overlay_faces(plain, spans, out_path, speakers=speakers, face_dir=face_dir)
    if final != out_path:                  # overlay skipped -- keep one artefact
        plain.replace(out_path)
    else:
        plain.unlink(missing_ok=True)
    Path(OUT_ / f"{stem}_script.json").write_text(json.dumps(script, indent=2),
                                                  encoding="utf-8")
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="")
    ap.add_argument("--episode", type=int, default=1)
    ap.add_argument("--footage", default="footage/driving")
    # Which dialogue account to render as -- omit for carveteran (the
    # original, still the bare-CLI default via _DEF). Needed to hand-test a
    # second dialogue channel's cast/voices/prompt before wiring it into bot.py.
    ap.add_argument("--account", default="")
    args = ap.parse_args()

    ensure_ffmpeg()
    acc = None
    if args.account:
        from accounts import get_account
        acc = get_account(args.account)
    clips = sorted((ROOT / args.footage).glob("*.mp4"))
    if not clips:
        raise SystemExit(f"No footage in {args.footage}/")

    print("Writing the episode...")
    script = write_episode(args.topic, args.episode, acc=acc)
    print(f"\nTITLE: {script['title']}\n")
    for l in script["lines"]:
        print(f"  {l['speaker']:6} {l['text']}")

    print("\nRendering...")
    out = render(script, clips, acc=acc)
    print(f"\nDone -> {out}")


if __name__ == "__main__":
    main()
