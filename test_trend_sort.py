"""Offline test of sorting the trend report into channels."""
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import trend_spotter as ts

acc = lambda i, on=True: SimpleNamespace(id=i, name=i, trend_enabled=on, dialogue_cast=None, yt_tags=(i,), genres=None, post_log="x")
accounts = [acc("duke_biscuit"), acc("carveteran"), acc("bonus_mammoth"), acc("thisseriesexe", False)]
reply = """{"picks": [
 {"account_id": "carveteran", "topic": "Checking wipers before a winter road trip", "why": "holiday travel"},
 {"account_id": "carveteran", "topic": "A second car topic the same day", "why": "x"},
 {"account_id": "duke_biscuit", "topic": "dog paw care in salted snow", "why": "x"},
 {"account_id": "bonus_mammoth", "topic": "An anime clip idea nobody wants", "why": "x"},
 {"account_id": "duke_biscuit", "topic": "see www.bad.example for more", "why": "x"}]}"""
with tempfile.TemporaryDirectory() as d:
    ts.QUEUE_FILE = Path(d) / "q.json"
    prompts = []
    def ask(p): prompts.append(p); return reply
    run = lambda **k: ts.sort_report(**({"report": lambda: ("1", "some trends"), "ask": ask, "accounts": accounts,
                                        "used": lambda a: ["Dog paw care in salted snow"] if a.id == "duke_biscuit" else []} | k))
    assert run() == 1, "one per channel, no repeats, no links, not the anime channel"
    assert "bonus_mammoth" not in prompts[0] and "thisseriesexe" not in prompts[0]
    e = ts.load_queue()["entries"]
    assert len(e) == 1 and e[0]["approved_by"] == "auto" and e[0]["status"] == "approved"
    assert run() == 0 and len(prompts) == 1, "a report is sorted once"
    assert run(report=lambda: ("", "")) == 0 and run(report=lambda: 1 / 0) == 0, "no report or an error never fails the run"
    assert run(report=lambda: ("2", "t"), ask=lambda p: "not json") == 0
    q = ts.load_queue(); q["entries"][0]["ts"] = (datetime.now(timezone.utc) - timedelta(hours=60)).isoformat(); ts.save_queue(q)
    assert ts.pop_approved_trend("carveteran") == "" and ts.load_queue()["entries"][0]["status"] == "expired"
with tempfile.TemporaryDirectory() as d:
    ts.QUEUE_FILE = Path(d) / "q.json"
    calls = []
    for _ in range(6):
        ts.sort_report(report=lambda: ("9", "t"), ask=lambda p: calls.append(p) or "not json", accounts=accounts, used=lambda a: [])
    assert len(calls) == ts.SORT_TRIES, "a bad answer is not paid for every hour"
assert ts.repeats("Why dogs get whisker fatigue from deep bowls", ["dog whisker fatigue and bowl stress"])
assert not ts.repeats("Checking wipers before a winter road trip", ["winter tire pressure drop"])

# --- a channel that is not due keeps its approved topic
import bot, video_check
from accounts import get_account
with tempfile.TemporaryDirectory() as d:
    ts.QUEUE_FILE = Path(d) / "q.json"
    for cid in ("duke_biscuit", "storypulseofficial"):
        acc = get_account(cid)
        acc.post_log, acc.queue_file, acc.out_dir = str(Path(d) / "log.csv"), str(Path(d) / "sq.json"), d
        ts.save_queue({"entries": [{"account_id": cid, "topic": "a topic", "status": "approved", "ts": ts._now()}]})
        video_check.on_hold = lambda *_: False
        bot.todays_story_count, bot._too_soon = lambda: 0, lambda a: 5.0
        bot.todays_upload_count = bot.this_weeks_upload_count = lambda: 0
        bot._queue_pop_due, bot.pick_background_set = lambda: None, lambda *a, **k: ["clip"]
        bot.run_once(account=acc)
        assert ts.load_queue()["entries"][0]["status"] == "approved", f"{cid}: topic used up with no video due"
print("trend sort ok")
