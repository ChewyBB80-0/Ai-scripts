"""Draft a new episode with a local Ollama model (free, offline). One attempt, no retries.

    python town/write_episode.py ["topic hint"]

Model: TOWN_OLLAMA_MODEL (default llama3.1:8b). Server: OLLAMA_HOST (default http://localhost:11434).
Read the JSON before rendering it: small models write weak jokes.
"""
import json, os, re, sys, urllib.request
from pathlib import Path

from make import COLORS, SHOTS, check

# Endings only: once per story, something ridiculous happens to the whole town. shot -> what it shows
TWISTS = {
    "race": "everyone's feet turn into wheels and the whole town goes flying down the hill in one giant race. Signs: the "
            "narrator, Granny (she is winning), Chad",
    "balloon": "everyone puffs up like a balloon and floats off into the sky above the houses. Sign: the narrator's",
    "giant": "the jogger's pigeon grows bigger than the houses while the narrator, Granny and Chad run for it. Sign: the pigeon's",
    "heads": "everyone's head swells up to twice the size on the same tiny body. Signs: the narrator, Granny, Chad",
}

EPISODES = Path(__file__).resolve().parent / "episodes"

# Town rules to try while nobody is voting yet. Each is what floats over your head, 24 characters at most.
TOWNS = ("Your last lie", "Open browser tabs", "Your last web search", "Days since you showered", "Your screen time",
         "Hours you slept", "Your worst fear", "Your unread texts", "What you're thinking", "Your secret talent",
         "Your grandma's rating", "Times you said sorry", "Your real age inside", "How hungry you are", "Your theme song",
         "Snacks you ate today", "How lost you are", "Your last excuse", "Your villain level", "Money you owe friends")


