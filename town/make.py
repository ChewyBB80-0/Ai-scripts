"""Turn an episode JSON into an "In This Town" reel.  No Blender, no 3D rendering, never posts.

    pip install -r town/requirements.txt
    python town/make.py town/episodes/french_fry.json [-o out.mp4]

Episode format: see town/README.md.
"""
import argparse, json, os, re, subprocess, sys, tempfile, urllib.request
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

TOWN = Path(__file__).resolve().parent
ROOT = TOWN.parent
HD = "_hd" if os.environ.get("TOWN_LOOK", "2") == "2" else ""   # the detailed look; TOWN_LOOK=1 is the old plain one
FONT = str(ROOT / "fonts" / "Rubik-Black.ttf")
MODELS = TOWN / "models"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FPS, W, H = 30, 1080, 1920
PITCH, PACE = 1.45, 1.22                       # the approved voice ("C")
VOICE_MIX = {"am_fenrir": 0.5, "af_heart": 0.5}
COLORS = {"red": (255, 75, 66), "green": (62, 245, 122), "gold": (250, 204, 21), "white": (255, 255, 255)}

# shot -> (tag count, has mouth poses, camera start, camera end); camera = (centre x, centre y, zoom)
SHOTS = {
    "wide":   (3, True,  (.5, .48, 1.0),  (.5, .45, 1.04)),
    "shock":  (1, True,  (.5, .45, 1.02), (.53, .40, 1.18)),
    "fry":    (1, True,  (.5, .5, 1.0),   (.5, .48, 1.05)),
    "calm":   (1, True,  (.5, .45, 1.05), (.5, .43, 1.12)),
    "win":    (1, True,  (.5, .45, 1.05), (.5, .43, 1.12)),
    "rivals": (1, False, (.5, .52, 1.05), (.5, .48, 1.22)),
    "crowd":    (3, False, (.5, .5, 1.0),   (.5, .47, 1.1)),
    "jogger":   (1, False, (.5, .5, 1.0),   (.46, .42, 1.2)),
    "overload": (1, True,  (.5, .5, 1.12),  (.5, .47, 1.0)),
    "flamingo": (1, False, (.5, .5, 1.0),   (.5, .46, 1.16)),
    "plugged":  (1, True,  (.5, .5, 1.12),  (.5, .5, 1.0)),
    "race":     (3, False, (.5, .5, 1.0),   (.5, .47, 1.08)),
    "balloon":  (1, False, (.5, .5, 1.0),   (.5, .47, 1.06)),
    "giant":    (1, True,  (.5, .6, 1.25),  (.5, .45, 1.0)),
    "heads":    (3, True,  (.5, .45, 1.2),  (.5, .5, 1.0)),
    # places
    "aerial":   (3, False, (.5, .5, 1.0),   (.5, .5, 1.0)),
    "bedroom":  (1, True,  (.5, .5, 1.0),   (.54, .46, 1.16)),
    "school":   (1, True,  (.5, .5, 1.0),   (.42, .44, 1.14)),
    "shop":     (2, True,  (.5, .5, 1.0),   (.46, .46, 1.12)),
    "cityhall": (1, True,  (.5, .5, 1.12),  (.5, .46, 1.0)),
    "secret":   (1, True,  (.5, .5, 1.0),   (.5, .5, 1.2)),
    "forest":   (1, True,  (.5, .5, 1.14),  (.5, .48, 1.0)),
    "roof":     (2, True,  (.5, .5, 1.0),   (.54, .44, 1.12)),
    "jail":     (1, True,  (.5, .5, 1.14),  (.5, .5, 1.0)),
    "party":    (1, False, (.5, .56, 1.24), (.5, .5, 1.0)),
    # other people talking
    "chadsays":   (1, True,  (.5, .5, 1.0), (.5, .47, 1.1)),
    "grannysays": (1, True,  (.5, .5, 1.0), (.5, .47, 1.1)),
    "mayorsays":  (1, True,  (.5, .5, 1.0), (.5, .47, 1.1)),
    "nohat":      (1, True,  (.5, .5, 1.18), (.5, .49, 1.0)),
    "birdmayor":  (1, False, (.5, .5, 1.16), (.5, .48, 1.0)),
    "pigeonsays": (1, False, (.5, .5, 1.0), (.5, .47, 1.14)),
}
if HD:                                          # only drawn in the detailed look, so nothing else may offer them
    SHOTS |= {
        # the main street
        "longstreet": (1, True,  (.5, .5, 1.0),  (.5, .46, 1.12)),
        "behind":     (0, False, (.5, .5, 1.0),  (.52, .44, 1.14)),
        "duo":        (0, False, (.5, .5, 1.12), (.5, .48, 1.0)),
        "topdown":    (0, False, (.5, .5, 1.0),  (.5, .5, 1.14)),
        "feet":       (0, False, (.5, .5, 1.0),  (.5, .5, 1.1)),
        "heroface":   (0, True,  (.5, .5, 1.0),  (.5, .52, 1.14)),
        "chadface":   (0, True,  (.5, .5, 1.0),  (.5, .52, 1.14)),
        # known places from another side
        "mayorlow":   (0, True,  (.5, .5, 1.0),  (.5, .5, 1.1)),
        "schoolback": (1, False, (.5, .5, 1.0),  (.46, .42, 1.16)),
        "roofback":   (0, False, (.5, .5, 1.12), (.5, .48, 1.0)),
        "forestback": (0, False, (.5, .5, 1.0),  (.5, .46, 1.14)),
        "jailback":   (0, False, (.5, .5, 1.0),  (.5, .48, 1.1)),
        "awake":      (0, False, (.5, .5, 1.14), (.5, .48, 1.0)),
        "crowdtop":   (0, False, (.5, .5, 1.14), (.5, .5, 1.0)),
    }
