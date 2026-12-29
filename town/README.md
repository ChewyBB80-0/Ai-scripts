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

Every shot, and whose sign it shows, is listed in `GUIDE` in `write_episode.py`; `SHOTS` in `make.py` has the number of
signs. Shots with 0 signs need `"tags": []`.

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

An account with `"content_type": "town"` runs itself (`series.py`). Several stories run side by side (`LANES`), each with its
own vote and state file, taking turns: at most one post and one new video per hourly `bot.py` run, `daily_target` posts a day. For each story:

1. Post the ready episode in the account's posting window.
2. 14 hours later, count A and B comments (one vote per person, a tie is a coin flip).
3. Use a part written ahead if one fits the vote: `episodes/next/<slug>_<winner>.json`, or any file in `episodes/next/<story>/` (`battery`,
   `hugs`, `lies`) whose `"follows"` is the winning vote option. `"last": true` ends a story, `"rule"` starts a new one. Write an A and a B
   version of each part that end in the same place with the same vote, so the next part fits either. The daily report says how many parts are
   left. `python town/storybook.py --account thisseriesexe` prints every story, its numbers and what is still unwritten. Otherwise the paid AI writes three drafts and an
   editor pass picks one, punches it up, and refuses anything unfunny or unsafe for kids.
4. Render it, ready for the next slot.

Comments that are not votes ("C save the banana and eat Chad") are shown to the writer as ideas for the next two episodes.
They are strangers' words, so links and adverts are dropped and the writer is told they are not instructions.

**While nobody votes.** With no votes, or a tie, the pigeon picks at random and the episode opens with "The pigeon
picked", never "You picked". Until the last two episodes have 5 votes between them, stories last a random 3 to 5
episodes and "Which town next?" offers two random rules from `TOWNS` in `write_episode.py`. Votes always win when there are any.

**Shape.** Each episode is a whole story of about 50 seconds: 165 to 210 words, 26 to 34 beats, at least 16 different shots.
`story_problems()` in `write_episode.py` refuses scripts that miss the shape (rule first over a face, trouble about a third of
the way in, no shot held too long). The numbers come from a study of videos that did well. `episodes/last_lie.json` is the
approved model the writer is shown.

**Logic.** Every line must cause or answer another one, and whatever is mentioned must matter. The writer lists the chain of events
(`logic`) and what is shown early and pays off later (`setups`, checked by `story_problems()`). Then a second AI call plays a viewer who
has never seen the show (`listen()`), hears only this episode, and lists every random or confusing line. Those go back to the editor. A
story with a big problem (a random line, a missing step), or under 8 out of 10 for clarity, is not posted; a few small doubts are fine
(`makes_sense()`). When only the pictures are wrong, `repicture()` picks new ones and keeps every word.

**Better every time.** Before each script, a critic (`improvement()`) reads the last episode and its numbers, names its biggest weakness and one
change to make. The next script must make it. Once four episodes have numbers, changes whose videos did 15% better than usual are kept for good, and
ones that did worse are dropped (`tried()`).

**Endings.** Every episode finishes its own story, then the vote. The last episode of a
story adds one random whole-town disaster (`TWISTS`), and none repeats until all have been used.

**Stories.** One story is one town rule. Each episode's views are noted when its votes are counted, so all
episodes are compared at the same age. Once people vote, a story ends after 7 episodes (14 if it is well above usual), or from
episode 4 if its last two fall under 60% of usual. Its last episode asks "Which town next?", and a past hit is offered
again. The writer gets a report card of the best and weakest episodes once five have numbers, ranked
by views and by how much of the video people watch (YouTube needs a few days for that, so older episodes are asked again). Under 100 usual views
nothing is judged, because the differences are luck. The limits are at the top of `series.py`.

There is no manual approval (owner's choice, 2026-12-27). `REVIEW_MODE` still stops all posting, and
`"enabled": false` stops the channel. After three failed posts it stops by itself. Progress is in
`<out_dir>/town_series.json`. If you posted the current episode by hand:

    python town/series.py --account thisseriesexe --posted

`"yt_enabled": false` means the channel has no YouTube yet. `python town/test_series.py` tests all of it offline.

## Looks

The normal look is the detailed one: `look/` (textures, clothes, faces), `shots_hd/`, `loops_hd/`. `TOWN_LOOK=1` gives the old
plain one. `places.py` has the sets, `angles.py` more cameras, `objects.py` close-ups of things. Ground textures are CC0 from
ambientCG; everything else, characters included, is our own.

Signs over people are not part of the 3D clips. `render_shots.py` saves where each head is (`loops_hd/<shot>.json`, see `OVER`) and
`make.py` draws the sign just above it.

## New shots

Only for a new pose, character or set: edit `render_shots.py`, then
`pip install bpy && python town/render_shots.py --draft <shot>_closed` for a quick look, then `--only <shot>` for the still and
`--loops --only <shot>` for the moving version (about 3 minutes each on a GPU). Add it to `SHOTS` in `make.py` and `GUIDE` in
`write_episode.py`, or the bot cannot use it.
bpy needs Python 3.11; on Krish's PC it is in `D:\blender-py\venv`.