# What each picture shows, and whose sign it is. The writer can only use what is really in the shot.
GUIDE = {
    # the narrator
    "calm": "narrator by his rusty car, shrugging. Sign: his", "shock": "narrator close, horrified, waving. Sign: his",
    "longstreet": "narrator standing on the main street, town hall far behind. Sign: his", "heroface": "very close on the narrator's worried face",
    "behind": "over the narrator's shoulder, down the whole main street to the town hall", "topdown": "narrator alone on the road, from high above",
    "feet": "the narrator's shoes on the road, down at ground level", "win": "narrator by his car, both arms up, thrilled. Sign: his",
    "fry": "narrator proudly holding one yellow stick-shaped thing (a fry, a banana). Sign: his", "overload": "narrator floating, hair on end, lightning everywhere. Sign: his",
    "plugged": "neighbours joined to the narrator by cables at sunset. Sign: his", "awake": "narrator awake in bed at night, the pigeon staring at him from the blanket, seen from above",
    # other people
    "chadsays": "Chad talking to you, close. Sign: Chad's", "chadface": "very close on Chad's smug face", "duo": "narrator and Chad from behind, side by side, looking down the main street",
    "rivals": "Chad and his friend Brad, smug. Sign: Chad's", "flamingo": "Chad balancing on one leg in a dark, frozen street. Sign: Chad's",
    "grannysays": "Granny talking to you, close. Sign: Granny's", "jogger": "the jogger stuck mid-step with the pigeon on his head. Sign: the jogger's or the pigeon's",
    "mayorsays": "the mayor in his tall hat talking to you. Sign: the mayor's", "mayorlow": "the mayor giving a speech, seen from below", "nohat": "the mayor without his hat, ashamed. Sign: the mayor's",
    "pigeonsays": "the pigeon, huge and close, looking worried. Sign: the pigeon's", "birdmayor": "the pigeon in the mayor's hat on the podium, people cheering. Sign: the pigeon's",
    # groups
    "crowd": "narrator, Granny and Chad walking towards you. Signs: narrator, Granny, Chad", "wide": "narrator, Chad and Brad by the cars. Signs: narrator, Chad, Brad",
    "cityhall": "the mayor's speech in front of the town hall, crowd from behind. Sign: a banner over the mayor", "party": "the whole town cheering, narrator in front. Sign: a banner over the crowd",
    "crowdtop": "the whole town cheering, from above", "aerial": "flying over the whole town. Signs: three houses or places",
    # places
    "shop": "narrator at the shop counter. Signs: the shopkeeper's, then the narrator's", "school": "narrator at his desk in class. Sign: words on the board",
    "schoolback": "the class from behind, facing the teacher. Sign: words on the board", "bedroom": "narrator in his room at night, pigeon on the bed. Sign: his",
    "roof": "narrator and the pigeon on a roof at sunset. Signs: narrator, pigeon", "roofback": "narrator and pigeon on the roof from behind, looking over the town",
    "forest": "narrator in dark woods with a torch, eyes glowing in the trees. Sign: his", "forestback": "following the narrator into the dark woods, from behind",
    "jail": "Chad behind bars in orange. Sign: Chad's", "jailback": "from inside the cell: Chad smirking, the narrator waving at him from outside",
    "secret": "the mayor at a desk in a secret room with a red button. Sign: a big screen beside him",
    # actions: use these when somebody does it
    "hug": "narrator hugging Chad, who stands stiff. Signs: narrator, Chad", "hugall": "narrator hugging Granny, a long queue of neighbours waiting for theirs. Sign: narrator",
    "grouphug": "the whole town hugging the narrator, who is happy. Sign: narrator", "carsleep": "narrator asleep on the back seat of his car at night, under a red striped blanket. Sign: his",
    "tuckin": "Chad asleep on the back seat of the car under the red blanket, the narrator gently tucking him in. Signs: Chad, narrator",
    "chadshiver": "Chad shivering with cold in the dark. Sign: Chad's", "heroshiver": "narrator shivering with cold in the dark. Sign: his",
    "lockedout": "narrator knocking sadly on a locked front door at night. Sign: his", "grannyblanket": "at night, the narrator has put the red blanket round Granny. Signs: Granny, narrator",
    "giveblanket": "narrator giving Chad a folded red blanket. Signs: narrator, Chad",
    "run": "narrator sprinting towards you, scared. Sign: his", "chase": "narrator running from the whole pack of neighbours behind him. Sign: his",
    "fall": "narrator face down on the road, seeing stars. Sign: his", "push": "narrator pushing his rusty car with all his strength. Sign: his",
    "grannyrun": "Granny sprinting towards you, thrilled, past the frozen jogger. Sign: Granny's",
    "grannycarry": "Granny carrying the narrator in her arms. Signs: Granny, narrator",
    "grannynod": "Granny asleep on her feet in the street, Zs floating up. Sign: Granny's",
    "chadsleep": "Chad fast asleep on the back seat of a car under the red blanket, Zs floating up. Sign: Chad's",
    "cable": "a red cable running along the ground and under a front door at night, lumps of light moving through it",
    "soup": "Granny handing the narrator a steaming bowl of soup, both happy. Signs: Granny, narrator",
    "carry": "narrator carrying Granny in his arms. Signs: narrator, Granny", "dance": "narrator, Chad and Granny dancing in the street. Signs: narrator, Chad, Granny",
    "cry": "narrator sitting on the kerb crying, Chad's hand on his shoulder. Signs: narrator, Chad", "argue": "narrator and Chad arguing, pointing at each other. Signs: narrator, Chad",
    "whisper": "the pigeon on a wall whispering in the narrator's ear. Signs: narrator, pigeon", "eat": "narrator at a kitchen table stuffing his face from a bowl. Sign: his",
    # things
    "clock": "the big town clock, hand sweeping", "bell": "a big golden bell ringing", "chalkboard": "a chalkboard filling the picture. Sign: chalk writing",
    "redbutton": "a hand pressing a huge red button", "mayorhat": "the mayor's hat on a cushion, with pigeon feet sticking out under it", "wantedposter": "a WANTED poster of the pigeon. Sign: ink under the picture",
    "door": "a closed front door at night, light glowing under it", "counter": "a fairground counter board with flashing bulbs. Sign: the number or words on it",
}
FACES = ("carsleep", "chadsays", "grannysays", "shock", "mayorsays", "pigeonsays", "heroface", "chadface", "longstreet", "calm", "jogger", "win", "fry")      # good first pictures

WORDS, BEATS = (150, 225), (24, 38)
TROUBLE = re.compile(r"^(then|but|until|one (?:day|morning|night)|that (?:day|night|morning)|so one|suddenly)\b|\b(then one|one (?:day|morning|night|afternoon)|until|but then|then,? (?:i|he|she|it|the|chad|granny|my|everybody|everyone)|but (?:yesterday|today|last|this)|last (?:night|week|monday|tuesday|friday)|yesterday)\b", re.I)


