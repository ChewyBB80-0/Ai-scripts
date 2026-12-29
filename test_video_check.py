"""python test_video_check.py -- makes tiny good and broken videos and checks what happens to each. Posts nothing."""
import subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock
import video_check as vc

PIC = "testsrc2=s=180x320:r=30:d={d}"
VOICE = "sine=f=300:d={d},volume='0.6*(0.6+0.4*sin(9*t))':eval=frame"

def make(path, pic=PIC, snd=VOICE, d=8, extra=()):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", pic.format(d=d)] + (["-f", "lavfi", "-i", snd.format(d=d)] if snd else [])
    subprocess.run(cmd + ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", *extra, str(path)], check=True)
    return path

BROKEN = {
    "black": (dict(pic="color=black:s=180x320:r=30:d={d}"), "black"),
    "stuck": (dict(pic="testsrc2=s=180x320:r=30:d=2,tpad=stop_mode=clone:stop_duration=16", d=18), "stuck"),
    "nosound": (dict(snd=None), "no sound"),
    "mute": (dict(snd="anullsrc=d={d}"), "no sound"),
    "gap": (dict(snd="sine=f=300:d={d},volume='if(between(t,3,11),0,0.5)':eval=frame", d=14), "silent"),
    "short": (dict(d=2), "only"),
    "cutoff": (dict(pic="testsrc2=s=180x320:r=30:d=5", d=14), "picture stops"),
}

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    jobs = {n: (t / f"{n}.mp4", kw) for n, (kw, _) in BROKEN.items()} | {
        "quiet": (t / "quiet.mp4", dict(extra=("-af", "volume=-14dB"))), "loud": (t / "loud.mp4", dict(extra=("-af", "volume=6dB")))}
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda j: make(j[0], **j[1]), jobs.values()))
    (t / "junk.mp4").write_bytes(b"not a video")

    for name, (_, why) in list(BROKEN.items()) + [("junk", (None, "no picture")), ("missing", (None, "missing"))]:
        try:
            vc.prepare(t / f"{name}.mp4")
        except vc.BrokenVideo as e:
            assert why in str(e), (name, str(e))
        else:
            raise AssertionError(f"{name} was let through")

    for name in ("quiet", "loud"):
        f = t / f"{name}.mp4"; before = vc.inspect(f); vc.prepare(f); after = vc.inspect(f)
        assert abs(after["lufs"] - vc.TARGET_LUFS) <= vc.TOLERANCE, (name, before["lufs"], after["lufs"])
        assert abs(after["seconds"] - before["seconds"]) < 0.1 and after["peak"] <= -0.5 and not vc.problems(after), after
    with mock.patch.object(vc, "inspect", side_effect=AssertionError("read twice")):
        vc.prepare(t / "quiet.mp4")                                    # already passed: not read again
    assert not list(t.glob(".*")), "left a temporary file behind"

    said = []                                                          # the check itself failing must not stop a channel
    f = make(t / "fine.mp4")
    with mock.patch.object(vc, "_run", side_effect=FileNotFoundError("ffmpeg")):
        vc.prepare(f, log=said.append)
    assert "unchecked" in said[0]

    for code in (-9, 1, 234):                                          # ffmpeg killed or crashing says nothing about the video
        said.clear(); real = vc._run
        with mock.patch.object(vc, "_run", side_effect=lambda c, s: real(c, s) if c[0] == "ffprobe" else subprocess.CompletedProcess(c, code, "", "Killed")):
            vc.prepare(f, log=said.append)
        assert "unchecked" in said[0], (code, said)
    raw = bytearray(f.read_bytes()); a = raw.find(b"mdat") + 4000; raw[a:a + (len(raw) - a)*9//10] = bytes((len(raw) - a)*9//10)
    (t / "damaged.mp4").write_bytes(raw)
    try:
        said.clear(); vc.prepare(t / "damaged.mp4", log=said.append)
    except vc.BrokenVideo:
        pass
    else:
        raise AssertionError(f"damaged file was let through {said}")

    out = t / "chan"
    assert not vc.on_hold(out); vc.note_block(out); assert not vc.on_hold(out); vc.note_block(out); assert vc.on_hold(out)
    with mock.patch.object(time, "time", return_value=time.time() + 90000):
        assert not vc.on_hold(out)

    # the posting code: a broken video reaches neither platform, a good one goes on as before
    import bot, youtube_upload
    acc = mock.Mock(out_dir=str(t / "chan2"), yt_hashtags="", yt_tags=[], yt_token="x", content_type="town", ig_enabled=False, ig_token="", tiktok=False, buffer_tiktok="", promo_yt="", handle="@t")
    acc.name = "Test"; errors = []
    with mock.patch.multiple(bot, log_error=errors.append, log_post=mock.Mock(), _assert_may_post=mock.Mock(), _yt_posted=lambda: set(), _ig_posted=lambda: set()), \
         mock.patch.object(youtube_upload, "upload_video", return_value="abc") as up, mock.patch.dict(sys.modules, {"discord_notify": mock.Mock()}):
        assert bot._post_video(t / "black.mp4", "x", acc, {"youtube"}) == set() and not up.called and "NOT posted" in errors[0], errors
        assert bot._post_video(t / "quiet.mp4", "x", acc, {"youtube"}) == {"youtube"} and up.called
        # a platform the channel does not use is not "missing", unless it was asked for by name
        acc.yt_enabled = True; errors.clear()
        assert bot._post_video(t / "quiet.mp4", "x", acc) == {"youtube"} and not errors, errors
        assert bot._post_video(t / "quiet.mp4", "x", acc, "both") == {"youtube"} and not errors, errors      # what the hourly run sends
        assert bot._post_video(t / "quiet.mp4", "x", acc, ["instagram", "youtube"]) == {"youtube"} and not errors, errors      # a stored part 2
        assert bot._post_video(t / "quiet.mp4", "x", acc, "instagram") == set() and "Partial post" in errors[0], errors
    import coverage_check as cov
    with mock.patch.multiple(cov, ACCOUNT=acc, platform_start=lambda: {}, coverage=lambda days=None: {"v": {"youtube": True, "instagram": False, "when": 0}}):
        assert cov.gaps(check_deleted=False) == []
        acc.ig_enabled = True; assert cov.gaps(check_deleted=False) == [("v", "instagram")]
    with mock.patch.object(youtube_upload, "get_authenticated_service", side_effect=AssertionError("tried to upload")):
        try:
            youtube_upload.upload_video(str(t / "black.mp4"), "x"); raise SystemExit("black video uploaded")
        except vc.BrokenVideo:
            pass
print("video check ok")
