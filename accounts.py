"""
accounts.py
Multi-account registry. Each entry in accounts.json is one channel identity
(its own YouTube OAuth token, IG creds, niche/genres, branding, cadence).
The original ParkourFlux setup is the built-in default, so a missing
accounts.json changes nothing.

To add a channel: append an entry to accounts.json, run
`python add_channel.py <id>` once to do the YouTube OAuth sign-in for it,
and set its IG env vars (IG_USER_ID_<ID>, IG_ACCESS_TOKEN_<ID>) if it
cross-posts. The bot picks it up on the next hourly run.
"""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
REGISTRY = ROOT / "accounts.json"

GENRES = ("aitah", "confession", "revenge", "creepy")


@dataclass
class Account:
    id: str = "duke_biscuit"
    name: str = "ParkourFlux AI"
    enabled: bool = True
    handle: str = "@ParkourFlux"
    genres: tuple = GENRES              # niche filter for story generation
    yt_token: str = "token.json"        # per-account OAuth token file
    footage_dir: str = "footage"
    logo: str = "branding/logo.png"
    daily_target: int = 1
    # Per-account YouTube upload ceiling. 0 = inherit the installation-wide
    # config.YOUTUBE_DAILY_UPLOAD_LIMIT, which is what the two owned channels
    # (carveteran, duke_biscuit) do. Set a number here only for a channel that
    # must run on its own budget -- the counter behind the gate is already
    # per-account (bot.py rebinds POST_LOG to this account's post_log.csv), so
    # one channel spending its allowance cannot starve another.
    yt_daily_upload_limit: int = 0
    # Minimum hours between posts on this channel. 0 = derive it from
    # daily_target, which is almost always what you want.
    #
    # Without a gap the only rule is "have we hit today's target", so the second
    # post goes out on the very next hourly run -- both of ParkourFlux's landed
    # around 03:05 and 04:02, an hour apart and overnight. Two posts that close
    # compete with each other for the same audience and waste the second slot.
    min_gap_hours: float = 0
    ig_enabled: bool = True
    # False = this channel has no YouTube yet. Without it, anything that opens
    # the YouTube client tries a browser sign-in, which hangs a headless box.
    yt_enabled: bool = True
    # Which channel the TikTok developer app belongs to. Exactly one
    # account should have this: the app's name, website, icon and redirect
    # URI are all tied to a single channel, so "connected to TikTok" is a
    # property of that channel, not of the installation. Repointed from
    # duke_biscuit to carveteran on 2026-08-19; approval is still pending,
    # so this says which channel OWNS the integration, not that it works.
    tiktok: bool = False
    # Name of this channel's TikTok in Buffer. Set = every video also goes to
    # TikTok through buffer_post.py, without the Approve tap. Empty = it does not.
    buffer_tiktok: str = ""
    tiktok_stats_hours: float = 6    # how often Buffer is asked for this channel's TikTok numbers (each time is 1 of its 2,000 requests a month)
    # When true, this channel takes its video topics from the
    # human-approved trend queue (output/trend_queue.json,  staged by
    # trend_spotter.py) instead of the generic topic flow. The flag
    # lives in accounts.json; _from_dict only sets keys the dataclass
    # already declares, so the field belongs here.
    trend_enabled: bool = False
    # A try-out for a story channel, over by itself after "until" (that day included): {"until": "2027-01-07",
    # "genres": {"revenge": 0.6, ...} = how often each kind, "seconds": [25, 30] = lengths to ask for}. Empty = as usual.
    story_test: dict = field(default_factory=dict)
    # What this channel makes. bot.py's whole pipeline is Reddit-style narrated
    # STORIES; the car channel is two-voice dialogue from dialogue_video.py and
    # shares nothing but the assembler. Running the story path against it once
    # produced a Reddit revenge story on a car-advice channel, and nothing
    # errored -- enabled:false was all that stood in the way. run_once() checks
    # this now, so the mistake is refused rather than remembered.
    content_type: str = "story"
    # Cast + prompt content for a "dialogue" channel. When set, must be
    # complete -- dialogue_video and bot.py read every one of these keys with
    # no fallback of their own:
    #   vet, rookie   -- {name, voice, rate, pitch, faces, default_face, bio,
    #                     face_hints} for each of the two speaker roles. VET
    #                     is the authority (fixed screen-left), ROOKIE the
    #                     questioner (fixed screen-right) -- see _speakers().
    #   about              -- what the channel covers, dropped into the script
    #                         prompt's opening sentence ("... a video about {about}").
    #   default_topic_hint -- fallback TOPIC instruction when no topic is forced.
    #   safety_rail         -- the one paragraph of the prompt that outranks
    #                          the format; never skip writing one.
    #   end_cta_line   -- VET's spoken closing subscribe ask.
    #   follow_line    -- one line naming the cast, used in the Instagram
    #                     caption's follow-ask (bot.py's _dialogue_caption).
    #   stem_prefix    -- filename prefix for this channel's episodes, e.g.
    #                     "car_" -- keeps two dialogue channels' stems from
    #                     ever colliding.
    # Empty for every dialogue account except the ones given their own --
    # dialogue_video.cast_for() falls back to carveteran's original hardcoded
    # cast (_CARVETERAN_CAST) when this is empty, so an account that predates
    # this field keeps rendering exactly as it always did.
    dialogue_cast: dict = field(default_factory=dict)
    # Publishing metadata. The defaults are the story channel's, which is what
    # these were hardcoded to before a second channel existed -- posting car
    # advice with them would have labelled it Minecraft parkour short fiction,
    # which is wrong on YouTube's side AND tells the algorithm the wrong
    # audience. Any account that is not telling stories must override them.
    yt_tags: tuple = ("shorts", "story", "storytime", "short fiction",
                      "original story", "minecraft", "parkour")
    yt_hashtags: str = "#shorts #storytime #shortstory #fiction #fyp"
    ig_hashtags: str = "#reels #fyp #storytime"
    # Store promo appended to the caption / description. Per-platform because
    # the two discount codes exist to tell which surface actually converts —
    # sharing one code across both would throw that away, and attribution is
    # the only reason to run a code at all on this volume. Empty by default:
    # a channel with nothing to sell should not be asking.
    promo_ig: str = ""
    promo_yt: str = ""
    # Preferred posting hours, in the BOX'S LOCAL TIME (ET on the playbox) --
    # deliberately not Pacific. The Pacific quota day is a YouTube accounting
    # detail; this is about when the audience is awake, so it follows the clock
    # a human reads. post_before_hour is exclusive, and a window may wrap
    # midnight (22 -> 4). Leave both at 0 for "any hour", which is the old
    # behaviour exactly.
    post_after_hour: int = 0
    post_before_hour: int = 0
    # data files (namespaced per account; default = legacy paths)
    post_log: str = "output/post_log.csv"
    queue_file: str = "output/post_queue/queue.json"
    out_dir: str = "output"

    # The shared IG_USER_ID / IG_ACCESS_TOKEN belong to the ORIGINAL account and
    # are only a valid fallback for it. Falling back for any other account hands
    # that channel someone else's credentials, and it fails silently: the post
    # succeeds, just on the wrong profile. Checked 2026-08-08 with carveteran
    # half-configured -- acc.ig_user_id returned ParkourFlux's id, and only
    # ig_enabled=False stood between that and car content on the parkour account.
    #
    # So: fall back for the default account, return nothing for the rest. A
    # missing credential then reads as "not configured" (the IG block in
    # _post_video is guarded on acc.ig_token) instead of "configured wrong".
    _DEFAULT_ID = "duke_biscuit"

    @property
    def ig_user_id(self):
        own = os.environ.get(f"IG_USER_ID_{self.id.upper()}")
        if own or self.id != self._DEFAULT_ID:
            return own
        return os.environ.get("IG_USER_ID")

    @property
    def ig_token(self):
        # A refreshed token in output/ig_tokens.json wins over the hand-pasted
        # one in .env -- see ig_token.py for why refreshes are kept out of .env.
        # Imported lazily and defensively: a missing or broken store must fall
        # back to .env rather than take posting down with it.
        try:
            import ig_token
            t = ig_token.current(self.id, self._DEFAULT_ID)
            if t:
                return t
        except Exception:
            pass
        own = os.environ.get(f"IG_ACCESS_TOKEN_{self.id.upper()}")
        if own or self.id != self._DEFAULT_ID:
            return own
        return os.environ.get("IG_ACCESS_TOKEN")


