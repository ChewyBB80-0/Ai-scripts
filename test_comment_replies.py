"""python test_comment_replies.py -- touches no network, posts nothing."""
import csv, json, sys, tempfile, types
from pathlib import Path
import comment_replies as c
from accounts import Account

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
print("ok")
