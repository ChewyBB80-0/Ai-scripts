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
# --- free OmniRoute models: the next one is asked when one fails, nobody answering is not a try, and nothing is paid for
import requests
class Says:
    def __init__(self, text, ok=True): self.text, self.ok = text, ok
    def raise_for_status(self):
        if not self.ok: raise requests.HTTPError("429")
    def json(self): return {"choices": [{"message": {"content": self.text}}]}
asked, real_post, real_gateway = [], requests.post, ts._gateway
def post(answers):
    def p(url, json, **k):
        asked.append(json["model"]); a = answers[len(asked) - 1]
        if isinstance(a, Exception): raise a
        return a
    asked.clear(); requests.post = p
ts._gateway = lambda: ("http://gateway", "k")
assert all(m.endswith(("free",)) for m in ts.SORT_MODELS), "free models only"
post([requests.ReadTimeout("slow"), Says('Sure! {"picks": []}')])
assert "picks" in ts.ask_sorter("x") and asked == list(ts.SORT_MODELS)
with tempfile.TemporaryDirectory() as d:
    ts.QUEUE_FILE = Path(d) / "q.json"
    again = lambda: ts.sort_report(report=lambda: ("5", "t"), accounts=accounts, used=lambda a: [])
    for _ in range(5):
        post([requests.ConnectionError("off")]); assert again() == 0 and len(asked) == 1
    assert ts.load_queue().get("sort_tries") == {} and "sorted_report" not in ts.load_queue(), "the report waits for the PC"
    post([Says(reply)]); assert again() == 2 and ts.load_queue()["sorted_report"] == "5"
    q = ts.load_queue(); q["entries"] = [{"account_id": "carveteran", "topic": "the out-of-office reply that exposed the affair", "source": "trend_report", "status": "used", "ts": ts._now()}]; ts.save_queue(q)
    same = '{"picks": [{"account_id": "carveteran", "topic": "When an honest out-of-office reply goes viral, unexpected consequences unfold", "why": "x"}]}'
    assert ts.sort_report(report=lambda: ("6", "t"), ask=lambda p: same, accounts=accounts, used=lambda a: []) == 0, "one trend, one video"
requests.post, ts._gateway = real_post, real_gateway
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