def _from_dict(d: dict) -> Account:
    a = Account()
    for k, v in d.items():
        if hasattr(a, k) and not isinstance(getattr(Account, k, None), property):
            setattr(a, k, tuple(v) if k == "genres" else v)
    # non-default accounts get namespaced data files automatically
    if a.id != "duke_biscuit" and "post_log" not in d:
        a.out_dir = f"output/accounts/{a.id}"
        a.post_log = f"{a.out_dir}/post_log.csv"
        a.queue_file = f"{a.out_dir}/post_queue/queue.json"
    return a


def load_accounts() -> list[Account]:
    """All enabled accounts; defaults to the original single account."""
    if not REGISTRY.exists():
        return [Account()]
    entries = json.loads(REGISTRY.read_text())
    accs = [_from_dict(e) for e in entries]
    return [a for a in accs if a.enabled] or [Account()]


def all_accounts() -> list[Account]:
    """Every configured account, including disabled ones."""
    if not REGISTRY.exists():
        return [Account()]
    return [_from_dict(e) for e in json.loads(REGISTRY.read_text())]


def get_account(acc_id: str) -> Account:
    """Look up one account BY ID, enabled or not.

    Deliberately not filtered by `enabled`: a new channel has to be
    authorised (add_channel.py) and configured before it's safe to switch on,
    so an explicit lookup must be able to see a disabled entry. The posting
    loop uses load_accounts(), which stays filtered.
    """
    for a in all_accounts():
        if a.id == acc_id:
            return a
    raise KeyError(f"no account '{acc_id}' in accounts.json")


