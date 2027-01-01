"""python test_comment_replies.py -- touches no network, posts nothing."""
import csv, json, sys, tempfile, types
from pathlib import Path
import comment_replies as c
from accounts import Account

# every channel tells the truth about who is talking, and the anime channel does not call the shows computer-made
from accounts import all_accounts
for a in all_accounts():
    p = c._reply_prompt("is this a real voice?", "x", "@ann", a)
    assert "say it's an AI" in p and "Never claim to be a real person" in p and p.count("how the videos are made") == 1, a.id
    assert ("anime clips" in p) == (a.id == "bonus_mammoth") and ("computer-made" in p) == (a.id != "bonus_mammoth"), a.id

with tempfile.TemporaryDirectory() as d:
    acc = Account(); acc.id, acc.out_dir, acc.post_log, acc.content_type = "fake", d, str(Path(d, "post_log.csv")), "town"
    ep = lambda slug, a, b: {"slug": slug, "title": f"Title {slug}", "spoken": f"Story {slug}.", "vote": {"a": a, "b": b}}
    Path(d, "town_series.json").write_text(json.dumps({"current": ep("two", "Race Granny", "Unplug Granny"), "history": [ep("one", "Unplug Chad", "Eat banana")]}))
    with open(acc.post_log, "w", newline="") as f:
        csv.writer(f).writerows([["t", "town_one", "V1", "posted"], ["t", "town_two", "V2", "posted"]])
    Path(d, "town_one_caption.txt").write_text("First line\n\nA) x", encoding="utf-8")

    # the reply is told the right episode, on YouTube and on Instagram, also when it is an old one
    assert c._town_story(acc, video_id="V2")["slug"] == "two" and c._town_story(acc, video_id="V1")["slug"] == "one"
    assert c._town_story(acc, caption="First line\n\nmore\n#tags")["slug"] == "one"
    assert c._town_story(acc, video_id="nope") is None and c._town_story(acc) is None
    assert "vote for: Eat banana" in c._town_context(c._town_story(acc, video_id="V1"), "B")
    assert "vote for" not in c._town_context(c._town_story(acc, video_id="V1"), "lol") and c._town_context(None, "A")

    # a skipped comment is asked about once, not every hour; a dry run remembers nothing
    asked = []
    c._generate_reply = lambda text, *a: asked.append(text)
    item = {"id": "T1", "snippet": {"channelId": "me", "topLevelComment": {"id": "C1", "snippet": {"textOriginal": "spam", "authorDisplayName": "@x", "videoId": "V1"}}}}
    call = lambda out: types.SimpleNamespace(execute=lambda: out)
    yt = types.SimpleNamespace(channels=lambda: types.SimpleNamespace(list=lambda **k: call({"items": [{"id": "me"}]})),
                               commentThreads=lambda: types.SimpleNamespace(list=lambda **k: call({"items": [item]}), list_next=lambda *a: None))
    sys.modules["youtube_upload"] = types.SimpleNamespace(get_authenticated_service=lambda t: yt)
    c.reply_youtube(acc, 5, True); c.reply_youtube(acc, 5, False); c.reply_youtube(acc, 5, False)
    assert asked == ["spam"] * 2, asked
    acc = types.SimpleNamespace(id="fake", out_dir=d, post_log=acc.post_log, content_type="town", ig_user_id="u", ig_token="t"); asked.clear()
    pages = {"media": {"data": [{"id": "M1", "caption": "First line"}]}, "comments": {"data": [{"id": "C2", "text": "spam", "username": "y"}]}}
    c.requests = types.SimpleNamespace(get=lambda url, **k: types.SimpleNamespace(json=lambda: pages[url.rsplit("/", 1)[1]]))
    c.reply_instagram(acc, 5, False); c.reply_instagram(acc, 5, False)
    assert asked == ["spam"], asked
    # TikTok: the right channel, the right story, each comment once, and never our own or an answer to somebody else
    import buffer_post
    row = lambda i, text, **k: {"id": i, "channel": "this_series.exe", "at": "2027-01-01T10:00", "user": "ann", "text": text, "status": "unreplied", "own": False, "parent": None, "post": "P1", "link": "https://t/x"} | k
    rows = [row("1", "B"), row("2", "ours", own=True), row("3", "to somebody", parent="1"), row("4", "done", status="replied"), row("5", "other", channel="thecarveteran"), row("6", "spam")]
    sent = []
    buffer_post.inbox, buffer_post.sent = lambda s: rows, lambda a: [{"id": "P1", "video": "town_one"}]
    buffer_post.reply = lambda i, t: sent.append((i, t))
    told = []
    c._generate_reply = lambda text, context, *a: told.append((text, context)) or (None if text == "spam" else "Banana it is!")
    c.time = types.SimpleNamespace(sleep=lambda s: None)
    acc.buffer_tiktok = "@this_series.exe"
    assert c.reply_tiktok(acc, 5, True) == 1 and sent == [], "a preview sends nothing"
    assert c.reply_tiktok(acc, 5, False) == 1 and c.reply_tiktok(acc, 5, False) == 0 and sent == [("1", "Banana it is!")], sent
    assert "vote for: Eat banana" in told[0][1] and {t for t, _ in told} == {"B", "spam"}
    seen = c._load_seen(acc)
    assert seen["tt:1"]["reply"] == "Banana it is!" and seen["tt:1"]["video"] == "Title one" and seen["tt:4"]["state"] == "replied" and seen["tt:6"]["state"] == "skipped"
    assert not {"tt:2", "tt:3", "tt:5"} & set(seen)
    def lost(i, t): raise ConnectionError("lost")
    rows[:] = [row("7", "A")]; buffer_post.reply = lost
    try: c.reply_tiktok(acc, 5, False)
    except ConnectionError: pass
    buffer_post.reply = lambda i, t: sent.append((i, t))
    assert c.reply_tiktok(acc, 5, False) == 0 and len(sent) == 1, "an answer that got lost is not sent twice"
    acc.buffer_tiktok = ""; assert c.reply_tiktok(acc, 5, False) == 0

    # the dashboard: a comment is only ever text
    sys.path.insert(0, "scripts"); import gen_dashboard as g, accounts
    acc.name, acc.handle, acc.tiktok, acc.buffer_tiktok = "Fake", "@f", False, "x"
    bad = "</script><script>alert(1)</script>"
    c._save_seen(acc, {"1": {"platform": "TikTok", "user": "eve", "text": bad, "at": "2027-01-01", "video": "", "link": "javascript:alert(1)", "reply": "", "state": ""}})
    Path(d, "channel_stats.json").write_text(json.dumps({"channel": "Fake", "subscribers": 1, "fetchedAt": "2027-01-01T00:00:00+00:00", "videos": []}))
    g.OUT, g.HIST, g.PHIST = Path(d, "x.html"), Path(d, "h.json"), Path(d, "p.json"); accounts.all_accounts = lambda: [acc]
    g.build(); page = g.OUT.read_text(encoding="utf-8")
    assert "alert(1)" in page and bad not in page and "\\u003c/script>" in page
print("ok")
