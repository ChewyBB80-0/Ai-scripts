"""
comment_replies.py
Auto comment-reply engine. For each account, reads NEW top-level comments on
its YouTube videos and Instagram Reels and posts a short, on-brand, engagement-
driving reply. Replying to viewers is a strong ranking + community signal
(more comments -> more reach, and it converts casual viewers into followers).

SAFETY:
- OFF by default (config.ENABLE_COMMENT_REPLIES). Runs as a no-op until enabled.
- --dry-run previews every reply and posts NOTHING (use this first).
- Rate-limited per run (config.COMMENT_REPLY_LIMIT_PER_RUN) to avoid spam flags.
- Never replies to its own comments, never double-replies (tracks replied ids),
  only top-level comments on THIS channel's own videos, and skips spam/hostile
  comments (the reply model returns SKIP for anything not worth engaging).

REQUIREMENTS (do these before flipping ENABLE_COMMENT_REPLIES on):
- YouTube: token must have the youtube.force-ssl scope. It was added to
  youtube_upload.SCOPES -- re-auth once: `python add_channel.py <account_id>`.
- Instagram: the token needs the instagram_manage_comments permission.

Usage:
    python comment_replies.py --dry-run     # preview, post nothing
    python comment_replies.py --live        # actually post replies
"""

import csv
import json
import time
from pathlib import Path

import requests

import config
from accounts import Account, load_accounts

IG_GRAPH = "https://graph.instagram.com/v21.0"


# ---- replied-id tracking (per account, so we never reply twice) -------------
def _state_path(acc: Account) -> Path:
    return Path(acc.out_dir) / "replied_comments.json"


def _load_replied(acc: Account) -> set:
    p = _state_path(acc)
    if p.exists():
        try:
            return set(json.loads(p.read_text()))
        except Exception:
            return set()
    return set()


def _save_replied(acc: Account, ids: set):
    p = _state_path(acc)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(sorted(ids)))


# ---- every comment we have seen, for the dashboard ---------------------------
def _seen_path(acc: Account) -> Path:
    return Path(acc.out_dir) / "comments.json"


