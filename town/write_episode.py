"""Draft a new episode with a local Ollama model (free, offline). One attempt, no retries.

    python town/write_episode.py ["topic hint"]

Model: TOWN_OLLAMA_MODEL (default llama3.1:8b). Server: OLLAMA_HOST (default http://localhost:11434).
Read the JSON before rendering it: small models write weak jokes.
"""
import json, os, re, sys, urllib.request
from pathlib import Path

from make import COLORS, SHOTS, check

EPISODES = Path(__file__).resolve().parent / "episodes"


def prompt(topic):
    used = [json.loads(p.read_text(encoding="utf-8"))["title"] for p in sorted(EPISODES.glob("*.json"))]
    example = (EPISODES / "french_fry.json").read_text(encoding="utf-8")
    shots = ", ".join(f"{name} ({v[0]} tags)" for name, v in SHOTS.items())
    return (
        'Write one short comedy video in the "In This Town" format: in this town, everyone has something '
        "floating over their head, the narrator's is embarrassingly bad, a rival brags, a tiny silly event "
        "changes the narrator's sign. 5 or 6 beats, about 30 words in total. The first beat starts with "
        '"In this town". No real people or brands. Keep it clean.\n'
        f"Allowed shots: {shots}. 'fry' shows the narrator holding up a yellow stick-shaped object, so use it "
        "only for a french fry or similar. 'rivals' shows two smug neighbours. 'win' shows arms raised.\n"
        f"Tag colours: {', '.join(COLORS)}. Tag text is 1 to 14 characters. The last beat has a 'flip' whose "
        "'at' is a word spoken in that beat.\n"
        f"Do not repeat these titles: {used}\nTopic: {topic or 'your choice'}\n"
        f"Reply with JSON only, same structure as this example but a new idea:\n{example}"
    )


def main(topic=""):
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    if not host.startswith("http"):
        host = "http://" + host
    body = {"model": os.environ.get("TOWN_OLLAMA_MODEL", "llama3.1:8b"), "prompt": prompt(topic),
            "format": "json", "stream": False}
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
