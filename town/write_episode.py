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


def prompt(topic):
    used = [json.loads(p.read_text(encoding="utf-8"))["title"] for p in sorted(EPISODES.glob("*.json"))]
    example = (EPISODES / "battery_percentage.json").read_text(encoding="utf-8")
    shots = ", ".join(f"{name} ({v[0]} tags)" for name, v in SHOTS.items() if name not in TWISTS)
    return (
        'Write one short comedy video in the "In This Town" format: in this town, everyone has something '
        "floating over their head, the narrator's is embarrassingly bad, a rival brags, a tiny silly event "
        "changes the narrator's sign and goes badly wrong for the town, then a twist. 7 or 8 beats, 60 to 80 words "
        'in total. The first beat starts with "In this town". No real people or brands. Keep it clean.\n'
        f"Allowed shots: {shots}. 'fry' shows the narrator holding up a yellow stick-shaped object, so use it "
        "only for a french fry or similar. 'rivals' shows two smug neighbours. 'win' shows arms raised. "
        "'crowd' is people walking. 'jogger' is a man frozen mid-step. 'overload' is the narrator exploding with "
        "lightning. 'flamingo' is Chad frozen in the dark. 'plugged' is neighbours cabled to the narrator.\n"
        f"Tag colours: {', '.join(COLORS)}. Tag text is 1 to 14 characters. A one-tag beat may have a 'flip': "
        "its sign changes when the word 'at' is spoken in that beat.\n"
        "End with a 'vote': two silly, harmless things the narrator could do next, 1 to 24 characters each. "
        "Viewers comment A or B and the winner starts the next episode.\n"
        f"Do not repeat these titles: {used}\nTopic: {topic or 'your choice'}\n"
        f"Reply with JSON only, same structure as this example but a new idea:\n{example}"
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
