"""python test_buffer_post.py -- posts to a pretend Buffer. Touches no network and no real account."""
import json, os, sys, tempfile
from pathlib import Path
from unittest import mock
import buffer_post as bp
from accounts import Account, all_accounts

bp.CHANNELS_FILE = Path(tempfile.mkdtemp()) / "channels.json"         # never the real one
assert bp.fit("Hi\n\n#reels #fyp #reelsmith") == "Hi\n\n#fyp #reelsmith"
names = [a.buffer_tiktok for a in all_accounts() if a.buffer_tiktok]; assert len(names) == len(set(names)) <= 3, "one TikTok each, and three on the free plan"
assert all(isinstance(a.buffer_tiktok, str) for a in all_accounts())
assert bp.fit("a b") == "a b" and len(bp.fit("word " * 900)) <= 2200 and bp.fit("word " * 900).endswith("word")
assert len(bp.fit("😬 " * 1500).encode("utf-16-le")) // 2 <= 2200, "emoji count double"

class Buffer:
    """Answers like Buffer's API."""
    def __init__(self): self.posts, self.uploads, self.refuse, self.lost, self.status = [], [], None, False, "sending"
    def post(self, url, headers=None, json=None, data=None, timeout=None):
        assert headers["Authorization"] == "Bearer k"
        def answer(code, body): return mock.Mock(status_code=code, text=str(body), json=lambda: body)
        if url == bp.UPLOADS:
            self.uploads.append(len(data.read())); assert headers["Upload-Length"] == str(self.uploads[-1])
            return answer(201, {"id": f"asset{len(self.uploads)}", "status": "ready"})
        q = json["query"]
        if "engagementInboxByPostIds" in q:
            if self.lost: raise ConnectionError("lost")
            assert json["variables"]["ids"] == ["p2"]; n = 0 if json["variables"]["after"] is None else 1
            c = lambda i, who, text, own=False, parent=None: {"node": {"id": i, "text": text, "publishedAt": f"2027-01-01T0{i}", "isOwnEngagement": own, "parentId": parent, "author": {"username": who}}}
            return answer(200, {"data": {"engagementInboxByPostIds": {"pageInfo": {"hasNextPage": n == 0, "endCursor": "x"}, "edges":
                [[c("5", "ann", "B"), c("4", "us", "A", own=True), c("3", "bob", "a!!")], [c("2", "ann", "A"), c("1", "cat", "A", parent="3")]][n]}}})
        if "engagementInboxByChannelIds" in q:
            self.looks = getattr(self, "looks", 0) + 1; assert json["variables"]["ids"] == ["c1", "c2"]
            return answer(200, {"data": {"engagementInboxByChannelIds": {"edges": [{"node": {"id": "e1", "text": "B", "publishedAt": "t", "status": "unreplied", "isOwnEngagement": False, "parentId": None, "postId": "p2", "publicUrl": "u", "channelId": "c1", "author": {"username": "ann"}}}]}}})
        if "replyToEngagement" in q:
            return answer(200, {"data": {"replyToEngagement": {"message": self.refuse} if self.refuse else {"engagement": {"id": "r"}}}})
        if "organizations" in q: return answer(200, {"data": {"account": {"organizations": [{"id": "o"}]}}})
        if "channels(" in q: return answer(200, {"data": {"channels": [{"id": "c1", "name": "this_series.exe", "displayName": "", "service": "tiktok"},
                                                                       {"id": "c2", "name": "thecarveteran", "displayName": "Car", "service": "tiktok"},
                                                                       {"id": "c3", "name": "this_series.exe", "displayName": "", "service": "instagram"}]}})
        if "createPost" in q:
            if self.refuse: return answer(200, {"data": {"createPost": {"message": self.refuse}}})
            self.posts.append(json["variables"]["input"])
            if self.lost: raise ConnectionError("lost")
            return answer(200, {"data": {"createPost": {"post": {"id": f"p{len(self.posts)}", "status": "sending"}}}})
        return answer(200, {"data": {"post": {"status": self.status, "externalLink": None, "error": {"message": "too long"} if self.status == "error" else None}}})

def fails(call, words):
    try: call()
    except bp.BufferError as e: assert words in str(e), e
    else: raise AssertionError(f"expected: {words}")

