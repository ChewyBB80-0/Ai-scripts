"""
tiktok_stats.py
TikTok views, likes, comments and shares for every channel that posts through
Buffer, written to <out_dir>/tiktok_stats.json for the dashboard.

Buffer's free plan gives 2,000 requests a month and POSTING uses the same ones,
so each channel is asked about every 6 hours, or every `tiktok_stats_hours` from
accounts.json. Buffer itself counts once a day: asking more often shows that count
sooner, it does not make more of them. With few requests left it is 6 hours again.

Until that first count Buffer reports 0 views. That is "not counted yet", not
"nobody watched", so such a post is saved with counted=false and views=null.

    python scripts/tiktok_stats.py           what run_all.py runs, hourly
    python scripts/tiktok_stats.py --now     ask Buffer now
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NORMAL = 6                  # hours
KEEP = 500                  # requests a month that are kept for posting

POSTS = """query($org: OrganizationId!, $channels: [ChannelId!]) {
  posts(input: {organizationId: $org, filter: {channelIds: $channels, status: [sent]},
                sort: [{field: dueAt, direction: desc}]}, first: 100) {
    edges { node { id text channelId sentAt externalLink metricsUpdatedAt metrics { type value } } } } }"""


def _when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def row(node):
    """One Buffer post as the dashboard shows it."""
    m = {x["type"]: x["value"] for x in node.get("metrics") or []}
    updated, sent = _when(node.get("metricsUpdatedAt")), _when(node.get("sentAt"))
    # Buffer stamps a post when it is created. A stamp from before it went out is not a count.
    counted = bool("views" in m and updated and sent and updated > sent)
    n = lambda k: int(m.get(k) or 0) if counted else None
    return {"id": node["id"], "caption": (node.get("text") or "").strip().split("\n")[0][:80] or "(no caption)",
            "permalink": node.get("externalLink") or "", "timestamp": node.get("sentAt") or "",
            "counted": counted, "countedAt": node.get("metricsUpdatedAt") if counted else None,
            "views": n("views"), "likes": n("reactions"), "comments": n("comments"), "shares": n("shares")}


def fetch(accounts):
    """{account id: [rows]}, newest first."""
    import buffer_post
    tiktoks = [c for c in buffer_post.channels() if c["service"] == "tiktok"]
    mine = {a.id: buffer_post.channel_for(a, tiktoks) for a in accounts}
    out = {i: [] for i in mine}
    for org in {c["organization"] for c in mine.values()}:
        ids = {c["id"]: i for i, c in mine.items() if c["organization"] == org}
        for e in buffer_post._ask(POSTS, org=org, channels=list(ids))["posts"]["edges"]:
            out[ids[e["node"]["channelId"]]].append(row(e["node"]))
    return out


def save(acc, rows):
    """Keeps older posts that no longer fit in Buffer's one page."""
    f = ROOT / acc.out_dir / "tiktok_stats.json"
    try:
        old = json.loads(f.read_text(encoding="utf-8"))["media"]
    except (OSError, ValueError, KeyError):
        old = []
    have = {r["id"] for r in rows}
    media = rows + [r for r in old if r["id"] not in have]
    data = {"fetchedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "totalViews": sum(r["views"] or 0 for r in media), "media": media[:300]}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    return data


def _stamp(acc):
    return ROOT / acc.out_dir / "tiktok_stats_asked.txt"


def due(acc, left):
    """Is it time to ask about this channel again? A little under the hours, so an hourly run is not pushed to the next one."""
    hours = acc.tiktok_stats_hours if left is None or left >= KEEP else max(NORMAL, acc.tiktok_stats_hours)
    return not _stamp(acc).exists() or time.time() - _stamp(acc).stat().st_mtime >= hours * 3600 - 300


def main(now=False):
    import buffer_post
    from accounts import all_accounts
    accounts = [a for a in all_accounts() if a.buffer_tiktok]
    if not accounts:
        return
    accounts = [a for a in accounts if now or due(a, buffer_post.left())]
    if not accounts:
        print("TikTok counts are recent enough; Buffer was not asked")
        return
    # Before asking, so a Buffer that is down is not asked again every hour either.
    for a in accounts:
        _stamp(a).parent.mkdir(parents=True, exist_ok=True)
        _stamp(a).write_text(datetime.now().isoformat(timespec="seconds"))
    try:
        found = fetch(accounts)
    except Exception as e:
        # Never fatal: the dashboard keeps the last good numbers.
        print(f"TikTok stats failed (non-fatal): {e}")
        return
    for a in accounts:
        d = save(a, found[a.id])
        waiting = sum(not r["counted"] for r in d["media"])
        print(f"[{a.id}] TikTok stats: {d['totalViews']} views across {len(d['media'])} posts"
              + (f", {waiting} not counted yet" if waiting else ""))


if __name__ == "__main__":
    import env_file
    env_file.load()
    main(now="--now" in sys.argv)