if HD:
    SHOTS |= {
        # things, filling the picture
        "clock":        (0, False, (.5, .5, 1.0),  (.5, .4, 1.16)),
        "bell":         (0, False, (.5, .5, 1.12), (.5, .5, 1.0)),
        "chalkboard":   (1, False, (.5, .5, 1.0),  (.5, .44, 1.16)),
        "redbutton":    (0, False, (.5, .5, 1.0),  (.5, .54, 1.16)),
        "mayorhat":     (0, False, (.5, .5, 1.0),  (.5, .48, 1.14)),
        "wantedposter": (1, False, (.5, .5, 1.14), (.5, .47, 1.0)),
        "door":         (0, False, (.5, .5, 1.0),  (.54, .46, 1.18)),
        "counter":      (1, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
    }
    # somebody doing something; the signs are over the people named in GUIDE, in that order
    SHOTS |= {
        "hug":           (2, False, (.5, .5, 1.0),  (.5, .46, 1.14)),
        "hugall":        (1, False, (.5, .5, 1.0),  (.5, .47, 1.1)),
        "grouphug":      (1, False, (.5, .5, 1.12), (.5, .5, 1.0)),
        "carsleep":      (1, False, (.5, .5, 1.0),  (.5, .46, 1.14)),
        "tuckin":        (2, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
        "chadshiver":    (1, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
        "heroshiver":    (1, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
        "lockedout":     (1, False, (.5, .5, 1.0),  (.5, .47, 1.12)),
        "grannyblanket": (2, False, (.5, .5, 1.0),  (.5, .47, 1.12)),
        "giveblanket":   (2, False, (.5, .5, 1.0),  (.5, .47, 1.12)),
        "run":          (1, False, (.5, .5, 1.0),  (.5, .46, 1.16)),
        "chase":        (1, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
        "fall":         (1, False, (.5, .5, 1.0),  (.5, .5, 1.12)),
        "push":         (1, False, (.5, .5, 1.0),  (.5, .47, 1.14)),
        "carry":        (2, False, (.5, .5, 1.0),  (.5, .47, 1.14)),
        "dance":        (3, False, (.5, .5, 1.0),  (.5, .47, 1.12)),
        "cry":          (2, False, (.5, .5, 1.0),  (.5, .44, 1.12)),
        "argue":        (2, False, (.5, .5, 1.0),  (.5, .46, 1.14)),
        "whisper":      (2, False, (.5, .5, 1.0),  (.5, .45, 1.12)),
        "eat":          (1, False, (.5, .5, 1.0),  (.5, .47, 1.12)),
        "grannyrun":    (1, False, (.5, .5, 1.0),  (.5, .46, 1.14)),
        "grannycarry":  (2, False, (.5, .5, 1.0),  (.5, .47, 1.12)),
        "grannynod":    (1, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
        "chadsleep":    (1, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
        "cable":        (0, False, (.5, .5, 1.0),  (.52, .46, 1.14)),
        "soup":         (2, False, (.5, .5, 1.0),  (.5, .46, 1.12)),
    }
if HD:                                          # the other worlds (worlds.py): k = kingdom, p = planet, h = hotel
    SHOTS |= {
        "kthrone":    (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "kingsays":   (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "knightsays": (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kcastle":    (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pjoke":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pfloat":     (1, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "aliensays":  (0, True,  (.5, .47, 1.12), (.5, .5, 1.0)),
        "hdesk":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hhall":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hroom":      (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "kingsit":    (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kingsleep":  (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kmop":       (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "kguards":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kgasp":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kdust":      (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "ksneeze":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kfly":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kempty":     (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "kherosit":   (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kheroface":  (0, True,  (.5, .5, 1.0),  (.5, .47, 1.18)),
        "kvote":      (0, True,  (.5, .5, 1.0),  (.5, .5, 1.0)),
        "kkneel":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kchairs":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kstare":     (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "kcry":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kdance":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "krun":       (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pface":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pvote":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pgork":      (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pship":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pmute":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pcrowd":     (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pboots":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pchicken":   (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "phigh":      (1, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pyell":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "psnort":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "plaugh":     (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pheap":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pstage":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pfixed":     (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "pleave":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hface":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hvote":      (0, True,  (.5, .47, 1.12), (.5, .5, 1.0)),
        "hboss":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "htable":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "htalk":      (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "hplate":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hgirl":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hkey":       (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "hdoor":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hopen":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hbear":      (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "hlights":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hmemory":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "holdman":    (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
        "holdsays":   (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hphoto":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hrun":       (0, False, (.5, .47, 1.12), (.5, .5, 1.0)),
    }
if HD:                                          # anime-style worlds (worlds2.py): ven = vending machine, sho = the shoe, gra = the school
    SHOTS |= {
        "venface":     (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "venvote":     (0, True,  (.5, .5, 1.0),  (.5, .5, 1.0)),
        "venshow":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vensword":    (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "vencan":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "venline":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vengrape":    (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "venpress":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vendark":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vengot":      (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "venstare":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "venpoint":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "venback":     (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "venshield":   (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vendoom":     (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vencry":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vensoda":     (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "venrise":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vengiant":    (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shome":       (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "shovote":     (0, True,  (.5, .5, 1.0),  (.5, .5, 1.0)),
        "shoboy":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "sholion":     (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "shotree":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shofoot":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shodark":     (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "shopair":     (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shopal":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shoplead":    (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "shostairs":   (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "sholaces":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shohold":     (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "shotie":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shoglow":     (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grame":       (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "gravote":     (0, True,  (.5, .5, 1.0),  (.5, .5, 1.0)),
        "grasky":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grafly":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "graspoon":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "granova":     (0, True,  (.5, .47, 1.1), (.5, .5, 1.0)),
        "grapaper":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "gralaugh":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grateach":    (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grasum":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "graboss":     (0, False, (.5, .47, 1.1), (.5, .5, 1.0)),
        "graseat":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "graspoons":   (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grafriends":  (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "granear":     (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grarocket":   (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "graspace":    (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "grabeside":   (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kknightking":   (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kchick":        (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kfree":         (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "ktwo":          (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "ktwohen":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pheavy":        (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hdinner":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hsmile":        (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hflood":        (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "venmoon":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shothief":      (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
        "graflip":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "kegg":          (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "pgcrash":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hpair":         (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "hback":         (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "vensodas":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "ventiny":       (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shotrash":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "shobrick":      (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "graout":        (0, False, (.5, .5, 1.0),  (.5, .46, 1.1)),
        "gratilt":     (0, True,  (.5, .5, 1.0),  (.5, .46, 1.1)),
    }
BARE = {"chalkboard": (240, 243, 232), "wantedposter": (58, 34, 20)}       # chalk and ink, no sign behind the words
CLIPS = {"crowd": 90, "race": 90, "balloon": 90, "aerial": 90}                           # real movement: this many frames, spread over the beat
HIS_SIGN = {"calm", "shock", "longstreet", "win", "fry", "overload", "plugged", "bedroom", "forest", "crowd", "wide", "roof", "heads", "race", "balloon",
            "hug", "hugall", "grouphug", "carsleep", "heroshiver", "lockedout", "giveblanket",
            "run", "chase", "fall", "push", "carry", "dance", "cry", "argue", "whisper", "eat"}      # first sign is the narrator's
SFX = ("zap", "boom", "powerdown", "pop")


def check(ep):
    """Raise ValueError with a readable message if the episode can't be rendered."""
    if not isinstance(ep, dict) or not str(ep.get("title", "")).strip():
        raise ValueError("episode needs a 'title'")
    beats = ep.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("episode needs a list of 'beats'")
    for n, b in enumerate(beats, 1):
        if not str(b.get("say", "")).strip():
            raise ValueError(f"beat {n}: 'say' is empty")
        if b.get("shot") not in SHOTS:
            raise ValueError(f"beat {n}: 'shot' must be one of {', '.join(SHOTS)}")
        if b.get("sfx") and b["sfx"] not in SFX:
            raise ValueError(f"beat {n}: 'sfx' must be one of {', '.join(SFX)}")
        tags = b.get("tags", [])
        if len(tags) != SHOTS[b["shot"]][0]:
            raise ValueError(f"beat {n}: shot '{b['shot']}' needs {SHOTS[b['shot']][0]} tag(s)")
        if not tags and (b.get("flip") or b.get("zoom") == "tag"):
            raise ValueError(f"beat {n}: 'flip' and 'zoom' need a shot with a sign")
        for t in tags + ([b["flip"]] if b.get("flip") else []):
            if not 0 < len(str(t.get("text", ""))) <= 14 or t.get("color") not in COLORS:
                raise ValueError(f"beat {n}: each tag needs 'text' (1-14 characters) and 'color' ({', '.join(COLORS)})")
    vote = ep.get("vote")
    if vote:
        if vote.get("shot", "calm") not in SHOTS:
            raise ValueError("vote: unknown 'shot'")
        for key in ("a", "b"):
            if not isinstance(vote.get(key), str) or not 0 < len(vote[key].strip()) <= 24:
                raise ValueError(f"vote: '{key}' must be 1-24 characters")


def vote_beats(ep):
    """The closing popup as extra beats: the question, option A, option B, then the call to comment."""
    v = ep.get("vote")
    if not v:
        return []
    # the popup sits under the narrator, so it needs the last sign that was his, not whoever spoke last
    mine = [b.get("flip") or b["tags"][0] for b in ep["beats"] if b["shot"] in HIS_SIGN and b.get("tags")]
    sign = (mine or [b.get("flip") or b["tags"][0] for b in ep["beats"] if b.get("tags")] or [{"text": "?", "color": "gold"}])[-1]
    lines = [(v.get("ask", "What should I do next?"), ""), (f"A. {v['a']}.", "a"), (f"Or B. {v['b']}.", "b"),
             ("Comment A, or B!", "ab")]
    shot = v.get("shot", "calm")                # the other worlds have their own picture for the question
    return [{"say": say_, "shot": shot, "tags": [{"text": sign["text"], "color": sign["color"]}][:SHOTS[shot][0]], "vote": on}
            for say_, on in lines]


def load_voice():
    from kokoro_onnx import Kokoro
    MODELS.mkdir(exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (MODELS / name).exists():
            print(f"Downloading {name} (first run only)...")
            urllib.request.urlretrieve(MODEL_URL + name, MODELS / (name + ".part"))
            (MODELS / (name + ".part")).rename(MODELS / name)
    k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    mix = sum(k.get_voice_style(v) * w for v, w in VOICE_MIX.items())
    return k, mix


def say(k, mix, text, tmp):
    a, sr = k.create(text, voice=mix, speed=PACE / PITCH, lang="en-us")
    sf.write(tmp / "s.wav", a, sr)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "s.wav"), "-af",
                    f"asetrate={int(sr*PITCH)},aresample={sr}", str(tmp / "f.wav")], check=True)
    f, sr = sf.read(tmp / "f.wav", dtype="float32")
    loud = np.flatnonzero(np.abs(f) > 0.012)
    return f[max(0, loud[0] - 400):loud[-1] + 1200], sr


@lru_cache(maxsize=None)
def effect(kind, sr):
    """Small synthesised sound effects, so there is nothing to license or download."""
    rng = np.random.default_rng(7)

    def env(sec):
        return np.arange(int(sr*sec)) / sr

    def noise(n, smooth):                       # low-passed noise; larger smooth = darker
        w = np.convolve(rng.standard_normal(n + smooth), np.ones(smooth)/smooth, "valid")[:n]
        return w / (np.abs(w).max() + 1e-9)

    if kind == "whoosh":
        x = env(0.26)
        out = noise(len(x), 9) * np.sin(np.pi*x/0.26)**2 * 0.11
    elif kind == "pop":
        x = env(0.12)
        out = np.sin(2*np.pi*(420*x + 1900*x*x)) * np.exp(-x*34) * 0.3
    elif kind == "zap":
        x = env(0.6)
        buzz = np.sign(np.sin(2*np.pi*110*x)) * (rng.random(len(x)//300 + 1) > .35).repeat(300)[:len(x)]
        out = (buzz*0.5 + noise(len(x), 3)*0.5) * np.exp(-x*5) * 0.2
    elif kind == "boom":
        x = env(1.1)
        out = np.sin(2*np.pi*(42*x + 9*(1 - np.exp(-x*9)))) * np.exp(-x*4.2) * 0.42 + noise(len(x), 60) * np.exp(-x*6) * 0.25
    else:                                       # powerdown: a pitch sliding to nothing
        x = env(0.9)
        out = np.sin(2*np.pi*np.cumsum(620*np.exp(-x*3.4))/sr) * (1 - x/0.9) * 0.2
    return out.astype("float32")


def chunks_of(beat):
    if beat.get("caption"):
        return [c.upper().split() for c in beat["caption"].split("|") if c.strip()]
    words = beat["say"].upper().split()
    return [words[i:i + 3] for i in range(0, len(words), 3)]


@lru_cache(maxsize=None)
def still(name):
    im = cv2.imread(str(TOWN / f"shots{HD}" / f"{name}.jpg"))
    if im is None:
        raise FileNotFoundError(f"missing shot image {name}.jpg (run town/render_shots.py)")
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


class Loop:
    """A moving version of a shot (town/loops/<name>.mkv), read forwards and round again."""
    def __init__(self, name):
        self.path = str(TOWN / f"loops{HD}" / f"{name}.mkv")
        self.cap = cv2.VideoCapture(self.path)
        self.count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.at = 0                             # the next frame the reader will give

    def frame(self, k):
        k %= self.count
        if k < self.at:
            self.cap.release()
            self.cap, self.at = cv2.VideoCapture(self.path), 0
        while self.at < k:
            self.cap.grab()
            self.at += 1
        ok, im = self.cap.read()
        self.at += 1
        if not ok:
            raise RuntimeError(f"could not read {self.path}")
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


@lru_cache(maxsize=None)
def loop(name):
    """The Loop for this shot, or None when only the still exists."""
    return Loop(name) if (TOWN / f"loops{HD}" / f"{name}.mkv").exists() else None


@lru_cache(maxsize=None)
def layout():
    return json.loads((TOWN / f"shots{HD}" / "shots.json").read_text())


@lru_cache(maxsize=None)
def signs(rects, tags, bare=None):
    """Each sign as (picture, x, y). tags = ((text, color), ...). bare = write in this colour, with no sign behind it."""
    out = []
    for (x0, y0, x1, y1), (text, color) in zip(rects, tags):
        w, h, s = x1 - x0, y1 - y0, 3           # drawn at 3x, then shrunk, for clean edges
        pad = round(h * 0.04)
        W_, H_ = (w + 2*pad) * s, (h + 2*pad) * s
        sign = Image.new("RGBA", (W_, H_))
        d = ImageDraw.Draw(sign)
        rgb = bare or COLORS[color]
        if not bare:
            d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=H_ * 0.13, fill=rgb)
            edge = H_ * 0.085
            d.rounded_rectangle((edge, edge, W_ - edge, H_ - edge), radius=H_ * 0.07, fill=(29, 30, 36))
        size = int(H_ * 0.62)
        while size > 8 and ImageFont.truetype(FONT, size).getlength(text) > W_ * 0.82:
            size -= 2
        font = ImageFont.truetype(FONT, size)
        if not bare:
            d.text((W_/2, H_/2 + size*0.045), text, font=font, anchor="mm", fill=(8, 8, 10))   # drop shadow
        d.text((W_/2, H_/2), text, font=font, anchor="mm", fill=rgb)
        sign = sign.resize((w + 2*pad, h + 2*pad), Image.LANCZOS)
        out.append((sign, x0 - pad, y0 - pad))
    return out


@lru_cache(maxsize=None)
def track(name):
    """Where the signs of a moving shot are, frame by frame, or None when they stay put. Eased, so a sign floats after a
    nodding head and does not shake with it. The last frame leads back into the first."""
    path = TOWN / f"loops{HD}" / f"{name}.json"
    if not path.exists():
        return None
    a = np.array(json.loads(path.read_text()), float)              # frames, signs, (x0, y0, x1, y1)
    n = len(a)
    ease = np.exp(-0.5*(np.minimum(np.arange(n), n - np.arange(n))/3.5)**2)
    a = np.stack([np.tensordot(np.roll(ease, i), a, 1) for i in range(n)])/ease.sum()
    for j in range(a.shape[1]):                                     # neighbours whose signs would touch: one stays above the other all the way
        for i in range(j):
            p, q = a[:, i], a[:, j]
            if ((q[:, 0] < p[:, 2] + 8) & (q[:, 2] > p[:, 0] - 8) & (q[:, 1] < p[:, 3] + 8) & (q[:, 3] > p[:, 1] - 8)).any():
                a[:, j, 1::2] -= np.maximum(0, q[:, 3] - p[:, 1] + 24)[:, None]
    a[..., (1, 3)] += (5*np.sin(2*np.pi*(np.arange(n)[:, None]/n + np.arange(a.shape[1])*0.3)))[..., None]      # a little float of its own
    size = np.round(a[0, :, 2:] - a[0, :, :2])
    top = np.round(a[..., :2])
    return np.concatenate([top, top + size], -1).astype(int)


def tagged(name, tags, k):
    """(picture with its signs filled in, where the signs are). k = frames since this shot began."""
    rects = layout()[name]
    base, _, last = name.rpartition("_")
    if base in CLIPS:
        moving, k = loop(base), int(last)
    else:
        film = {"rivals_a": "rivals_closed", "rivals_b": "rivals_closed"}.get(name, name)
        moving, places = loop(film), track(film)
        if moving and places is not None:
            at = places[k % len(places)]
            im = Image.fromarray(moving.frame(k))
            for (sign, _, _), (x, y, _, y1) in zip(signs(tuple(map(tuple, places[0].tolist())), tags, BARE.get(base)), at.tolist()):
                edge = round((y1 - y)*0.04)
                im.paste(sign, (x - edge, y - edge), sign)
            return np.array(im), places[0].tolist()
    im = Image.fromarray(moving.frame(k) if moving else still(name))
    for sign, x, y in signs(tuple(map(tuple, rects)), tags, BARE.get(base)):
        im.paste(sign, (x, y), sign)
    return np.array(im), rects


@lru_cache(maxsize=None)
def caption(chunk, active):
    size = 104
    while ImageFont.truetype(FONT, size).getlength(" ".join(chunk)) > W * .88:
        size -= 2
    font = ImageFont.truetype(FONT, size)
    im = Image.new("RGBA", (W, 220))
    d = ImageDraw.Draw(im)
    px = (W - font.getlength(" ".join(chunk))) / 2
    for j, word in enumerate(chunk):
        d.text((px, 110), word, font=font, anchor="lm", fill="#FACC15" if j == active else "white",
               stroke_width=11, stroke_fill="black")
        px += font.getlength(word + " ")
    a = np.array(im)
    return a[..., :3].astype(np.uint16), a[..., 3:].astype(np.uint16)


@lru_cache(maxsize=None)
def popup(ask, a, b, on):
    """The "which one next?" error window. on = the button under the cursor ("a", "b" or "")."""
    s, w, h = 2, 900, 500                       # drawn at 2x, then shrunk
    im = Image.new("RGBA", (w*s, h*s))
    d = ImageDraw.Draw(im)
    ink = (18, 18, 26)

    def box(x0, y0, x1, y1, r, fill, edge=0):
        d.rounded_rectangle((x0*s, y0*s, x1*s, y1*s), r*s, fill=fill, outline=ink if edge else None, width=edge*s)

    def label(x, y, text, size, room, fill, anchor):
        while size > 8 and ImageFont.truetype(FONT, size*s).getlength(text) > room*s:
            size -= 2
        d.text((x*s, y*s), text, font=ImageFont.truetype(FONT, size*s), anchor=anchor, fill=fill)

    box(16, 18, 896, 496, 24, (0, 0, 0, 150))
    box(4, 4, 880, 480, 24, (236, 238, 246), 9)
    box(12, 12, 872, 92, 16, (58, 92, 240))
    d.rectangle((8*s, 84*s, 876*s, 93*s), fill=ink)
    label(36, 51, "this_series.exe", 40, 600, "white", "lm")
    box(800, 24, 860, 80, 12, (255, 70, 70), 5)
    for k in (1, -1):
        d.line((816*s, (52 - 14*k)*s, 844*s, (52 + 14*k)*s), fill="white", width=9*s)
    label(442, 140, ask.upper(), 50, 800, ink, "mm")
    for key, text, y in (("a", a, 186), ("b", b, 330)):
        hot = key == on
        box(36, y, 848, y + 124, 20, COLORS["gold"] if hot else (255, 255, 255), 8)
        box(54, y + 18, 142, y + 106, 14, ink)
        label(98, y + 62, key.upper(), 64, 80, COLORS["gold"] if hot else (255, 255, 255), "mm")
        label(166, y + 62, text.upper(), 56, 590, ink, "lm")
        if hot:
            pts = [(766 + px*4.6, y + 52 + py*4.6) for px, py in
                   ((0, 0), (0, 16), (4, 12.6), (6.6, 18.6), (9.4, 17.4), (6.8, 11.6), (12, 11.6))]
            pts = [(px*s, py*s) for px, py in pts]
            d.polygon(pts, fill="white")
            d.line(pts + pts[:2], fill=ink, width=5*s, joint="curve")
    return im.resize((w, h), Image.LANCZOS)


def paste_popup(img, card, age):
    """Pop the window in with a small overshoot, below his face and above the app's own buttons."""
    k = 1.0 if age > 0.24 else max(0.05, 1.08 * (age / 0.16)) if age < 0.16 else 1.08 - 0.08 * (age - 0.16) / 0.08
    c = card if k == 1.0 else card.resize((round(card.width*k), round(card.height*k)), Image.BILINEAR)
    im = Image.fromarray(img)
    im.paste(c, ((W - c.width)//2, 1330 - c.height//2), c)
    return np.array(im)


def build(ep, out, tmp):
    check(ep)
    vote = ep.get("vote")
    beats = ep["beats"] + vote_beats(ep)
    k, mix = load_voice()
    audio, times, words, flips, t = [], [], [], {}, 0.0
    for i, b in enumerate(beats):
        a, sr = say(k, mix, b["say"], tmp)
        tail = 0.07 if i < len(beats) - 1 else 1.4 if vote else 0.9
        if vote and i == len(ep["beats"]) - 1:
            tail = 0.7                          # let the punchline land before the popup
        a = np.concatenate([a, np.zeros(int(sr*tail), "float32")])
        spoken = len(a)/sr - tail - 0.05
        times.append((t, t + len(a)/sr))
        # caption timing is estimated from word length
        chunks = chunks_of(b)
        total, at, mine = sum(len(w) + 1 for c in chunks for w in c), t, []
        for c in chunks:
            for j, w in enumerate(c):
                d = spoken * (len(w) + 1) / total
                mine.append((at, at + d, tuple(c), j))
                at += d
        if "vote" not in b:                     # the popup carries its own text
            words += mine
        if b.get("flip"):
            at_word = re.sub(r"\W", "", str(b["flip"].get("at", ""))).upper()
            flips[i] = next((w[0] for w in mine if re.sub(r"\W", "", w[2][w[3]]) == at_word), mine[-1][0])
        t += len(a)/sr
        audio.append(a)
    voice = np.concatenate(audio)
    x = np.arange(int(sr*0.5)) / sr
    ding = ((np.sin(2*np.pi*1319*x) + np.sin(2*np.pi*1976*x)) * np.exp(-x*9) * 0.16).astype("float32")
    asked = times[len(ep["beats"])][0] if vote else None      # when the popup opens
    for at in list(flips.values()) + ([asked] if vote else []):
        i0 = int(at*sr)
        voice[i0:i0 + len(ding)] += ding[:len(voice) - i0]
    speech = voice.copy()                       # the mouth follows the voice, not the effects
    cues = [("whoosh", a) for a, _ in times[1:len(ep["beats"])]] if ep.get("fx") else []
    cues += [(b["sfx"], flips.get(i, times[i][0])) for i, b in enumerate(beats) if b.get("sfx")]
    for kind, at in cues:
        fx, i0 = effect(kind, sr), int(at*sr)
        voice[i0:i0 + len(fx)] += fx[:len(voice) - i0]
    sf.write(tmp / "voice.wav", voice, sr)

    hop = sr // FPS
    level = np.array([np.sqrt(np.mean(speech[n*hop:(n+1)*hop]**2) + 1e-12) for n in range(int(t*FPS))])
    talk = level > np.percentile(level, 90) * 0.28

    out.parent.mkdir(parents=True, exist_ok=True)
    partial = out.with_suffix(".part.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", str(tmp / "voice.wav"), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(partial)], stdin=subprocess.PIPE)
    for n in range(len(level)):
        now = n / FPS
        i = next((i for i, (a, b_) in enumerate(times) if a <= now < b_), len(beats) - 1)
        b, (start, end) = beats[i], times[i]
        shot = b["shot"]
        _, has_mouth, c0, c1 = SHOTS[shot]
        flipped = i in flips and now >= flips[i]
        tags = [(str(tg["text"]), tg["color"]) for tg in b.get("tags", [])]
        if flipped:
            tags[0] = (str(b["flip"]["text"]), b["flip"]["color"])
        i0, i1 = i, i                           # beats in a row on one shot share it, so it never restarts
        while i0 and beats[i0 - 1]["shot"] == shot:
            i0 -= 1
        while i1 + 1 < len(beats) and beats[i1 + 1]["shot"] == shot:
            i1 += 1
        t0, t1 = times[i0][0], times[i1][1]
        if shot in CLIPS:
            name = f"{shot}_{min(CLIPS[shot] - 1, int((now - t0)/(t1 - t0)*CLIPS[shot])):02d}"
        elif shot == "rivals":
            name = "rivals_a" if int((now - start) / 0.28) % 2 == 0 else "rivals_b"
        else:
            mouth = "open" if has_mouth and talk[n] and (n // 3) % 2 == 0 else "closed"
            # before a flip into the "win" pose, hold the calm pose
            base = "calm" if shot == "win" and i in flips and not flipped else shot
            name = f"{base}_{mouth}"
        frame, rects = tagged(name, tuple(tags), n - round(t0*FPS))
        u = min(1, (now - start) / (end - start))
        u = u*u*(3 - 2*u)
        cx, cy, z = (a + (c - a)*u for a, c in zip(c0, c1))
        if b.get("zoom") == "tag":              # tight on the first sign
            x0_, y0_, x1_, y1_ = rects[0]
            cx, cy, z = (x0_ + x1_)/2/W, (y0_ + y1_)/2/H + .06, 1.55 + .2*u
        if "vote" in b:                         # hold still, with his face above the window
            cx, cy, z = .5, 1, 1.15
        if flipped:
            z += 0.22 * max(0, 1 - (now - flips[i]) / 0.25)
        hit = flips.get(i, start)
        if b.get("shake") and now >= hit:       # hard at first, settling to a rumble
            amp = 0.02*np.exp(-(now - hit)*2.2) + 0.0025
            z = max(z, 1.07)
            cx, cy = cx + amp*np.sin(n*2.4), cy + amp*0.6*np.sin(n*3.1 + 1)
        if rects:                               # signs are never cut off: zoom no closer than they allow, then slide the view until they fit
            left, top, right = min(q[0] for q in rects) - 30, min(q[1] for q in rects) - 40, max(q[2] for q in rects) + 30
            z = max(1.0, min(z, W/(right - left)))
        x0 = min(max(cx*W - W/z/2, 0), W - W/z)
        y0 = min(max(cy*H - H/z/2, 0), H - H/z)
        if rects:
            x0 = min(max(min(x0, left), right - W/z, 0), W - W/z)
            y0 = max(0, min(y0, top))
        img = cv2.warpAffine(frame, np.float32([[z, 0, -x0*z], [0, z, -y0*z]]), (W, H),
                             flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if (flipped and now - flips[i] < 0.1) or (b.get("shake") and 0 <= now - hit < 0.07):
            img = cv2.addWeighted(img, 0.6, np.full_like(img, 255), 0.4, 0)
        if "vote" in b:
            on = "ab"[int((now - start) / 0.4) % 2] if b["vote"] == "ab" else b["vote"]
            img = paste_popup(img, popup(vote.get("ask", "What next?"), vote["a"], vote["b"], on), now - asked)
        word = None if "vote" in b else next((w for w in reversed(words) if w[0] <= now), None)
        if word and now < word[1] + 0.35:
            rgb, al = caption(word[2], word[3])
            band = img[1420:1640]
            band[:] = ((rgb*al + band*(255 - al)) // 255).astype(np.uint8)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    partial.replace(out)
    return t


def render(episode_path, out=None):
    episode_path = Path(episode_path)
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    out = Path(out) if out else ROOT / "output" / "pending_review" / f"town_{episode_path.stem}.mp4"
    with tempfile.TemporaryDirectory() as d:
        seconds = build(ep, out, Path(d))
    print(f"Rendered {out} ({seconds:.1f}s). Nothing was posted.")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("episode")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    try:
        render(a.episode, a.out)
    except (ValueError, FileNotFoundError) as e:
        sys.exit(f"Error: {e}")