def paths(acc: Account) -> dict:
    """Every file that belongs to ONE account, resolved.

    The single-channel assumption kept coming back -- the dashboard, the ops
    bot's stats, its fast reply, the daily report and the health check each
    hardcoded output/post_log.csv or output/channel_stats.json, which are the
    FIRST account's files. Each was fixed separately and the next module made
    the same mistake, because nothing owned the answer.

    This owns it. A module that wants an account's data asks here and cannot
    accidentally read someone else's.
    """
    d = ROOT / acc.out_dir
    return {
        "out_dir": d,
        "post_log": ROOT / acc.post_log,
        "queue": ROOT / acc.queue_file,
        "channel_stats": d / "channel_stats.json",
        "ig_stats": d / "ig_stats.json",
        "yt_token": ROOT / acc.yt_token,
    }


def expected_gap_hours(acc: Account) -> float:
    """How long between posts this channel should normally go.

    Derived, not a constant. health_check used a single STALE_HOURS = 14 for
    the whole operation; the moment ParkourFlux moved to 1/day that fired a
    false 'no post in 17h' alarm every single day -- an alert that is wrong
    daily is worse than none, because it trains you to ignore the channel it
    arrives on.
    """
    t = max(1, int(acc.daily_target or 1))
    return 24.0 / t


def post_window(acc: Account) -> tuple[int, int] | None:
    """(after, before) in local hours, or None when the channel has no window."""
    a = int(getattr(acc, "post_after_hour", 0) or 0)
    b = int(getattr(acc, "post_before_hour", 0) or 0)
    return None if a == b else (a % 24, b % 24)


def window_hours(acc: Account) -> float:
    """Width of the posting window in hours (24 when unset)."""
    w = post_window(acc)
    if not w:
        return 24.0
    a, b = w
    return float(b - a) if b > a else float(24 - a + b)


def in_window(acc: Account, now=None) -> bool:
    w = post_window(acc)
    if not w:
        return True
    a, b = w
    h = (now or datetime.now().astimezone()).hour
    return a <= h < b if a < b else (h >= a or h < b)


def hours_until_window(acc: Account, now=None) -> float:
    """Hours until this channel's window opens; 0 if it is open now."""
    w = post_window(acc)
    if not w:
        return 0.0
    now = now or datetime.now().astimezone()
    if in_window(acc, now):
        return 0.0
    nxt = now.replace(hour=w[0], minute=0, second=0, microsecond=0)
    if nxt <= now:
        nxt += timedelta(days=1)
    return (nxt - now).total_seconds() / 3600


def post_gap_hours(acc: Account) -> float:
    """How long this channel must wait between posts.

    Derived from daily_target unless set explicitly. 20 rather than 24 leaves
    slack: the pipeline only wakes hourly, and a gap of exactly 24/target drifts
    later every day until a post falls off the end of the quota day entirely.
    """
    if acc.min_gap_hours:
        return float(acc.min_gap_hours)
    # With a window, spread across the WINDOW, not the day. Keeping 20/target
    # here would push post 2 of a 12:00-21:00 channel to 22:00 -- outside its
    # own window, so it would wait for the next opening and the channel would
    # quietly drop to one post a day.
    w = window_hours(acc)
    if w < 24 and acc.daily_target and acc.daily_target > 1:
        return w / acc.daily_target
    if acc.daily_target and acc.daily_target > 1:
        return 20.0 / acc.daily_target
    return 0.0