def story_problems(ep):
    """What is wrong with the shape of a story, measured on the videos that did well. Empty when it is fine."""
    beats, bad = ep["beats"], []
    sizes = [len(b["say"].split()) for b in beats]
    total, shots = sum(sizes), [b["shot"] for b in beats]
    if not WORDS[0] <= total <= WORDS[1]:
        bad.append(f"it has {total} spoken words; it must have {WORDS[0] + 15} to {WORDS[1] - 15}")
    if not BEATS[0] <= len(beats) <= BEATS[1]:
        bad.append(f"it has {len(beats)} beats; it must have {BEATS[0] + 2} to {BEATS[1] - 4}, one short sentence each")
    if max(sizes) > 15:
        bad.append(f"split this beat, it is too long: \"{beats[sizes.index(max(sizes))]['say']}\"")
    if len(set(shots)) < 10:
        bad.append(f"it uses only {len(set(shots))} different shots; use at least 11")
    for s in sorted(set(shots)):
        if shots.count(s) > 5:
            bad.append(f"the shot '{s}' is used {shots.count(s)} times; 4 is the most")
    if any(a == b == c for a, b, c in zip(shots, shots[1:], shots[2:])):
        bad.append("the same shot runs three beats in a row; change the picture")
    if shots[0] not in FACES:
        bad.append(f"the first shot must show somebody big and close: {', '.join(FACES)}")
    if not beats[0]["say"].lower().startswith("in this town"):
        bad.append("the first beat must start with \"In this town\" and give the rule")
    if not any(0.15 <= sum(sizes[:k])/total <= 0.5 and TROUBLE.search(b["say"]) for k, b in enumerate(beats)):
        bad.append("about a third of the way in, one beat must turn everything, like \"Then one day, Chad hit ten.\"")
    # Nothing random: what the ending needs is shown early, and what is shown early comes back.
    good = 0
    for x in ep.get("setups") or []:
        try:
            shown, matters = int(x["shown"]), int(x["matters"])
        except (KeyError, TypeError, ValueError):
            bad.append("each of the 'setups' needs 'what', 'shown' and 'matters' (beat numbers, counted from 1)")
            break
        if not 1 <= shown < matters <= len(beats):
            bad.append(f"setup \"{x.get('what')}\": it must be shown in an earlier beat than the one where it matters")
        elif shown <= len(beats)*0.45 and matters - shown >= 4:
            good += 1
    if good < 3:
        bad.append("list at least 3 'setups': things shown in the first part of the story that cause or solve something at least 4 beats later")
    return bad


