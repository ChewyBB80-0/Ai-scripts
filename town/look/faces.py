"""Draws our own faces (python town/look/faces.py). mood = worried / smug / shades / sleep / happy / sad, mouth = open / closed."""
from pathlib import Path
from PIL import Image, ImageDraw
S, K = 512, 3
INK, WHITE, TONGUE = (24, 18, 20, 255), (255, 255, 255, 255), (222, 84, 92, 255)
def face(mood, mouth):
    im = Image.new("RGBA", (S*K, S*K)); d = ImageDraw.Draw(im); p = lambda *v: [x*K for x in v]
    if mood in ("sleep", "happy"):                       # closed eyes: hanging down asleep, curved up when happy
        for s in (-1, 1):
            cx = 256 + s*92
            d.arc(p(cx-44, 196, cx+44, 262) if mood == "sleep" else p(cx-44, 216, cx+44, 296), 15 if mood == "sleep" else 195, 165 if mood == "sleep" else 345, fill=INK, width=15*K)
            if mood == "happy": d.line(p(cx-38, 168, cx+38, 160), fill=INK, width=14*K)
        if mood == "happy": d.ellipse(p(96, 300, 150, 334), fill=(240, 130, 120, 150)); d.ellipse(p(362, 300, 416, 334), fill=(240, 130, 120, 150))
    elif mood != "shades":
        for s in (-1, 1):
            cx, cy = 256 + s*92, 232
            d.ellipse(p(cx-46, cy-60, cx+46, cy+60), fill=WHITE, outline=INK, width=9*K)
            look = 6 if mood == "smug" else 0
            d.ellipse(p(cx-24+look, cy-30, cx+26+look, cy+34), fill=INK); d.ellipse(p(cx+2+look, cy-22, cx+18+look, cy-4), fill=WHITE)
            if mood == "sad":
                d.line(p(cx-s*42, cy-106, cx+s*46, cy-72), fill=INK, width=17*K); d.ellipse(p(cx-14, cy+66, cx+14, cy+104), fill=(96, 180, 245, 255))
            elif mood == "smug":                       # half-closed lids: cut the eye's top away, then draw the lid line
                d.rectangle(p(cx-56, cy-70, cx+56, cy-16), fill=(0, 0, 0, 0)); d.line(p(cx-50, cy-14, cx+50, cy-14), fill=INK, width=13*K)
                d.line(p(cx-s*50, cy-58, cx+s*46, cy-76), fill=INK, width=17*K)
            else:
                d.line(p(cx-s*48, cy-100, cx+s*42, cy-76), fill=INK, width=17*K, joint="curve")
    if mouth == "open":
        d.rounded_rectangle(p(196, 340, 316, 436), 44*K, fill=INK); d.ellipse(p(216, 392, 296, 456), fill=TONGUE)
        d.rounded_rectangle(p(212, 346, 300, 364), 7*K, fill=WHITE); d.rounded_rectangle(p(196, 340, 316, 436), 44*K, outline=INK, width=9*K)
    elif mood == "sleep": d.ellipse(p(238, 372, 274, 404), fill=INK)
    elif mood == "happy": d.arc(p(186, 306, 326, 416), 20, 160, fill=INK, width=14*K)
    elif mood in ("worried", "sad"): d.arc(p(196, 376, 316, 450), 205, 335, fill=INK, width=13*K)
    else: d.arc(p(186, 300, 330, 410), 25, 130, fill=INK, width=13*K); d.line(p(322, 372, 338, 354), fill=INK, width=12*K)
    return im.resize((S, S), Image.LANCZOS)
for mood in ("worried", "smug", "shades", "sleep", "happy", "sad"):
    for mouth in ("open", "closed"): face(mood, mouth).save(Path(__file__).parent / f"face_{mood}_{mouth}.png")