def footage_root(acc: Account) -> Path:
    """The ONE folder this account draws from. Nothing outside it is reachable.

    This is the whole of the channel-separation story, in one place. It used to
    be spread across resolve_footage, background_variants and a _has_own_footage
    guard in pick_background_set, each re-deriving the rule slightly differently
    -- which is how the car channel's clips ended up in the story channel's
    rotation when a folder was renamed.

    Most specific first:
      1. footage/<id>/     -- this account's own tree. Give every channel one and
                              the shared pool stops being reachable by anybody,
                              which turns cross-channel leakage from opt-OUT (any
                              new folder joins every channel's rotation until
                              something excludes it) into opt-IN.
      2. acc.footage_dir   -- an explicit custom dir.
      3. footage/          -- the shared pool. Only reached by accounts that have
                              neither of the above.
    """
    own = ROOT / "footage" / acc.id
    if own.is_dir():
        return own
    if acc.footage_dir:
        custom = ROOT / acc.footage_dir
        if custom.is_dir():
            return custom
    return ROOT / "footage"


def resolve_footage(acc: Account) -> list[Path]:
    """Every clip this account may use, flat.

    Clips loose in its root, else everything across its themed subfolders. Only
    an account still on the shared pool falls through to the partitioning below,
    which hands each account a distinct slice so two channels don't render over
    the same backgrounds (near-duplicate videos across your own channels tank
    reach). Partitioning needs a pool of at least 2x the account count, so each
    account still gets some variety; below that everyone shares the whole pool.

    The assembler already cuts a fresh random montage per video, so within an
    account each new story/series is visually different for free. Returns [] when
    no clips are found (the caller skips the run).
    """
    root = footage_root(acc)
    clips = sorted(root.glob("*.mp4"))
    if clips:
        return clips
    variants = background_variants(acc)
    if variants:
        return sorted(c for d in variants for c in d.glob("*.mp4"))
    if root.resolve() != (ROOT / "footage").resolve():
        return []                       # its own tree is empty; do NOT fall back
    pool = sorted((ROOT / "footage").glob("*.mp4"))
    if not pool:
        return []
    ids = [a.id for a in load_accounts()]
    if len(ids) > 1 and acc.id in ids and len(pool) >= 2 * len(ids):
        i = ids.index(acc.id)
        slice_ = [c for n, c in enumerate(pool) if n % len(ids) == i]
        if slice_:
            return slice_
    return pool


# Legacy literal. Kept only so an old checkout that still has footage/gta/ stays
# excluded; live exclusions are DERIVED below, not listed here.
_NOT_A_VARIANT = {"gta"}


def _foreign_footage_dirs(acc: Account) -> set[str]:
    """Folder names under footage/ that belong to a DIFFERENT account.

    This used to be the hardcoded literal {"gta"}, and that was a trap: renaming
    footage/gta -> footage/driving silently handed the car channel's clips to
    the story channel, because the literal still named a folder that no longer
    existed. Two Reddit stories went out over GTA footage on a Minecraft parkour
    channel before anyone noticed -- nothing errored, the videos just rendered
    with the wrong world in them.

    Deriving it from accounts.json means adding a channel with its own
    footage_dir excludes that folder from every other channel automatically, and
    renaming a folder can never reopen the hole.
    """
    out = set()
    for a in all_accounts():                    # disabled accounts count too:
        if a.id == acc.id or not a.footage_dir:  # carveteran is disabled and its
            continue                             # footage still must not leak
        d = (ROOT / a.footage_dir).resolve()
        if d != (ROOT / "footage").resolve() and d.parent == (ROOT / "footage").resolve():
            out.add(d.name)
    return out