def prompt(topic):
    used = [json.loads(p.read_text(encoding="utf-8"))["title"] for p in sorted(EPISODES.glob("*.json"))]
    example = (EPISODES / "last_lie.json").read_text(encoding="utf-8")
    shots = "\n".join(f"- {name} ({v[0]} tags): {GUIDE[name]}" for name, v in SHOTS.items() if name not in TWISTS and name in GUIDE)
    return (
        "Write one funny, complete little story for a short vertical video in the \"In This Town\" format: a town with one impossible "
        "rule, told by a kid-friendly narrator who has it worst. In this show the rule is always something that floats over everybody's head on a sign.\n\n"
        "LOGIC COMES FIRST. Work out the chain of events before writing a single line:\n"
        "- Between any two beats you could say \"so\" or \"but\". If the only link is \"and then\" or \"also\", the beat is random: cut it.\n"
        "- Everything you mention must matter. A person, object, joke or place that never changes what happens is not allowed, however funny it is.\n"
        "- Everything the ending needs is shown or said early, in plain words. The solution is never new information.\n"
        "- One problem, one goal, at most three characters besides the narrator. Say what the narrator wants and why, out loud.\n"
        "- The rule works the same way from start to finish, and people act the way real people would if it were true.\n"
        "- Somebody who only listens, with their eyes closed, once, and has never seen the show, must be able to retell the story afterwards. "
        "So say who \"he\", \"she\" and \"it\" are, and never skip a step because the picture shows it.\n"
        "- The jokes come out of the situation. No random words, foods or animals for a laugh.\n\n"
        "THE SHAPE, measured on the videos that did best:\n"
        "1. (first 3 seconds) \"In this town, ...\": the rule in one sentence of 8 to 12 words, over somebody's face.\n"
        "2. (to 20%) Life under the rule: two or three quick examples that show how it works and what it costs. Pick the people and things the story needs later.\n"
        "3. (to 30%) Me: why the narrator is the exception or has it worst, and who the narrator cares about and why.\n"
        "4. (about 33%) \"Then one day...\": the rule turns on that person.\n"
        "5. (33 to 60%) The narrator tries something. It fails for a reason that comes from the rule, and that makes things worse.\n"
        "6. (about 65%) The idea: something from earlier, seen a new way. Say it plainly.\n"
        "7. (about 75%) The twist, which the listener could have guessed from what was shown: no dream, no stranger with the answer, no new magic.\n"
        "8. (to the end) What changed because of it, then one last short line that turns something from the opening round and gets a laugh. The story is finished here. "
        "The vote afterwards is a bonus, so nothing may feel cut off.\n\n"
        f"LENGTH: {WORDS[0] + 10} to {WORDS[1] - 15} spoken words in {BEATS[0] + 1} to {BEATS[1] - 4} beats. One short, complete sentence per beat, about 6 words, "
        "never more than 14. Short is good, but never so short that it stops making sense.\n"
        "VOICE: plain words a ten-year-old says. Dry, deadpan, specific. The joke is the last word. "
        "Never explain a joke, state a lesson, or ask for likes, follows or a part two.\n"
        "FEELING: one moment must be sincere.\n\n"
        f"SHOTS. Nothing else can be shown, so every sentence must match its picture. The story picks the shots, never the other way round: do not add a line just to use a "
        f"picture. Change the picture nearly every beat, going back to the same places from new sides, with 11 to 18 different shots and none more than 4 times:\n{shots}\n"
        "SHOW IT, DO NOT JUST SAY IT. When a line says somebody does something, the picture must show exactly that person doing that thing. There are pictures for hugging, "
        "shivering, sleeping, knocking, giving, running, chasing, falling, pushing, carrying, dancing, crying, arguing, whispering and eating. If no picture shows an action, change the story so nobody does it.\n"
        "A shot with 0 tags has no sign: give it \"tags\": []. Never say a sign shows something in a shot with no sign.\n"
        f"Tag colours: {', '.join(COLORS)}. Tag text is 1 to 14 characters, and signs stay consistent from beat to beat. A beat whose shot has a sign may have a "
        "'flip': the first sign changes when the word 'at' is spoken in that beat.\n"
        "A beat may have \"sfx\" (zap, boom, powerdown or pop) and \"shake\": true. Use them only at the 4 to 6 biggest moments.\n"
        "No real people, brands or politics. Nobody gets hurt, and nothing a child could copy and be hurt by.\n"
        "Put \"logic\" first in the JSON: the whole story in 6 to 9 short sentences, each starting with So, But or Because. "
        "Then \"setups\": 3 to 5 things from the first part that matter later, each {\"what\": ..., \"shown\": beat number, \"matters\": beat number}, counting beats from 1.\n"
        "End with a 'vote': two silly, harmless things the narrator could do next, 1 to 24 characters each. "
        "Both must follow from how this story ends. Viewers comment A or B and the winner happens in the next episode.\n"
        f"Do not repeat these titles: {used}\nTopic: {topic or 'your choice'}\n"
        "Reply with JSON only, in the same structure as this example. Match how clear and well built it is, but use a new idea, new jokes, a different order "
        f"of shots and a different kind of twist:\n{example}"
    )


def main(topic=""):
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    if not host.startswith("http"):
        host = "http://" + host
    host = host.replace("//0.0.0.0", "//127.0.0.1")     # 0.0.0.0 is a listen address, not one to call
    body = {"model": os.environ.get("TOWN_OLLAMA_MODEL", "llama3.1:8b"), "prompt": prompt(topic),
            "format": "json", "stream": False, "think": False,
            "options": {"num_ctx": 8192}}      # the default context can spill off the GPU and time out
    req = urllib.request.Request(host.rstrip("/") + "/api/generate", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        ep = json.loads(json.loads(r.read())["response"])
    check(ep)
    slug = re.sub(r"[^a-z0-9]+", "_", ep["title"].lower()).strip("_")[:60]
    path = EPISODES / f"{slug}.json"
    if path.exists():
        raise ValueError(f"an episode called {slug} already exists")
    path.write_text(json.dumps(ep, indent=1), encoding="utf-8")
    print(f"Wrote {path}")
    return path


if __name__ == "__main__":
    try:
        main(" ".join(sys.argv[1:]))
    except Exception as e:
        sys.exit(f"Error: {type(e).__name__}: {e}")
