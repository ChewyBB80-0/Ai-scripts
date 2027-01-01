"""
buffer_post.py
TikTok through Buffer (buffer.com): an approved scheduling service with an
official API, so no logged-in browser and no TikTok app review of our own.

A channel uses it when accounts.json gives it "buffer_tiktok": the name of its
TikTok channel in Buffer. Needs BUFFER_API_KEY in .env, a key made with the
account, posts and assets permissions. The free plan holds three channels, each with ten
posts waiting at a time.

    python buffer_post.py channels                       what is connected in Buffer
    python buffer_post.py draft --account <id> <video>   upload it as a DRAFT; publishes nothing
    python buffer_post.py status --account <id>          how the last posts did
"""
import base64
import json
import os
import re
import time
from pathlib import Path

API, UPLOADS = "https://api.buffer.com", "https://uploads.buffer.com/uploads"
MAX_BYTES = 100 * 1024 * 1024      # the most one request can carry; our videos are about 30 MB
MAX_CAPTION = 2200                 # TikTok's limit for a video, in UTF-16 units


class BufferError(RuntimeError):
    pass


# A second Buffer account may hold the Instagram channels. Without its own key they are looked for in the first one.
KEYS = {"tiktok": "BUFFER_API_KEY", "instagram": "BUFFER_API_KEY_INSTAGRAM"}


def _headers(service="tiktok"):
    key = os.environ.get(KEYS[service]) or os.environ.get("BUFFER_API_KEY")
    if not key:
        raise BufferError("BUFFER_API_KEY is not set in .env")
    return {"Authorization": f"Bearer {key}"}


LEFT_FILE = Path(__file__).resolve().parent / "output" / "buffer_requests_left.txt"