with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"BUFFER_API_KEY": "k"}):
    fake, d = Buffer(), Path(d); acc = Account(); acc.id, acc.out_dir, acc.buffer_tiktok = "x", str(d), "@this_series.exe"
    v = [d / f"v{n}.mp4" for n in range(6)]; [p.write_bytes(b"x" * 10) for p in v]
    with mock.patch("requests.post", fake.post):
        bp.post(acc, v[0], "draft", draft=True); assert fake.posts[0]["saveToDraft"] is True and fake.posts[0]["mode"] != "shareNow" and bp.sent(acc) == []
        bp.post(acc, v[0], "Hi #x"); p = fake.posts[1]
        assert p["channelId"] == "c1" and p["mode"] == "shareNow" and p["saveToDraft"] is False and p["schedulingType"] == "automatic" and p["metadata"]["tiktok"]["isAiGenerated"] is True
        fails(lambda: bp.post(acc, v[0], "again"), "already sent"); assert len(fake.posts) == 2, "never twice"
        fake.lost = True
        try: bp.post(acc, v[1], "x")
        except ConnectionError: pass
        fake.lost = False; fails(lambda: bp.post(acc, v[1], "x"), "already sent")
        fake.refuse = "limit reached"; fails(lambda: bp.post(acc, v[2], "x"), "limit reached"); fake.refuse = None
        said = []; bp.check(acc, said.append); assert not said; fake.status = "error"; bp.check(acc, said.append); bp.check(acc, said.append)
        assert len(said) == 1 and "too long" in said[0], ("a failure is told once", said)
        acc.buffer_tiktok = "somebody_else"; n = len(fake.uploads); fails(lambda: bp.post(acc, v[3], "x"), "0 TikTok channels"); assert len(fake.uploads) == n, "an unknown channel uploads nothing"
        # the inbox is looked at once in two hours for all channels together, and a refused reply is an error
        assert [(r["channel"], r["text"], r["post"]) for r in bp.inbox()] == [("this_series.exe", "B", "p2")] and bp.inbox() and fake.looks == 1
        bp.reply("e1", "hi"); fake.refuse = "not allowed"; fails(lambda: bp.reply("e1", "hi"), "not allowed"); fake.refuse = None
        assert bp._headers("instagram") == bp._headers()
        with mock.patch.dict(os.environ, {"BUFFER_API_KEY_INSTAGRAM": "k2"}): assert bp._headers("instagram")["Authorization"] == "Bearer k2" and bp._headers()["Authorization"] == "Bearer k"
        # TikTok comments are votes too: the latest one per person, never our own, never replies to others
        acc.buffer_tiktok = "this_series.exe"; sys.path.insert(0, "town"); import series
        cur = {"video": str(v[0]), "caption": "x", "vote": {"a": "Run", "b": "Hide"}}
        with mock.patch.multiple(series, instagram_comments=lambda *a: [("ig:zed", "A")], youtube_comments=lambda *a: []):
            got = series.count_votes(acc, cur); assert (got["a"], got["b"]) == (2, 1), got
            assert bp.comments(acc, "never sent") == []
            fake.lost = True; got = series.count_votes(acc, cur); fake.lost = False; assert (got["a"], got["b"]) == (1, 0), "a Buffer problem must not stop the vote"
            acc.buffer_tiktok, keep = "", acc.buffer_tiktok; got = series.count_votes(acc, cur); acc.buffer_tiktok = keep; assert (got["a"], got["b"]) == (1, 0)
        # inside the bot: only channels with a Buffer name use it, and it cannot hurt the other posts
        import bot, video_check, youtube_upload
        acc.buffer_tiktok, acc.tiktok, acc.ig_enabled = "this_series.exe", True, False; errors, queue = [], mock.Mock()
        with mock.patch.multiple(bot, log_error=errors.append, log_post=mock.Mock(), _assert_may_post=mock.Mock(), _yt_posted=lambda: set(), _ig_posted=lambda: set()), \
             mock.patch.object(video_check, "prepare"), mock.patch.object(youtube_upload, "upload_video", return_value="abc"), mock.patch.dict(sys.modules, {"tiktok_queue": queue, "discord_notify": mock.Mock()}), \
             mock.patch.object(bot.config, "TIKTOK_APPROVAL_GATE", True):
            n = len(fake.posts); assert bot._post_video(v[4], "x", acc) == {"youtube"} and len(fake.posts) == n + 1 and not queue.add.called
            fake.refuse = "no"; assert bot._post_video(v[5], "x", acc) == {"youtube"} and any("Buffer" in e and "no" in e for e in errors); fake.refuse = None
            acc.buffer_tiktok = ""; n = len(fake.posts); bot._post_video(v[3], "x", acc); assert len(fake.posts) == n and queue.add.called, "without Buffer the Approve button stays"
    with mock.patch.dict(os.environ, {"BUFFER_API_KEY": ""}): fails(lambda: bp.channels(fresh=True), "BUFFER_API_KEY")
# --- the channel list is remembered, so posting does not use up the month's requests
with mock.patch.object(bp, "_ask") as ask:
    ask.side_effect = lambda q, **v: {"account": {"organizations": [{"id": "o"}]}} if "organizations" in q else {"channels": [{"id": "c1", "name": "this_series.exe", "displayName": "", "service": "tiktok"}]}
    bp.CHANNELS_FILE.unlink(missing_ok=True); town = next(a for a in all_accounts() if a.buffer_tiktok == "this_series.exe")
    assert bp.channel_for(town)["id"] == bp.channel_for(town)["id"] == "c1" and ask.call_count == 2, "looked up once a day"
    bp.CHANNELS_FILE.write_text("[]"); assert bp.channel_for(town)["id"] == "c1" and ask.call_count == 4, "a channel connected later is found"
print("buffer ok")
