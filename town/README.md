# In This Town

Blocky-avatar "In this town..." reels. The 3D shots are pre-rendered once, so a new episode
is only text: voice, signs, captions and camera moves are added on top in seconds.

## Make a video

    pip install -r town/requirements.txt      # ffmpeg must be on PATH
    python town/make.py town/episodes/french_fry.json

Output goes to `output/pending_review/`. The first run downloads the free Kokoro voice model
(about 340 MB). **Nothing here ever posts.** To post one you have watched:

    python3 bot.py --post-file output/pending_review/town_french_fry.mp4 --account <id> --title "..."

## Episode file

    {"title": "...",
     "beats": [{"say": "Spoken line.", "shot": "wide",
                "tags": [{"text": "$12", "color": "red"}],
                "caption": "OPTIONAL|CAPTION CHUNKS",
                "zoom": "tag",
                "flip": {"at": "word", "text": "$13", "color": "green"}}]}

| shot | what you see | tags |
|---|---|---|
| wide | narrator by the rusty car, two rich neighbours | 3 (narrator first) |
| shock | narrator close up, shocked | 1 |
| fry | narrator holding up a giant fry | 1 |
| calm | narrator standing by the car | 1 |
| win | narrator, arms raised (holds `calm` until the flip) | 1 |
| rivals | the two smug neighbours | 1 |

Colours: red, green, gold, white. `zoom: "tag"` pushes in on the first sign. `flip` changes the
first sign when that word is spoken.

## Write episodes with a local model

    python town/write_episode.py "gym strength"      # needs Ollama running

Not yet tried against a real model. Read the result before rendering.

## As a channel

Add an account with `"content_type": "town"` to `accounts.json`. `bot.py` then renders the next
episode that has no video yet into that account's `out_dir/pending_review/` and stops. It does not
post, even with `REVIEW_MODE = False`.

## New shots

Only for a new pose, character or set: edit `render_shots.py`, then
`pip install bpy && python town/render_shots.py --force` (about 8 minutes on a 2-core CPU).
