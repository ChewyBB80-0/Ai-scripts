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
| crowd | narrator, granny and Chad walking over a crossing (real movement) | 3 (narrator, granny, Chad) |
| jogger | a jogger frozen mid-step with a pigeon on his head | 1 |
| overload | narrator floating, hair up, lightning, purple sky | 1 |
| flamingo | Chad frozen on one leg in a blackout | 1 |
| plugged | narrator with Chad and the neighbours cabled to him, sunset | 1 |

Colours: red, green, gold, white. `zoom: "tag"` pushes in on the first sign. `flip` changes the
first sign when that word is spoken.

## Effects

`"fx": true` next to `beats` adds a whoosh on every cut. On a beat, `"sfx"` is one of `zap`, `boom`,
`powerdown`, `pop`, and `"shake": true` shakes the camera with a flash. All sounds are generated, so
there is nothing to license.

## Let viewers pick what happens next

    "vote": {"ask": "What should I do next?", "a": "Eat 97 more bananas", "b": "Steal Chad's charger"}

Add this next to `beats` and the episode ends on a popup window with two buttons. The narrator reads
both and asks for a comment. Options are 1-24 characters. Start the next episode with the winner.

## Write episodes with a local model

    python town/write_episode.py "gym strength"      # needs Ollama running

Works with `TOWN_OLLAMA_MODEL=qwen3.5:9b` (about 30 seconds). The jokes need a human pass, so read the
result before rendering.

## As a channel

An account with `"content_type": "town"` runs itself (`series.py`), one step per hourly `bot.py` run:

1. Post the ready episode in the account's posting window.
2. 22 hours later, count A and B comments (one vote per person, a tie is a coin flip).
3. Use `episodes/next/<slug>_<winner>.json` if it exists. Otherwise the AI writes three drafts and an
   editor pass picks one, punches it up, and refuses anything unfunny or unsafe for kids.
4. Render it, ready for the next slot.

**While nobody votes.** With no votes, or a tie, the pigeon picks at random and the episode opens with "The pigeon
picked", never "You picked". Until the last two episodes have 5 votes between them, stories last a random 3 to 5
episodes and "Which town next?" offers two random rules from `TOWNS` in `write_episode.py`. Votes always win when there are any.

**Endings.** Every episode ends on a punchline with the problem still open, then the vote. The last episode of a
story adds one random whole-town disaster (`TWISTS`), and none repeats until all have been used.

**Stories.** One story is one town rule. Each episode's views are noted when its votes are counted, so all
episodes are compared at the same age. Once people vote, a story ends after 7 episodes (14 if it is well above usual), or from
episode 4 if its last two fall under 60% of usual. Its last episode asks "Which town next?", and a past hit is offered
again. The writer is shown the most and least watched episodes once five have numbers. Under 100 usual views
nothing is judged, because the differences are luck. The limits are at the top of `series.py`.

There is no manual approval (owner's choice, 2026-12-27). `REVIEW_MODE` still stops all posting, and
`"enabled": false` stops the channel. After three failed posts it stops by itself. Progress is in
`<out_dir>/town_series.json`. If you posted the current episode by hand:

    python town/series.py --account thisseriesexe --posted

`"yt_enabled": false` means the channel has no YouTube yet. `python town/test_series.py` tests all of it offline.

## New shots

Only for a new pose, character or set: edit `render_shots.py`, then
`pip install bpy && python town/render_shots.py --only <shot>` (about 8 seconds a picture on a GPU).
bpy needs Python 3.11; on Krish's PC it is in `D:\blender-py\venv`.