def left():
    """Requests left this month when Buffer last answered, or None."""
    try:
        return int(LEFT_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _ask(query, service="tiktok", **variables):
    import requests
    r = requests.post(API, headers=_headers(service), json={"query": query, "variables": variables}, timeout=60)
    try:                                    # how many requests are left this month, so that reading numbers never uses up what posting needs
        if _headers(service) == _headers():
            LEFT_FILE.write_text(str(int(r.headers["x-ratelimit-remaining"])), encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        pass
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code != 200 or body.get("errors"):
        why = "; ".join(e.get("message", "?") for e in body.get("errors") or []) or r.text[:200]
        raise BufferError(f"Buffer answered {r.status_code}: {why}")
    return body["data"]


CHANNELS_FILE = Path(__file__).resolve().parent / "output" / "buffer_channels.json"
CHANNELS_FOR = 24 * 3600   # seconds. Looking the channels up costs 2 of the 2,000 requests a month that posting also needs


def channels(fresh=False):
    """Every connected channel: [{id, name, displayName, service, organization}]. Remembered for a day."""
    if not fresh:
        try:
            if time.time() - CHANNELS_FILE.stat().st_mtime < CHANNELS_FOR:
                return json.loads(CHANNELS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    out = []
    for org in _ask("query { account { organizations { id } } }")["account"]["organizations"]:
        found = _ask("query($org: OrganizationId!) { channels(input: {organizationId: $org}) { id name displayName service } }", org=org["id"])
        out += [c | {"organization": org["id"]} for c in found["channels"]]
    try:
        CHANNELS_FILE.parent.mkdir(parents=True, exist_ok=True)
        CHANNELS_FILE.write_text(json.dumps(out), encoding="utf-8")
    except OSError:
        pass
    return out


def channel_for(acc, connected=None):
    """The one TikTok channel this account names. Never a guess: the wrong one would publish on another channel."""
    want = acc.buffer_tiktok.lower().lstrip("@")
    named = lambda found: [c for c in found if c["service"] == "tiktok" and want in {str(c.get(k) or "").lower().lstrip("@") for k in ("name", "displayName")}]
    found = connected or channels()
    hits = named(found)
    if len(hits) != 1 and not connected:              # connected in Buffer since we last looked
        found = channels(fresh=True)
        hits = named(found)
    if len(hits) != 1:
        tiktoks = [c for c in found if c["service"] == "tiktok"]
        raise BufferError(f"{len(hits)} TikTok channels in Buffer are called '{acc.buffer_tiktok}'. Connected: {', '.join(str(c['name']) for c in tiktoks) or 'none'}")
    return hits[0]


def _upload(path, organization):
    import requests
    path = Path(path)
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise BufferError(f"{path.name} is {size // 1048576} MB; one upload can be 100 MB")
    b64 = lambda s: base64.b64encode(s.encode()).decode()
    with open(path, "rb") as f:
        r = requests.post(UPLOADS, data=f, timeout=600, headers=_headers() | {
            "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream", "Upload-Length": str(size),
            "Upload-Metadata": f"filename {b64(path.name)},organizationId {b64(organization)}"})
    if r.status_code != 201:
        raise BufferError(f"upload refused ({r.status_code}): {r.text[:200]}")
    asset = r.json()
    if asset.get("status") != "ready":
        raise BufferError(f"Buffer could not use the video: {asset.get('status')}")
    return asset["id"]


def fit(caption):
    """The caption for TikTok: without Instagram's own tag, and cut at a word if it is longer than allowed."""
    units = lambda s: len(s.encode("utf-16-le")) // 2
    caption = re.sub(r"#reels\b[ \t]*", "", caption, flags=re.I).strip()
    while units(caption) > MAX_CAPTION:
        caption = caption[:-1].rsplit(None, 1)[0]
    return caption


def _log_file(acc):
    return Path(acc.out_dir) / "buffer_posts.json"


def sent(acc):
    try:
        return json.loads(_log_file(acc).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _note(acc, row):
    p = _log_file(acc)
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = [r for r in sent(acc) if r["video"] != row["video"]] + [row]
    p.write_text(json.dumps(rows[-200:], indent=1, ensure_ascii=False), encoding="utf-8")


def post(acc, path, caption, draft=False):
    """Publish one video on the account's TikTok now, or only save it as a draft in Buffer. Returns Buffer's post id.

    The video is noted BEFORE Buffer is asked to publish it. If the answer is lost, it may or may not have gone out,
    and a missing video is better than the same one twice.
    """
    base = Path(path).stem
    if not draft and any(r["video"] == base for r in sent(acc)):
        raise BufferError(f"{base} was already sent to TikTok")
    ch = channel_for(acc)
    asset = _upload(path, ch["organization"])
    row = {"video": base, "id": None, "status": "asked", "when": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if not draft:
        _note(acc, row)
    out = _ask("""mutation($input: CreatePostInput!) { createPost(input: $input) {
        ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }""", input={
        "text": fit(caption), "channelId": ch["id"], "schedulingType": "automatic", "mode": "addToQueue" if draft else "shareNow", "saveToDraft": draft,
        "assets": [{"video": {"id": asset}}], "metadata": {"tiktok": {"isAiGenerated": True}}})["createPost"]
    if not out.get("post"):
        if not draft:
            _note(acc, row | {"status": "refused", "why": out.get("message")})
        raise BufferError(f"Buffer refused the post: {out.get('message')}")
    if not draft:
        _note(acc, row | {"id": out["post"]["id"], "status": out["post"]["status"]})
    return out["post"]["id"]


def check(acc, say):
    """Buffer publishes a little later, so look again at posts that were still on their way. say(text) is called for each that failed."""
    for r in sent(acc)[-10:]:
        if r.get("id") and r["status"] not in ("sent", "error"):
            p = _ask("query($id: PostId!) { post(input: {id: $id}) { status externalLink error { message } } }", id=r["id"])["post"]
            if p["status"] != r["status"]:
                _note(acc, r | {"status": p["status"], "link": p.get("externalLink")})
                if p["status"] == "error":
                    say(f"TikTok did not publish {r['video']}: {(p.get('error') or {}).get('message')}")


INBOX_FOR = 2 * 3600       # seconds. One look costs one request for all channels together, so about 360 of the 2,000 a month


def _inbox_file(service):
    return CHANNELS_FILE.with_name(f"buffer_inbox_{service}.json")


def inbox(service="tiktok"):
    """The newest comments on every connected channel of this kind, ours too: [{id, channel, at, user, text, status, own, parent, post, link}].
    Asked every two hours, and twice a day when few requests are left, because posting needs them more."""
    file = _inbox_file(service)
    try:
        wait = INBOX_FOR if (left() is None or left() >= 500) else 12 * 3600
        if time.time() - file.stat().st_mtime < wait:
            return json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    if _headers(service) == _headers():
        mine = [c for c in channels() if c["service"] == service]
    else:
        mine = [c | {"organization": o["id"]} for o in _ask("query { account { organizations { id } } }", service)["account"]["organizations"]
                for c in _ask("query($org: OrganizationId!) { channels(input: {organizationId: $org}) { id name displayName service } }", service, org=o["id"])["channels"]
                if c["service"] == service]
    rows, names = [], {c["id"]: c["name"] for c in mine}
    for org in sorted({c["organization"] for c in mine}):
        page = _ask("""query($org: OrganizationId!, $ids: [ChannelId!]!) {
            engagementInboxByChannelIds(input: {organizationId: $org, channelIds: $ids, engagementType: comment}, first: 100) {
              edges { node { ... on Comment { id text publishedAt status isOwnEngagement parentId postId publicUrl channelId author { username } } } } } }""",
                    service, org=org, ids=[c["id"] for c in mine if c["organization"] == org])["engagementInboxByChannelIds"]
        rows += [{"id": c["id"], "channel": names.get(c["channelId"]), "at": c.get("publishedAt") or "", "user": (c.get("author") or {}).get("username") or "viewer",
                  "text": c.get("text") or "", "status": c.get("status"), "own": bool(c.get("isOwnEngagement")), "parent": c.get("parentId"),
                  "post": c.get("postId"), "link": c.get("publicUrl")} for c in (e["node"] for e in page["edges"]) if c]
    try:
        file.write_text(json.dumps(rows), encoding="utf-8")
    except OSError:
        pass
    return rows


def reply(comment_id, text, service="tiktok"):
    """Answer one comment, as the channel it was left on."""
    out = _ask("""mutation($input: ReplyToEngagementInput!) { replyToEngagement(input: $input) {
        ... on ReplyToEngagementSuccess { engagement { id } } ... on MutationError { message } } }""", service,
               input={"engagementId": comment_id, "engagementType": "comment", "text": text})["replyToEngagement"]
    if not out.get("engagement"):
        raise BufferError(f"Buffer refused the reply: {out.get('message')}")


def comments(acc, base):
    """Viewers' comments on one of our TikToks: [(when, username, text)]. Empty if it never went to TikTok."""
    pid = next((r["id"] for r in sent(acc) if r["video"] == base and r.get("id")), None)
    if not pid:
        return []
    org, out, after = channel_for(acc)["organization"], [], None
    for _ in range(10):
        page = _ask("""query($org: OrganizationId!, $ids: [PostId!]!, $after: String) {
            engagementInboxByPostIds(input: {organizationId: $org, postIds: $ids, engagementType: comment}, first: 100, after: $after) {
              pageInfo { hasNextPage endCursor }
              edges { node { ... on Comment { id text publishedAt isOwnEngagement parentId author { username } } } } } }""",
                    org=org, ids=[pid], after=after)["engagementInboxByPostIds"]
        for c in (e["node"] for e in page["edges"]):
            if c and not c["isOwnEngagement"] and not c.get("parentId"):
                out.append((c.get("publishedAt") or "", (c.get("author") or {}).get("username") or c["id"], c.get("text") or ""))
        after = page["pageInfo"]["endCursor"]
        if not page["pageInfo"]["hasNextPage"]:
            break
    return out


if __name__ == "__main__":
    import argparse
    import env_file
    env_file.load()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("channels", "draft", "status"))
    ap.add_argument("video", nargs="?")
    ap.add_argument("--account")
    a = ap.parse_args()
    try:
        if a.what == "channels":
            for c in channels(fresh=True):
                print(f"{c['service']:10} {c['name']}  ({c.get('displayName') or ''})")
        else:
            from accounts import get_account
            account = get_account(a.account)
            if a.what == "draft":
                capf = Path(account.out_dir) / f"{Path(a.video).stem}_caption.txt"
                print("Draft saved in Buffer, nothing was published:", post(account, a.video, capf.read_text(encoding="utf-8") if capf.exists() else "", draft=True))
            else:
                check(account, print)
                for r in sent(account)[-10:]:
                    print(r["when"], r["status"], r["video"], r.get("link") or r.get("why") or "")
    except BufferError as e:
        raise SystemExit(str(e))