def _load_seen(acc: Account) -> dict:
    try:
        return json.loads(_seen_path(acc).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _see(seen: dict, cid: str, platform: str, user: str, text: str, at: str, video: str = "", link: str = "", reply: str = "", state: str = "") -> None:
    """Add a viewer's comment, or what became of it. An answer that is already there stays."""
    old = seen.get(cid) or {}
    seen[cid] = {"platform": platform, "user": str(user).lstrip("@"), "text": text, "at": at or old.get("at", ""), "video": video or old.get("video", ""),
                 "link": link or old.get("link", ""), "reply": reply or old.get("reply", ""), "state": state or old.get("state", "")}


def _save_seen(acc: Account, seen: dict, keep: int = 300) -> None:
    newest = sorted(seen.items(), key=lambda kv: kv[1].get("at", ""), reverse=True)[:keep]
    _seen_path(acc).write_text(json.dumps(dict(newest), ensure_ascii=False), encoding="utf-8")


def _titles(acc: Account) -> dict:
    try:
        return {v.get("videoId") or v.get("id"): v.get("title", "") for v in json.loads((Path(acc.out_dir) / "channel_stats.json").read_text(encoding="utf-8"))["videos"]}
    except (OSError, ValueError, KeyError):
        return {}


def _video_context(acc: Account) -> str:
    """What this channel's videos ARE, for the reply prompt."""
    tags = getattr(acc, "yt_tags", []) or []
    tag_text = " ".join(tags).lower()
    is_pet = any(t in tag_text for t in ["dog", "pet", "cat", "puppy"])
    if getattr(acc, "content_type", "story") == "dialogue":
        if is_pet:
            return "one of our short pet/dog care videos"
        return "one of our short car-maintenance tip videos"
    return "one of our short story videos"


def _town_story(acc: Account, video_id: str = "", caption: str = "", stem: str = "") -> dict | None:
    """The In This Town episode a comment is on: {title, spoken, vote}. Without it the reply writer knew only
    its character's rusty car, so every reply was about the car. None if it can't be found, never an error."""
    try:
        from town import series
        if video_id:
            with open(acc.post_log, encoding="utf-8") as f:
                stem = next((r[1] for r in csv.reader(f) if len(r) > 3 and r[2] == video_id), "")
        elif caption.strip():
            first = caption.strip().splitlines()[0].strip()
            for c in Path(acc.out_dir).glob("town_*_caption.txt"):
                if (c.read_text(encoding="utf-8").strip().splitlines() or [""])[0].strip() == first:
                    stem = c.name[:-len("_caption.txt")]
        for lane in series.LANES if stem else ():
            state = series.load(acc, lane)
            for ep in [state["current"] or {}, *state["history"]]:
                if ep.get("slug") and "town_" + ep["slug"] == stem:
                    return ep
    except Exception as e:
        print(f"[{acc.id}] replying without the story: {type(e).__name__}: {e}")
    return None


def _town_context(story: dict | None, comment: str) -> str:
    """The episode, its vote, and what this comment voted for."""
    if not story:
        return "one of our short comedy cartoons about a town with one odd rule"
    vote = story.get("vote") or {}
    out = f"{story.get('title', '')}\nWhat happens in it: {story.get('spoken', '')}"
    if vote.get("a") and vote.get("b"):
        from town import series
        out += f"\nViewers vote on what you do next: A) {vote['a']}  B) {vote['b']}"
        pick = series.parse_vote(comment, (vote["a"], vote["b"]))
        if pick:
            out += f"\nThis comment is a vote for: {vote[pick]}"
    return out


def _preview(platform: str, author: str, text: str, reply: str, acc=None) -> None:
    """Show the WHOLE comment. It used to truncate to 45 characters, and at that
    length a mechanic's detailed rebuttal of the video's advice was
    indistinguishable from a compliment -- which is exactly the case a human
    needs to catch before enabling this. A preview you cannot judge from is
    worse than no preview, because it looks like due diligence."""
    acc_name = getattr(acc, "id", "?") if acc else "?"
    print(f"[{platform} dry-run] [{acc_name}] {author.lstrip('@')}")
    print(f"    COMMENT: {text.strip()}")
    print(f"    REPLY  : {reply}")
    print()


# ---- reply generation -------------------------------------------------------
def _reply_prompt(comment_text: str, context: str, author: str,
                  acc: Account | None = None) -> str:
    """The SKIP rules below are the whole safety of this module, and both were
    written after a dry run got both of its two real comments wrong.
    """
    extra = ""
    # The persona follows the channel. This said "a Reddit-story video channel"
    # for every account, which is the wrong voice on a car-advice channel.
    if acc is not None and getattr(acc, "content_type", "story") == "dialogue":
        tags = getattr(acc, "yt_tags", []) or []
        tag_text = " ".join(tags).lower()
        is_pet = any(t in tag_text for t in ["dog", "pet", "cat", "puppy"])
        if is_pet:
            who = f"the voice of {acc.name}, a pet and dog care channel"
        else:
            who = (f"the voice of {acc.name}, a car-maintenance channel that tells "
                   "people what shops overcharge for")
    elif getattr(acc, "content_type", "story") == "town":
        who = ("the narrator of In This Town, a silly cartoon series about a town with one odd rule: a tired guy "
               "with terrible luck. Chad is your rival, and Granny and the pigeon cause trouble")
        extra = """
- React to what this person actually wrote, using something from this episode. For a vote, react to the thing
  they picked, not to the letter.
- Leave out your car and being broke unless the comment is about them.
- Never say which side is winning or what will happen."""
    else:
        who = "the friendly voice of a short-story video channel"
    made = "computer-made"
    if acc is not None and getattr(acc, "id", "") == "bonus_mammoth":      # clips of real shows, and our own stories since 2027-01-02
        made = "a mix: the block-style cartoons are computer-made, the anime clips are only picked and edited by a computer"
    author = str(author).lstrip("@")          # the handle already carries its own @
    return f"""You are {who}, replying to a viewer's comment.
Video context: "{context}"
Comment from @{author}: "{comment_text}"

Write a SHORT reply (one sentence, under 120 characters) that is warm and human and invites more
engagement -- react to their take, thank them, or ask a light follow-up question. Casual creator
voice, at most one emoji. NEVER argue or get defensive.{extra}
- If they ask about the voice or how the videos are made, say plainly that it's {made}. If they ask who or what
  is replying, say it's an AI. Never claim to be a real person or that the voice is yours.

Reply with exactly SKIP -- no other text -- if ANY of these apply:
- Spam, an ad, or nothing worth engaging with.
- The comment is hostile, insulting, mocking, or abusive, toward the channel or
  anyone else. This includes a bare insult with no other content. Do NOT reply
  playfully to an insult: a reply raises its visibility and invites more.
- When a comment disputes or corrects the video's facts, do NOT skip it. Answer
  it non-defensively: acknowledge the viewer's perspective, say you'll double-check
  it, or ask for specifics. Never claim they are right or wrong, and never argue.
Output ONLY the reply text (or SKIP) -- no quotes, no other text."""


def _generate_reply(comment_text: str, context: str, author: str,
                    acc: Account | None = None) -> str | None:
    """A short, warm, engagement-driving reply -- or None to skip."""
    import anthropic
    prompt = _reply_prompt(comment_text, context, author, acc)
    r = anthropic.Anthropic().messages.create(
        model="claude-sonnet-5", max_tokens=80,
        thinking={"type": "disabled"},
        messages=[{"role": "user", "content": prompt}],
    )
    txt = next(b.text for b in r.content if b.type == "text").strip().strip('"')
    if len(txt) < 2 or txt.upper().startswith("SKIP"):
        return None
    return txt[:180]


# ---- YouTube ----------------------------------------------------------------
def reply_youtube(acc: Account, limit: int, dry_run: bool) -> int:
    if not acc.yt_enabled:
        return 0
    from youtube_upload import get_authenticated_service
    yt = get_authenticated_service(acc.yt_token)
    me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    replied, seen, titles = _load_replied(acc), _load_seen(acc), _titles(acc)
    posted = 0
    req = yt.commentThreads().list(
        part="snippet,replies", allThreadsRelatedToChannelId=me,
        maxResults=50, order="time", textFormat="plainText")
    try:
        while req and posted < limit:
            resp = req.execute()
            for item in resp.get("items", []):
                if posted >= limit:
                    break
                # only comments ON this channel's own videos
                if item["snippet"].get("channelId") != me:
                    continue
                top = item["snippet"]["topLevelComment"]
                cid = top["id"]
                snip = top["snippet"]
                if snip.get("authorChannelId", {}).get("value") == me:
                    replied.add(cid)  # our own comment
                    continue
                text = snip.get("textOriginal", "")
                author = snip.get("authorDisplayName", "viewer")
                ours = next((r["snippet"].get("textOriginal", "") for r in (item.get("replies") or {}).get("comments", [])
                             if r["snippet"].get("authorChannelId", {}).get("value") == me), "")
                vid = snip.get("videoId", "")
                see = lambda reply="", state="": _see(seen, cid, "YouTube", author, text, snip.get("publishedAt", ""), titles.get(vid, ""),
                                                      f"https://www.youtube.com/watch?v={vid}&lc={cid}", reply, state)
                see(ours, "replied" if ours else "skipped" if cid in replied else "")
                if cid in replied:
                    continue
                context = _video_context(acc)
                if getattr(acc, "content_type", "story") == "town":
                    context = _town_context(_town_story(acc, video_id=snip.get("videoId", "")), text)
                reply = _generate_reply(text, context, author, acc)
                if not reply:
                    print(f"[YT] skipped @{author}")
                    if not dry_run:
                        replied.add(cid)  # or it is sent to the paid model again every hour
                        see(state="skipped")
                    continue
                if dry_run:
                    _preview("YT", author, text, reply, acc)
                else:
                    yt.comments().insert(part="snippet", body={
                        "snippet": {"parentId": item["id"], "textOriginal": reply}
                    }).execute()
                    print(f"[YT] replied to @{author}")
                    replied.add(cid)
                    see(reply, "replied")
                posted += 1
                time.sleep(1)
            req = yt.commentThreads().list_next(req, resp)
    finally:
        _save_replied(acc, replied)
        if not dry_run:
            _save_seen(acc, seen)
    return posted


# ---- TikTok, through Buffer ---------------------------------------------------
def reply_tiktok(acc: Account, limit: int, dry_run: bool) -> int:
    want = (getattr(acc, "buffer_tiktok", "") or "").lower().lstrip("@")
    if not want:
        return 0
    import buffer_post
    rows = [r for r in buffer_post.inbox("tiktok") if str(r["channel"]).lower().lstrip("@") == want]
    stems = {r["id"]: r["video"] for r in buffer_post.sent(acc) if r.get("id")}
    replied, seen, posted = _load_replied(acc), _load_seen(acc), 0
    try:
        for r in rows:
            if r["own"] or r["parent"] or not r["text"].strip():
                continue
            cid, stem = "tt:" + r["id"], stems.get(r["post"], "")
            story = _town_story(acc, stem=stem) if getattr(acc, "content_type", "story") == "town" else None
            see = lambda reply="", state="": _see(seen, cid, "TikTok", r["user"], r["text"], r["at"], (story or {}).get("title") or stem.replace("_", " "), r["link"] or "", reply, state)
            see(state="replied" if r["status"] in ("replied", "replying") else "")
            if posted >= limit or cid in replied or r["status"] != "unreplied":
                continue
            context = _town_context(story, r["text"]) if getattr(acc, "content_type", "story") == "town" else _video_context(acc)
            reply = _generate_reply(r["text"], context, r["user"], acc)
            if not reply:
                print(f"[TT] skipped @{r['user']}")
                if not dry_run:
                    replied.add(cid)
                    see(state="skipped")
                continue
            if dry_run:
                _preview("TT", r["user"], r["text"], reply, acc)
            else:
                replied.add(cid)              # before it is sent: if the answer is lost, no reply is better than the same one twice
                buffer_post.reply(r["id"], reply)
                print(f"[TT] replied to @{r['user']}")
                see(reply, "replied")
            posted += 1
            time.sleep(1)
    finally:
        if not dry_run:
            _save_replied(acc, replied)
            _save_seen(acc, seen)
    return posted


# ---- Instagram --------------------------------------------------------------
def reply_instagram(acc: Account, limit: int, dry_run: bool) -> int:
    ig_user, token = acc.ig_user_id, acc.ig_token
    if not (ig_user and token):
        return 0
    replied, seen = _load_replied(acc), _load_seen(acc)
    posted = 0
    media = requests.get(f"{IG_GRAPH}/{ig_user}/media",
                         params={"fields": "id,caption,permalink", "limit": 25,
                                 "access_token": token}, timeout=30).json()
    try:
        for m in media.get("data", []):
            if posted >= limit:
                break
            cres = requests.get(f"{IG_GRAPH}/{m['id']}/comments",
                                params={"fields": "id,text,username,from,timestamp",
                                        "access_token": token}, timeout=30).json()
            for c in cres.get("data", []):
                if posted >= limit:
                    break
                cid = c["id"]
                if c.get("from", {}).get("id") == ig_user:
                    replied.add(cid)  # our own comment
                    continue
                text = c.get("text", "")
                author = c.get("username", "viewer")
                see = lambda reply="", state="": _see(seen, cid, "Instagram", author, text, c.get("timestamp", ""), (m.get("caption") or "").split("\n")[0][:90],
                                                      m.get("permalink", ""), reply, state)
                see()
                if cid in replied:
                    continue
                context = (m.get("caption") or "")[:60]
                if getattr(acc, "content_type", "story") == "town":
                    context = _town_context(_town_story(acc, caption=m.get("caption") or ""), text)
                reply = _generate_reply(text, context, author, acc)
                if not reply:
                    print(f"[IG] skipped @{author}")
                    if not dry_run:
                        replied.add(cid)  # or it is sent to the paid model again every hour
                        see(state="skipped")
                    continue
                if dry_run:
                    _preview("IG", author, text, reply, acc)
                else:
                    rr = requests.post(f"{IG_GRAPH}/{cid}/replies",
                                       data={"message": reply, "access_token": token},
                                       timeout=30)
                    if rr.ok:
                        print(f"[IG] replied to @{author}")
                        replied.add(cid)
                        see(reply, "replied")
                    else:
                        print(f"[IG] reply failed ({rr.status_code}): {rr.text[:120]}")
                posted += 1
                time.sleep(1)
    finally:
        _save_replied(acc, replied)
        if not dry_run:
            _save_seen(acc, seen)
    return posted


# ---- runner -----------------------------------------------------------------
def run(dry_run: bool = False, limit: int | None = None) -> dict:
    limit = limit or config.COMMENT_REPLY_LIMIT_PER_RUN
    totals = {}
    for acc in load_accounts():
        for platform, fn in (("YouTube", reply_youtube), ("TikTok", reply_tiktok), ("Instagram", reply_instagram)):
            try:
                n = fn(acc, limit, dry_run)
                totals[f"{acc.id}/{platform}"] = n
                print(f"[{acc.id}] {platform}: {n} "
                      f"{'preview(s)' if dry_run else 'repl' + ('y' if n == 1 else 'ies')}")
            except Exception as e:
                print(f"[{acc.id}] {platform} comment replies failed: {e}")
    return totals


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="preview replies, post nothing")
    ap.add_argument("--live", action="store_true", help="actually post replies")
    ap.add_argument("--limit", type=int, help="override per-platform reply cap")
    a = ap.parse_args()
    if a.dry_run:
        run(dry_run=True, limit=a.limit)
    elif a.live or config.ENABLE_COMMENT_REPLIES:
        run(dry_run=False, limit=a.limit)
    else:
        print("Comment replies are OFF (config.ENABLE_COMMENT_REPLIES=False). "
              "Preview with --dry-run, post with --live, or enable in config.")
