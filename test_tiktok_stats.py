"""python test_tiktok_stats.py -- a pretend Buffer. Touches no network and no real account."""
import json, os, sys, tempfile, time
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent / "scripts"))
import accounts, buffer_post as bp, tiktok_stats as ts, gen_dashboard as gd

def node(i, ch, sent, updated, views):
    return {"id": i, "text": f"Title {i}\n\n#fyp", "channelId": ch, "sentAt": sent, "externalLink": f"https://tiktok.com/{i}", "metricsUpdatedAt": updated,
            "metrics": [{"type": "views", "value": views}, {"type": "reactions", "value": 3}, {"type": "comments", "value": 2}, {"type": "shares", "value": 1}]}

new = ts.row(node("n", "c1", "2026-12-29T18:06:06.285Z", "2026-12-29T18:04:38.858Z", 0))
assert not new["counted"] and new["views"] is None, "a zero from before the video went out is not a count"
zero = ts.row(node("z", "c1", "2026-12-29T18:06:06Z", "2026-12-30T09:00:00Z", 0))
assert zero["counted"] and zero["views"] == 0, "a zero counted afterwards is a real zero"
assert not ts.row({"id": "x", "text": None, "sentAt": None, "metricsUpdatedAt": None, "metrics": None})["counted"]

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp); (tmp / "output").mkdir()
    A = [mock.Mock(id=i, out_dir=f"output/{i}", buffer_tiktok=h, tiktok_stats_hours=n) for i, h, n in (("car", "thecarveteran", 6), ("town", "this_series.exe", 2), ("dog", "", 6))]
    later = lambda hours, *who: [os.utime(tmp / f"output/{w}/tiktok_stats_asked.txt", (time.time() - hours * 3600,) * 2) for w in who or ("car", "town")]
    left = [None]
    chans = [{"id": "c1", "name": "this_series.exe", "displayName": "", "service": "tiktok", "organization": "o"},
             {"id": "c2", "name": "thecarveteran", "displayName": "", "service": "tiktok", "organization": "o"}]
    nodes, asked = [node("1", "c1", "2026-12-29T18:00:00Z", "2026-12-30T09:00:00Z", 500), node("2", "c2", "2026-12-29T18:00:00Z", "2026-12-30T09:00:00Z", 70)], []
    def ask(q, **v): asked.append(v); return {"posts": {"edges": [{"node": n} for n in nodes]}}
    with mock.patch.object(ts, "ROOT", tmp), mock.patch.object(bp, "left", lambda: left[0]), mock.patch.object(accounts, "all_accounts", lambda: A), \
         mock.patch.object(bp, "channels", lambda: asked.append("channels") or chans), mock.patch.object(bp, "_ask", ask):
        read = lambda i: json.loads((tmp / f"output/{i}/tiktok_stats.json").read_text(encoding="utf-8"))
        ts.main()
        assert read("town")["totalViews"] == 500 and read("car")["totalViews"] == 70, "each channel gets its own numbers"
        assert not (tmp / "output/dog").exists() and len(asked) == 2, "channels are looked up once for everyone"
        ts.main(); assert len(asked) == 2, "asked again at once: that would use up the requests posting needs"
        later(6)
        nodes[:] = [node("3", "c1", "2026-12-30T18:00:00Z", "2026-12-30T17:59:00Z", 0)]
        ts.main(); assert [m["id"] for m in read("town")["media"]] == ["3", "1"] and read("town")["totalViews"] == 500, "older posts are kept"
        n = len(asked); later(2); ts.main(); assert asked[n:][-1]["channels"] == ["c1"], "after 2 hours only the new channel is asked about"
        n = len(asked); later(2); left[0] = 499; ts.main(); assert len(asked) == n, "few requests left: back to 6 hours, posting needs them"
        later(6); ts.main(); assert sorted(asked[-1]["channels"]) == ["c1", "c2"] and len(asked) == n + 2, "one request for both"
        left[0] = 1800
        later(6)
        with mock.patch.object(bp, "channels", side_effect=bp.BufferError("down")) as down:
            ts.main(); ts.main(); assert down.call_count == 1 and read("town")["totalViews"] == 500, "Buffer down: old numbers stay and it is not hammered"
    d = tmp / "output/town"
    (d / "buffer_posts.json").write_text(json.dumps([{"video": "a", "id": "1", "status": "sent"}, {"video": "b", "id": "9", "status": "sending", "when": "2026-12-30T20:00:00"}, {"video": "c", "id": "8", "status": "error"}]))
    (d / "b_caption.txt").write_text("Just sent\n#x", encoding="utf-8")
    tt = gd._tiktok(A[1], d)
    assert [(m["id"], m["caption"]) for m in tt["media"]][:1] == [("9", "Just sent")] and len(tt["media"]) == 3
    assert gd._tiktok(A[2], tmp / "output/dog")["media"] == []
print("ok")
