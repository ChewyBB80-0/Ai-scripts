#!/usr/bin/env python3
"""
cohort_report.py -- one-screen "does it work" report for media_maker channels.

Joins three sources already on disk:
  output/video_attrs.jsonl  -> title, account, hint_source, cta_variant, source, at
  output/post_log.csv       -> story_title -> video_id, status
then pulls live numbers per channel:
  YouTube Data API videos.list        -> viewCount (reliable)
  YouTube Analytics videosRetentions  -> averageViewDuration / retention (best-effort)

Groups videos into cohorts by hint_source (trend_queue / trend_discovery /
manual-legacy) and by channel, prints a compact table, and writes a one-screen
HTML report to output/cohort_report.html.

Read-only. No posting. Safe to run any time. Usage:
  ./venv/bin/python cohort_report.py [--by cohort|channel|both]
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import sys

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"


def _load_accounts() -> dict:
    data = json.loads((HERE / "accounts.json").read_text())
    if isinstance(data, dict):
        data = data.get("accounts", data.get("channels", []))
    out = {}
    for a in data:
        out[a["id"]] = a
    return out


def _load_video_attrs() -> list:
    rows = []
    p = OUT / "video_attrs.jsonl"
    if p.exists():
        for ln in p.read_text().splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
    return rows


def _load_post_log() -> dict:
    """title -> {video_id, status, ts} ; last-seen (most recent) wins."""
    m: dict = {}
    p = OUT / "post_log.csv"
    if not p.exists():
        return m
    with open(p, newline="") as f:
        for row in csv.reader(f):
            if len(row) < 4 or row[0] == "timestamp":
                continue
            ts, title, video_id, status = row[0], row[1], row[2], row[3]
            if not video_id:
                continue
            m[title] = {"video_id": video_id, "status": status, "ts": ts}
    return m


def _cohort(hint_source: str | None) -> str:
    hs = (hint_source or "").strip()
    if hs == "trend_queue":
        return "trend-queue"
    if hs == "trend_discovery":
        return "trend-discovery"
    if hs in ("caller", "manual"):
        return "manual"
    return "legacy" if not hs else hs


def _fetch_views(account_id: str, a: dict, video_ids: list) -> dict:
    """video_id -> int views via YouTube Data API (channel's own token)."""
    if not video_ids:
        return {}
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    tok = a.get("yt_token")
    if not tok or not (HERE / tok).exists():
        return {}
    creds = Credentials.from_authorized_user_file(HERE / tok)
    yt = build("youtube", "v3", credentials=creds)
    result: dict = {}
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        try:
            r = (
                yt.videos()
                .list(id=",".join(chunk), part="statistics")
                .execute()
            )
            for item in r.get("items", []):
                result[item["id"]] = int(
                    item.get("statistics", {}).get("viewCount", 0)
                )
        except Exception as e:  # noqa: BLE001
            print(f"  [views:{account_id}] Data API failed: {type(e).__name__}: {str(e)[:120]}", file=sys.stderr)
        for vid in chunk:
            result.setdefault(vid, None)
    return result


def _fetch_retention(a: dict, video_ids: list) -> tuple[dict, bool]:
    """video_id -> avg seconds watched, via YouTube Analytics (best-effort)."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    tok = a.get("yt_token")
    if not tok or not (HERE / tok).exists():
        return {}, False
    channel = a.get("yt_channel_id")
    if not channel:
        return {}, False
    end = datetime.now().strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
    try:
        creds = Credentials.from_authorized_user_file(
            HERE / tok, ["https://www.googleapis.com/auth/yt-analytics.readonly"]
        )
        an = build("youtubeanalytics", "v2", credentials=creds)
        r = an.reports().query(
            channelId=channel,
            startDate=start,
            endDate=end,
            dimensions="videoId",
            metrics="averageViewDuration,views",
            filters=f"videoId in {','.join(video_ids)}" if video_ids else None,
            maxResults=min(len(video_ids), 10000) or 500,
        ).execute()
        out = {}
        for it in r.get("data", {}).get("items", []):
            out[it["dimensions"]["videoId"]] = float(it["metrics"][0][0])
        return out, True
    except Exception as e:  # noqa: BLE001
        print(f"  [retention] Analytics unavailable ({type(e).__name__}): {str(e)[:100]}", file=sys.stderr)
        return {}, False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--by", choices=["cohort", "channel", "both"], default="both")
    args = ap.parse_args()

    accounts = _load_accounts()
    vattrs = _load_video_attrs()
    postlog = _load_post_log()

    # link: for each video_attr row that has a posted video_id
    linked = []
    for row in vattrs:
        title = row.get("title")
        if not title or title not in postlog:
            continue
        acc = row.get("account", "")
        if acc not in accounts:
            continue
        linked.append(
            {
                "title": title,
                "account": acc,
                "cohort": _cohort(row.get("hint_source")),
                "video_id": postlog[title]["video_id"],
                "at": row.get("at", ""),
            }
        )

    ids_by_acc: dict[str, list] = defaultdict(list)
    for l in linked:
        if l["video_id"] not in ids_by_acc[l["account"]]:
            ids_by_acc[l["account"]].append(l["video_id"])

    views_by_acc: dict[str, dict] = {}
    ret_by_acc: dict[str, dict] = {}
    ret_ok = False
    for acc, ids in ids_by_acc.items():
        a = accounts[acc]
        views_by_acc[acc] = _fetch_views(acc, a, ids)
        ret, ok = _fetch_retention(a, ids)
        ret_by_acc[acc] = ret
        ret_ok = ret_ok or ok

    # attach views/retention to each linked row
    for l in linked:
        vmap = views_by_acc.get(l["account"], {})
        rmap = ret_by_acc.get(l["account"], {})
        l["views"] = vmap.get(l["video_id"])
        l["ret"] = rmap.get(l["video_id"])

    def _stats(rows: list) -> dict:
        rows = [r for r in rows if r.get("views") is not None]
        if not rows:
            return {"n": 0}
        total = sum(r["views"] for r in rows)
        top = max(rows, key=lambda r: r["views"])
        rets = [r["ret"] for r in rows if r.get("ret") is not None]
        return {
            "n": len(rows),
            "total_views": total,
            "avg_views": round(total / len(rows), 1),
            "top_video": top["title"],
            "top_views": top["views"],
            "avg_ret_sec": round(sum(rets) / len(rets), 1) if rets else None,
        }

    cohorts = defaultdict(list)
    channels = defaultdict(list)
    for l in linked:
        cohorts[l["cohort"]].append(l)
        channels[l["account"]].append(l)

    cohort_stats = {c: _stats(rs) for c, rs in cohorts.items()}
    channel_stats = {c: _stats(rs) for c, rs in channels.items()}
    overall = _stats(linked)

    # ---------- stdout ----------
    print("\n=== Cohort performance (posted videos, live views) ===")
    print(f"{'cohort':<18}{'videos':>7}{'avg views':>11}{'avg ret(s)':>12}   top video")
    for c in sorted(cohort_stats):
        s = cohort_stats[c]
        if s.get("n", 0) == 0:
            print(f"{c:<18}{0:>7}{'-':>11}{'-':>12}   (no posted video data)")
            continue
        ret = str(s.get("avg_ret_sec")) if s.get("avg_ret_sec") is not None else ("n/a" if not ret_ok else "0.0")
        print(f"{c:<18}{s['n']:>7}{s['avg_views']:>11}{ret:>12}   {s['top_video']}")

    if "cohort" in (args.by, "both") and cohort_stats:
        base = cohort_stats.get("legacy", cohort_stats.get("manual", {}))
        base_avg = base.get("avg_views")
        for c in ("trend-queue", "trend-discovery"):
            cs = cohort_stats.get(c)
            if cs and cs.get("avg_views") is not None and base_avg:
                delta = ((cs["avg_views"] - base_avg) / base_avg) * 100
                verdict = "above" if delta >= 0 else "below"
                print(f"\n>> {c} avg {cs['avg_views']} views is {delta:+.0f}% {verdict} the manual/legacy baseline ({base_avg}).")
                if cs.get("n", 0) < 5:
                    print(f"   (n={cs['n']} -- too small to call yet)")

    if "channel" in (args.by, "both"):
        print("\n=== Per channel ===")
        print(f"{'channel':<16}{'videos':>7}{'avg views':>11}   top video")
        for c in sorted(channel_stats):
            s = channel_stats[c]
            if s.get("n", 0) == 0:
                print(f"{c:<16}{0:>7}{'-':>11}   (no data)")
                continue
            print(f"{c:<16}{s['n']:>7}{s['avg_views']:>11}   {s['top_video']}")

    print(f"\nOverall: {overall.get('n', 0)} posted videos, {overall.get('total_views', 0)} total views.")
    print(f"Retention (avg watch time): {'available' if ret_ok else 'NOT available from this host -- views only'}")

    # ---------- HTML one-screener ----------
    html = _render_html(cohort_stats, channel_stats, overall, ret_ok)
    OUT.mkdir(exist_ok=True)
    (OUT / "cohort_report.html").write_text(html)
    print(f"\nWrote one-screen report: {OUT / 'cohort_report.html'}")


def _render_html(cohort_stats: dict, channel_stats: dict, overall: dict, ret_ok: bool) -> str:
    def _row(name, s):
        if not s.get("n"):
            return f"<tr><td>{name}</td><td>0</td><td>-</td><td>-</td><td>-</td></tr>"
        ret = f"{s['avg_ret_sec']:.0f}s" if s.get("avg_ret_sec") is not None else "-"
        return (
            f"<tr><td>{name}</td><td>{s['n']}</td><td>{s['avg_views']:.0f}</td>"
            f"<td>{ret}</td><td>{s['top_video']}</td></tr>"
        )

    crows = "".join(_row(c, s) for c, s in sorted(cohort_stats.items()))
    hrows = "".join(_row(c, s) for c, s in sorted(channel_stats.items()))
    n = overall.get("n", 0)
    tv = overall.get("total_views", 0)
    retline = "avg watch time available" if ret_ok else "retention not reachable from host -- showing view counts"
    return f"""<!doctype html><html><head><meta charset=utf-8>
<title>Cohort report</title>
<style>body{{font:14px/1.4 system-ui,Segoe UI;margin:24px;color:#111}}
h1{{font-size:20px;margin:0 0 4px}}p.meta{{color:#666;margin:0 0 16px}}
table{{border-collapse:collapse;width:100%;margin-bottom:20px}}
th,td{{border:1px solid #ddd;padding:6px 10px;text-align:left}}
th{{background:#f5f5f5}}.card{{border:1px solid #e0e0e0;border-radius:8px;padding:14px 16px;margin-bottom:16px}}</style>
</head><body>
<h1>Content cohort report</h1>
<p class="meta">{n} posted videos &middot; {tv:,} total views &middot; {retline} &middot; generated {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
<div class="card"><h2 style="font-size:15px;margin-top:0">By cohort (topic provenance)</h2>
<table><tr><th>cohort</th><th>videos</th><th>avg views</th><th>avg watch</th><th>top video</th></tr>{crows}</table></div>
<div class="card"><h2 style="font-size:15px;margin-top:0">By channel</h2>
<table><tr><th>channel</th><th>videos</th><th>avg views</th><th>avg watch</th><th>top video</th></tr>{hrows}</table></div>
<p style="color:#666;font-size:12px">Cohorts: <b>trend-queue</b> = approved trend topics; <b>trend-discovery</b> = auto-discovered trends; <b>manual/legacy</b> = hand-picked or pre-provenance. A trend cohort beating the baseline with n&ge;5 is a real signal.</p>
</body></html>"""


if __name__ == "__main__":
    main()