def background_variants(acc: Account) -> list[Path]:
    """Themed background folders under footage/ that this account can draw from.

    Drop each background source in its own folder -- footage/parkour_neon/,
    footage/parkour_dropper/ -- and each video uses ONE of them. That gives a
    consistent look WITHIN a video and a different look BETWEEN videos, which
    is what you want; a montage that cuts between two different worlds
    mid-story reads as a mistake.

    Sets live inside the account's own footage_root, so an account with its own
    tree cannot see anything outside it and needs no exclusions at all. The
    exclusions below therefore only apply to an account still sharing footage/:
    another account's footage_dir, anything named for an account, and anything
    starting with "_" -- the underscore marks a folder that is staged or
    quarantined rather than ready to publish. footage/_unusable/ holds a clip
    with a Twitch logo burned into it, and without that rule it was in the draw.
    """
    root = footage_root(acc)
    if not root.is_dir():
        return []
    shared = root.resolve() == (ROOT / "footage").resolve()
    blocked = (_NOT_A_VARIANT | _foreign_footage_dirs(acc)
               | {a.id for a in all_accounts()}) if shared else set()
    out = []
    for d in sorted(root.iterdir()):
        if (d.is_dir() and not d.name.startswith("_") and d.name not in blocked
                and any(d.glob("*.mp4"))):
            out.append(d)
    return out


# Some backgrounds suit a genre far better than others: the dark, foggy night
# footage sells a creepy story, and would undercut a light-hearted revenge one.
# Folder-name substring -> genres it is preferred for.
_GENRE_SETS = {
    "night": ("creepy",),
    "dark": ("creepy",),
}


_SET_SHAPE: dict = {}          # folder -> True when its clips are already vertical


def _is_vertical_set(d: Path) -> bool:
    """True if this folder's clips are already portrait, probed once and cached.

    Cheap ffprobe of a single clip. A folder holds one kind of source, so one
    sample settles it.
    """
    key = str(d.resolve())
    if key in _SET_SHAPE:
        return _SET_SHAPE[key]
    verdict = False
    try:
        import subprocess
        sample = next(iter(sorted(d.glob("*.mp4"))), None)
        if sample:
            out = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x",
                 str(sample)], capture_output=True, text=True, timeout=20).stdout
            w, h = (int(x) for x in out.strip().split("\n")[0].split("x")[:2])
            verdict = h > w
    except Exception:
        verdict = False
    _SET_SHAPE[key] = verdict
    return verdict


def _weighted_set_choice(sets: list[Path], rng) -> Path:
    """Pick a background set, favouring ones that need no cropping.

    Output is 1080x1920. A portrait source maps 1:1. A 16:9 source has to be
    scaled up ~1.78x and then cropped to the middle ~32% of its width, so it
    lands visibly softer and loses whatever was at the sides.

    Was weighted 2:1 toward portrait until 2026-12-24; now equal. The 2:1 also kept hand-captured
    footage prominent after a large borrowed set is added -- 54 CC clips
    arriving next to 15 owned ones would otherwise have pushed the owned ones
    from half the videos down to a third, which is backwards.
    """
    if len(sets) < 2:
        return sets[0]
    # Equal odds since 2026-12-24: Krish wants more footage in rotation than his own.
    weights = [1 for _ in sets]
    return rng.choices(sets, weights=weights, k=1)[0]


def pick_background_set(acc: Account, genre: str | None = None, rng=None,
                        quiet: bool = False) -> list[Path]:
    """Clips for ONE video: one themed folder, chosen for the story's genre when
    a set suits it, otherwise at random. Falls back to the flat pool when there
    are no themed folders. Call once per video."""
    import random as _r
    rng = rng or _r
    # background_variants is already scoped to this account's footage_root, so
    # there is nothing to re-check here. There used to be a _has_own_footage
    # guard duplicating that decision, and the duplicate disagreed with
    # resolve_footage: it only looked at footage/<id>/ and ignored a custom
    # footage_dir, so the car channel was handed the parkour channel's Minecraft
    # sets. One source of truth means the two cannot drift apart again.
    variants = background_variants(acc)
    if variants:
        preferred = [d for d in variants
                     for key, genres in _GENRE_SETS.items()
                     if key in d.name.lower() and genre in genres]
        if preferred:
            chosen = rng.choice(preferred)
        else:
            # don't hand a moody-only set to a non-matching genre
            neutral = [d for d in variants
                       if not any(k in d.name.lower() for k in _GENRE_SETS)] or variants
            chosen = _weighted_set_choice(neutral, rng)
        clips = sorted(chosen.glob("*.mp4"))
        if clips:
            if not quiet:
                print(f"[{acc.id}] background set: {chosen.name} ({len(clips)} clip(s))")
            return clips
    return resolve_footage(acc)
