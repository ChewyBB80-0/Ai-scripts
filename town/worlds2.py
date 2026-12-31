"""Anime-style worlds: the hero vending machine (ven...), the king's left shoe (sho...) and the school of grades (gra...).
Everything here is our own: common story ideas, but no characters, names, outfits or scenes from any show.
"""
OUTFIT.update({"2b3346": "jacket", "3f5fa9": "robe", "24304a": "suit", "c9486a": "sport", "5a3f8f": "robe"})
last_hair = hair_for
def hair_for(h, hexc, style, up): last_hair(h, hexc, "bob" if hexc in ("7fc4ff", "e86fa2") else style, up)
LIGHTS["space"] = ((0.12, 0.12, 0.34), 0.95, 4.2, (1, 0.96, 0.9)); SKIES["space"] = ("1a1440", "05050f", "2b2260")
LIGHTS["dusk"] = ((0.95, 0.5, 0.42), 0.85, 3.0, (1, 0.78, 0.58)); SKIES["dusk"] = ("ffb27a", "7a4fb0", "ffd3c4")
LIGHTS["doom"] = ((0.75, 0.1, 0.12), 0.8, 2.2, (1, 0.5, 0.42)); SKIES["doom"] = ("e0402a", "2a0612", "7a1420")

# ---------------------------------------------------------------- the vending machine
def blossom(x, y, s=1.0):
    rod((x, y, 0), (x, y, 2.0*s), 0.2*s, noisy("5b3a2e", "3f281f", 9, 0.95, bump=0.6), r2=0.12*s, n=10); p = random.Random(round(x*13 + y*7))
    for dx, dy, dz, q in ((0, 0, 2.9, 1.15), (-0.85, 0, 2.4, 0.8), (0.9, 0.1, 2.5, 0.85), (0.1, -0.5, 2.3, 0.7), (0.15, 0.2, 3.7, 0.75)): ball(q*s, noisy("f29ac0", "ffc9dd", 5, 0.9, 0.35, 0.65, 0.5), (x + dx*s, y + dy*s, dz*s), None, (1, 1, 0.86), 2, 0.07, p.random(), smooth=False)
def petals(X, n=16):
    p = random.Random(4); made = [(block((0.07, 0.05, 0.012), mat("ffb3d1", 0.7), (0, 0, -4), None, bevel=0), p.uniform(-2.4, 2.4), p.uniform(-2.6, 2.5), p.random(), p.uniform(0, 6)) for _ in range(n)]
    def go(t):
        for o, x, y, late, spin in made: q = (t + late) % 1; o.location = (X + x + 0.5*math.sin(TAU*q + spin), y, 3.9 - 3.8*q); o.rotation_euler = (spin + TAU*q, TAU*q, spin)
    go(0); return go
DRINKS = ("ff8a2b", "8d4fd0", "3ef57a", "ff4b6a", "3f9cff", "ffd23c")
def machine(x, y, rz=0, glow=0.9, gift=None):
    g = empty((x, y, 0), rz); red, dark = mat("d8263c", 0.28, 0.1), mat("23252e", 0.4)
    block((1.6, 1.05, 2.75), red, (0, 0, 1.42), g, bevel=0.06); block((1.62, 1.07, 0.1), dark, (0, 0, 0.05), g, bevel=0.02); block((1.36, 0.06, 1.4), mat("eaf7ff", 0.3, emit=glow), (0, -0.52, 1.95), g, bevel=0.02)
    for lvl in range(3):
        block((1.36, 0.14, 0.04), mat("c3cad6", 0.4), (0, -0.58, 1.38 + 0.44*lvl), g, bevel=0)
        for k in range(6): c_ = DRINKS[(k + 2*lvl) % 6]; rod((-0.54 + 0.216*k, -0.6, 1.4 + 0.44*lvl), (-0.54 + 0.216*k, -0.6, 1.66 + 0.44*lvl), 0.075, mat(c_, 0.25, 0.2), g, n=16); block((0.13, 0.05, 0.05), mat(c_ if glow > 0.3 else "3a3d48", 0.4, emit=glow*0.7), (-0.54 + 0.216*k, -0.6, 1.31 + 0.44*lvl), g, bevel=0.004)
    block((1.36, 0.06, 0.24), mat("ffd23c", 0.4, emit=glow*0.5), (0, -0.52, 2.72), g, bevel=0.01); star(g, 0, -0.57, 2.72, 0.1, "d8263c")
    block((0.95, 0.08, 0.42), dark, (-0.14, -0.51, 0.62), g, bevel=0.02); block((0.8, 0.1, 0.3), mat("0f1015", 0.6), (-0.14, -0.52, 0.62), g, bevel=0.01); block((0.22, 0.08, 0.4), mat("c3cad6", 0.3, 0.7), (0.56, -0.52, 0.85), g, bevel=0.01); block((0.03, 0.1, 0.13), dark, (0.56, -0.54, 0.93), g, bevel=0)
    if glow > 0.3: lamp((x, y - 1.6, 1.8), 30*glow, (0.85, 0.95, 1), 0.6)
    return g
def star(g, x, y, z, r_, c_): [box((r_*0.62, 0.03, r_*1.5), mat(c_, 0.4, emit=0.6), (x + r_*0.55*math.sin(a), y, z + r_*0.55*math.cos(a)), g, 0, (0, math.degrees(a), 0), taper=(0.05, 1)) for a in [TAU*k/5 for k in range(5)]]
def sword(parent, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0):
    g = empty(loc, 0, parent, s); g.rotation_euler = [math.radians(a) for a in rot]; box((0.17, 0.05, 1.35), mat("dff3ff", 0.12, 0.7, emit=0.35), (0, 0, 0.95), g, 0.012, taper=(0.25, 1)); block((0.05, 0.06, 1.05), mat("7fd4ff", 0.3, emit=1.6), (0, 0, 0.85), g, bevel=0); block((0.56, 0.12, 0.11), GOLD(), (0, 0, 0.24), g, bevel=0.02); rod((0, 0, -0.18), (0, 0, 0.2), 0.05, cloth("3a2a6a"), g); ball(0.08, mat("ff4b6a", 0.15, emit=0.8), (0, 0, -0.22), g, sub=3); return g
def can(parent, loc, c_="8d4fd0", s=1.0): g = empty(loc, 0, parent, s); rod((0, 0, -0.16), (0, 0, 0.16), 0.11, mat(c_, 0.22, 0.3), g, n=24); rod((0, 0, 0.16), (0, 0, 0.18), 0.09, mat("d8dde6", 0.25, 0.8), g, n=24); rod((0, 0, -0.18), (0, 0, -0.16), 0.09, mat("d8dde6", 0.25, 0.8), g, n=24); star(g, 0, -0.115, 0, 0.05, "ffffff"); return g
def street(X, mood_petals=True):
    box((40, 40, 0.2), tiles_floor("a89bb0", 0.9, 0.6, 0.016, 0.62, 0.7), (X, 8, -0.1), bevel=0); box((40, 3.5, 0.03), photo("asphalt", 3.2, "8e8f96"), (X, 7.6, 0.01), bevel=0)
    for k in range(6): small_house(X - 11 + 4.4*k, 13 + (k % 2), 620 + k)
    blossom(X - 2.9, 3.0, 1.15); blossom(X + 3.2, 4.4, 1.3); blossom(X - 5.0, 8.5); rod((X + 2.35, 1.9, 0), (X + 2.35, 1.9, 3.3), 0.05, mat("33363b", 0.4, 0.6)); ball(0.2, mat("ffd98a", 0.4, emit=1.1), (X + 2.35, 1.9, 3.4), None, sub=3)
    if mood_petals: TICKS.append(petals(X))
def kid(loc, rz=0, mood="shock", **k): return r6(loc, rz, "7d8288", "2b2f38", "5a331b", mood=mood, **k)
def rival(loc, rz=0, **k):                                  # nineteen years of grape soda
    g = r6(loc, rz, "2b3346", "1f2430", "c9d3e6", mood=k.pop("mood", "smug"), hair_up=k.pop("hair_up", 1.7), **k); h = RIGS[-1]["head"]; block((1.3*U, 1.28*U, 0.2*U), cloth("d3142d"), (0, 0, 0.42*U), h, bevel=0.01); block((2.3*U, 0.12*U, 2.6*U), cloth("d3142d"), (0, 0.66*U, 2.7*U), g, bevel=0.02); return g
def wizard(loc, rz=0, **k): g = r6(loc, rz, "3f5fa9", "2b3d70", "d9d9de", mood=k.pop("mood", "smug"), **k); h = RIGS[-1]["head"]; rod((0, 0, 0.78*U), (0, 0, 0.86*U), 0.95*U, cloth("2b3d70"), h, n=28); rod((0, 0, 0.84*U), (0.1*U, 0, 2.7*U), 0.62*U, cloth("2b3d70"), h, r2=0.02, n=20); block((1.0*U, 0.2*U, 1.0*U), cloth("d9d9de"), (0, -0.62*U, -0.85*U), h, bevel=0.04); return g
def brute(loc, rz=0, **k): return r6(loc, rz, "b9853e", "4a3826", "b5532a", mood=k.pop("mood", "smug"), puff=1.32, **k)

def venface(m): X = 4000.0; street(X); machine(X + 1.15, 0.9, -8); kid((X - 0.25, -2.1, 0), 6, arms=(24, 40), mouth=m)
scene_("venface", venface, ((4000.1, -5.4, 1.65), (4000.05, -1.6, 1.58), 47), "dusk", talks=True); scene_("venvote", venface, ((4000.0, -6.8, 1.8), (3999.95, -0.9, 1.25), 47), "dusk", talks=True)
def venshow(): X = 4000.0; street(X); machine(X, 0.6)
scene_("venshow", venshow, ((4000.15, -5.0, 1.7), (4000.0, 0.4, 1.62), 45), "dusk")
def rays(X, y, z, c_="ffe9a8", n=12, r0=0.75, r1=1.7):
    made = [rod((X + r0*math.cos(a), y, z + r0*math.sin(a)), (X + r1*math.cos(a), y, z + r1*math.sin(a)), 0.025, mat(c_, 0.4, emit=1.3), r2=0.004, n=8) for a in [TAU*k/n for k in range(n)]]; TICKS.append(lambda t: [setattr(o, "scale", (1, 1, 0.75 + 0.35*bounce(t, 2, 0.13*k))) for k, o in enumerate(made)])
def floaty(o, z, up=0.05, spin=0.0): TICKS.append(lambda t: (setattr(o.location, "z", z + up*wave(t)), setattr(o.rotation_euler, "z", spin*wave(t))))
def vensword(): X = 4000.0; street(X); machine(X, 1.4); q = sword(None, (X, -0.7, 0.95), (0, 0, 0), 1.05); rays(X, 0.2, 1.75); floaty(q, 0.95, 0.07, 0.5); lamp((X, -1.8, 1.8), 60, (0.7, 0.9, 1), 0.3)
scene_("vensword", vensword, ((4000.1, -4.6, 1.75), (4000.0, 0.0, 1.7), 45), "dusk")
def vencan(): X = 4000.0; street(X); machine(X, 1.4); q = can(None, (X, -1.4, 1.6), "8d4fd0", 2.4); floaty(q, 1.6, 0.05, 0.4)
scene_("vencan", vencan, ((4000.1, -4.6, 1.75), (4000.0, 0.0, 1.62), 45), "dusk")
def venline():
    X = 4000.0; street(X); machine(X - 1.25, 2.2, 14); rival((X - 0.75, 0.7, 0), 160, arms=(10, 10)); knight((X - 0.1, -0.35, 0), 12, arms=(8, 8)); wizard((X + 0.6, -1.0, 0), -6, arms=(10, 30)); brute((X + 1.45, 0.0, 0), -14, arms=(24, 24)); knight((X + 1.95, 1.5, 0), -20, "f0a72c", arms=(8, 8))
scene_("venline", venline, ((3999.6, -6.6, 1.9), (4000.15, 0.3, 1.62), 41), "dusk")
def vengrape(m):
    X = 4000.0; street(X); machine(X + 1.3, 1.4, -10); rival((X - 0.15, -2.0, 0), 4, arms=(12, 6), swing=(0, 74), mouth=m); can(RIGS[0]["arms"][1], (0, -0.1, -2.15*U), "8d4fd0", 1.0)
    for k in range(9): can(None, (X - 1.5 + 0.28*(k % 5) + 0.14*(k//5), -0.5 - 0.1*(k % 2), 0.17 + 0.36*(k//5)), "8d4fd0", 0.95)
scene_("vengrape", vengrape, ((4000.05, -5.4, 1.6), (3999.95, -1.6, 1.52), 46), "dusk", talks=True)
def venpress(): X = 4000.0; street(X); machine(X + 0.35, 0.5, -6); facing(kid, X - 0.75, -0.55, 142, (0, 88), (8, 2), mood="happy", mouth="closed")
scene_("venpress", venpress, ((3999.2, -5.2, 1.8), (4000.05, 0.2, 1.55), 45), "dusk")
def vendark():
    X = 4000.0; street(X, False); g = machine(X, 0.4, 0, 0.12); TICKS.append(lambda t: setattr(g, "rotation_euler", (0, 0.035*wave(t, 9), 0.05*wave(t, 7)))); TICKS.append(smoke([(X - 0.9 + 0.36*k, -0.3, 0.05) for k in range(6)], "8a7d95", 2)); bolt((X - 0.8, -0.4, 2.9), (X - 1.4, -0.6, 3.9), 3); bolt((X + 0.8, -0.4, 2.9), (X + 1.4, -0.6, 3.8), 8)
scene_("vendark", vendark, ((4000.1, -4.8, 1.8), (4000.0, 0.3, 1.8), 45), "blackout")
def vengot(m): X = 4000.0; street(X); machine(X + 1.2, 1.5, -10); kid((X - 0.2, -2.0, 0), 4, arms=(20, 10), swing=(0, 96), mouth=m); sword(RIGS[0]["arms"][1], (0, -0.12, -1.9*U), (90, 0, 0), 0.95); lamp((X + 0.3, -3.0, 2.2), 26, (0.7, 0.9, 1), 0.3)
scene_("vengot", vengot, ((4000.05, -5.9, 1.75), (4000.0, -1.4, 1.75), 45), "dusk", talks=True)
def venstare(point=False):
    X = 4000.0; street(X); K = {"mood": "shock", "mouth": "closed" if point else "open"}; A = {"arms": (6, 6), "swing": (0, 92)} if point else {"arms": (10, 10)}
    rival((X - 1.05, -1.0, 0), 8, **A, **K); knight((X, -1.5, 0), 0, **A, **K); wizard((X + 1.05, -1.0, 0), -8, **A, **K); brute((X - 0.55, 0.6, 0), 4, **A, **K); knight((X + 0.65, 0.6, 0), -4, "f0a72c", **A, **K)
scene_("venstare", venstare, ((4000.05, -6.2, 1.75), (4000.0, -0.5, 1.62), 43), "dusk"); scene_("venpoint", lambda: venstare(True), ((4000.05, -6.6, 2.1), (4000.0, -0.5, 1.5), 43), "doom")
def venback(): X = 4000.0; street(X); machine(X + 0.4, 0.6, -6); facing(kid, X - 0.75, -0.75, 128, (70, 78), (0, 0), mood="shock", mouth="open"); sword(None, (X - 0.18, -0.55, 0.7), (0, 62, 0), 0.9); TICKS.append(lambda t: move(RIGS[0], body=(6*wave(t, 3), 0, 0), left=(7*wave(t, 3), 0), right=(7*wave(t, 3), 0)))
scene_("venback", venback, ((3999.5, -5.2, 1.7), (4000.05, 0.0, 1.45), 45), "dusk")
def shield(parent, loc, s=1.0, rz=0): g = empty(loc, rz, parent, s); lathe([(0.02, 0.1), (0.3, 0.085), (0.5, 0.0), (0.52, -0.05)], mat("3f6fd9", 0.25, 0.4), (0, 0, 0), g).rotation_euler.x = math.radians(90); hoop((0, 0, 0), 0.5, 0.05, GOLD(), g); star(g, 0, -0.13, 0, 0.24, "ffd23c"); return g
def venshield(m): X = 4000.0; street(X); machine(X + 1.2, 1.5, -10); kid((X - 0.1, -2.0, 0), 0, arms=(6, 6), swing=(86, 96), mouth=m); sword(RIGS[0]["arms"][1], (0, -0.12, -1.9*U), (90, 0, 0), 0.95); shield(None, (X - 0.62, -2.75, 1.1), 0.85)
scene_("venshield", venshield, ((4000.05, -6.2, 1.75), (4000.0, -1.4, 1.65), 45), "dusk", talks=True)
scene_("vendoom", venshield, ((4000.05, -6.2, 1.75), (4000.0, -1.4, 1.65), 45), "doom", talks=True)
def vencry(): X = 4000.0; street(X); machine(X + 1.3, 1.6, -10); g = rival((X, -1.6, -0.52), 0, arms=(30, 30), swing=(20, 20), legs=(-86, -86), mood="sad", mouth="open")
scene_("vencry", vencry, ((4000.1, -4.9, 1.2), (4000.0, -1.0, 1.12), 45), "dusk")
def vensoda(m=None): X = 4000.0; street(X); facing(kid, X - 0.95, -1.4, 62, (0, 60), (8, 4), mood="shock", mouth="open"); facing(rival, X + 0.75, -1.4, -52, (74, 74), (-8, -8), mood="sad", mouth="closed"); q = can(None, (X - 0.02, -1.95, 1.2), "8d4fd0", 1.5); rays(X - 0.02, -1.5, 1.2, "d9b0ff", 10, 0.42, 0.8); floaty(q, 1.2, 0.04)
scene_("vensoda", vensoda, ((4000.0, -6.0, 1.75), (3999.95, -1.2, 1.4), 46), "dusk")
def monster(X, y, s=1.0, mouth="closed"):                   # as big as a mountain, half asleep
    g = empty((X, y, 0), 0, scale=s); hide, dark, horn = noisy("4b3a78", "6a4fa3", 1.4, 0.9, bump=0.6), mat("2a1c4a", 0.8), mat("f0e2c0", 0.5); rig = {"root": g, "arms": [], "legs": [], "held": None, "head": None}
    block((7.0, 3.6, 5.6), hide, (0, 0.6, 2.4), g, bevel=0.5); h = empty((0, -0.4, 6.6), 0, g); rig["head"] = h; block((4.4, 3.2, 3.5), hide, (0, 0, 0), h, bevel=0.45); block((3.5, 0.3, 1.0), noisy("6a4fa3", "8468c4", 1.4, 0.9), (0, -1.6, -1.0), h, bevel=0.12)
    for sx in (-1, 1):
        rod((sx*1.5, 0, 1.5), (sx*2.4, -0.2, 2.6), 0.42, horn, h, r2=0.26); rod((sx*2.38, -0.2, 2.55), (sx*2.15, -0.5, 3.9), 0.27, horn, h, r2=0.02); block((1.1, 0.12, 0.62), mat("ffe14a", 0.4, emit=1.3), (sx*0.98, -1.62, 0.42), h, bevel=0.05); block((0.3, 0.16, 0.42), mat("1a1020", 0.4), (sx*0.9, -1.66, 0.34), h, bevel=0.03); block((1.3, 0.24, 0.42), hide, (sx*0.98, -1.66, 0.76), h, (0, sx*7, 0), 0.05)
        block((1.7, 1.9, 4.4), hide, (sx*4.1, -0.4, 2.6), g, (0, sx*-7, 0), 0.35)
    block((1.9 if mouth == "open" else 1.5, 0.14, 0.75 if mouth == "open" else 0.14), dark, (0, -1.78, -0.95), h, bevel=0.03); [box((0.26, 0.12, 0.34), horn, (sx*0.62, -1.84, -0.72), h, 0.01, (180, 0, 0), taper=(0.1, 1)) for sx in (-1, 1)]
    TICKS.append(lambda t: (setattr(h.location, "z", 6.6 + 0.12*wave(t)), setattr(h.rotation_euler, "x", 0.10 + 0.03*wave(t)))); return g
def venrise(): X = 4000.0; street(X, False); monster(X + 0.3, 13, 1.15); kid((X - 0.4, -1.5, 0), 180, arms=(30, 30)); machine(X + 1.7, 0.9, -14); TICKS.append(smoke([(X - 3 + 1.2*k, 9.5, 0.2) for k in range(6)], "6a2a35"))
scene_("venrise", venrise, ((4000.0, -6.6, 1.5), (4000.1, 3.0, 3.35), 36), "doom")
def vengiant(m): X = 4000.0; street(X, False); monster(X, 7.0, 1.0, m)
scene_("vengiant", vengiant, ((4000.3, -5.6, 3.2), (4000.0, 5.0, 5.5), 40), "doom", talks=True)

# ---------------------------------------------------------------- the king's left shoe
def shoeface(g, mood, mouth, y, z, s=1.0, rx=0):
    o = mesh([(-0.6*s, 0, -0.6*s), (0.6*s, 0, -0.6*s), (0.6*s, 0, 0.6*s), (-0.6*s, 0, 0.6*s)], [(0, 1, 2, 3)], decal(f"face_{mood}_{mouth}.png"), g, (0, y, z), (rx, 0, 0), smooth=False); o.visible_shadow = False; uv = o.data.uv_layers.new(name="UVMap")
    for i, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c_
def shoe(x, y, z=0.0, rz=0, c_="8f1d3f", mood="worried", mouth="closed", s=1.0, laces="tied"):
    """A royal shoe with a face on its toe. laces = tied, or undone and trailing on the floor."""
    g = empty((x, y, z), rz, scale=s); skin, gold, pale = cloth(c_), GOLD(), cloth("f7f2e8")
    block((1.5, 2.5, 0.26), mat("3a2618", 0.6), (0, 0, 0.13), g, bevel=0.08); block((1.52, 2.52, 0.08), gold, (0, 0, 0.3), g, bevel=0.03); block((1.4, 1.5, 1.35), skin, (0, -0.45, 0.98), g, bevel=0.26); block((1.4, 1.15, 1.95), skin, (0, 0.6, 1.28), g, bevel=0.16); block((1.5, 1.24, 0.28), pale, (0, 0.6, 2.28), g, bevel=0.1); block((1.0, 0.8, 0.1), mat("1c1016", 0.9), (0, 0.6, 2.42), g, bevel=0.03)
    for k in range(3): rod((-0.4, -0.55 + 0.32*k, 1.68 + 0.12*k), (0.4, -0.4 + 0.32*k, 1.68 + 0.12*k), 0.045, pale, g)
    if laces == "tied": [hoop((sx*0.24, -0.68, 1.78), 0.2, 0.045, pale, g) for sx in (-1, 1)]; ball(0.09, pale, (0, -0.7, 1.74), g, sub=3)
    else:
        for sx in (-1, 1): pts = [(sx*0.3, -0.6, 1.74), (sx*0.75, -1.0, 1.2), (sx*0.95, -1.4, 0.12), (sx*0.6, -1.9, 0.05), (sx*1.1, -2.3, 0.05)]; [rod(a, b_, 0.045, pale, g) for a, b_ in zip(pts, pts[1:])]
    shoeface(g, mood, mouth, -1.215, 0.98, 1.0); return g
def wiggle(g, big=1.0, turns=2): z = g.location.z; r0 = g.rotation_euler.z; TICKS.append(lambda t: (setattr(g.location, "z", z + 0.05*big*bounce(t, turns)), setattr(g.rotation_euler, "z", r0 + 0.05*big*wave(t)), setattr(g.rotation_euler, "y", 0.03*big*wave(t, turns))))
def palace(X): stone_hall(X, 9.0, 8.0)
def shome(m, mood="worried"): X = 4200.0; palace(X); wiggle(shoe(X, -1.2, 0, 8, mood=mood, mouth=m, laces="undone"))
scene_("shome", shome, ((4200.25, -5.6, 1.7), (4200.0, -1.0, 1.25), 45), "indoor", talks=True); scene_("shovote", shome, ((4200.2, -7.6, 2.1), (4200.0, -0.8, 0.75), 45), "indoor", talks=True)
def bedboy(X=4250.0):
    slab(6.4, 11, mat("8a6242", 0.7), X, -2.2); box((6.4, 0.2, 7.0), pattern("d9b88a", "siding"), (X, 2.4, 3.5), bevel=0); window(X - 1.5, 2.3, 2.3); lamp((X, -3.0, 3.2), 120, (1, 0.93, 0.8), 0.8)
def shoboy(): X = 4250.0; bedboy(X); box((2.3, 1.5, 0.5), wood_of("6f4426"), (X + 0.9, 1.2, 0.25), bevel=0.03); box((2.2, 1.4, 0.24), cloth("7fa8d9"), (X + 0.9, 1.2, 0.6), bevel=0.06); peasant((X - 0.35, -1.6, 0), 6, arms=(30, 30), mood="smug"); [rod(a, b_, 0.018, cloth("f7f2e8")) for f_ in (-0.5, -0.2) for a, b_ in (((X + f_, -1.98, 0.1), (X + f_ - 0.16, -2.2, 0.02)), ((X + f_, -1.98, 0.1), (X + f_ + 0.14, -2.25, 0.02)))]
scene_("shoboy", shoboy, ((4250.0, -5.8, 1.5), (4249.85, -0.8, 1.25), 45), "indoor")
def lion(x, y, rz=0):
    g = empty((x, y, 0), rz); fur, mane = cloth("e0a03c"), cloth("9a4f1e"); block((0.95, 1.5, 0.85), fur, (0, 0.5, 0.95), g, bevel=0.12); [block((0.28, 0.3, 0.6), fur, (sx*0.32, 0.5 + sy*0.5, 0.3), g, bevel=0.05) for sx in (-1, 1) for sy in (-1, 1)]; h = empty((0, -0.45, 1.6), 0, g)
    for k in range(14): a = TAU*k/14; box((0.42, 0.42, 0.55), mane, (0.62*math.cos(a), 0.1, 0.62*math.sin(a)), h, 0.06, (0, 90 - math.degrees(a), 0), taper=(0.4, 0.8))
    block((0.98, 0.7, 0.95), fur, (0, 0, 0), h, bevel=0.14); shoeface(h, "smug", "closed", -0.37, 0.04, 0.72); TICKS.append(lambda t: (setattr(h.rotation_euler, "z", 0.12*wave(t)), setattr(h.location, "z", 1.6 + 0.03*wave(t, 2)))); return g
def meadow(X): box((60, 60, 0.2), photo("grass", 2.6, "c9f09a"), (X, 12, -0.1), bevel=0); [voxel_tree(X + x, y) for x, y in ((-4.2, 6.5), (4.4, 7.5), (-6.5, 10), (6.8, 11))]; castle(X + 1.5, 24.0)
def sholion(): X = 4300.0; meadow(X); lion(X, -0.6, 12)
scene_("sholion", sholion, ((4300.2, -5.2, 1.5), (4300.0, -0.2, 1.35), 45), "day")
def shotree():
    X = 4300.0; meadow(X); rod((X, 0.2, 0), (X, 0.2, 2.4), 0.48, noisy("7a5231", "5d3c22", 7, 0.95, bump=0.6), r2=0.36, n=14)
    for dx, dz, q in ((0, 3.5, 1.35), (-1.05, 2.9, 0.9), (1.05, 3.0, 0.95), (0, 4.5, 0.9)): ball(q, noisy("4a9a35", "78bd4c", 5, 0.9, 0.35, 0.65, 0.5), (X + dx, 0.4, dz), None, (1, 1, 0.88), 2, 0.06, dx, smooth=False)
    g = empty((X, 0.2, 1.45)); shoeface(g, "happy", "closed", -0.47, 0, 0.85); pigeon((X - 1.15, -0.55, 3.0), 20, 1.6); pigeon((X + 1.05, -0.6, 3.15), -20, 1.6)
scene_("shotree", shotree, ((4300.2, -5.8, 1.8), (4300.0, 0.2, 2.25), 43), "day")
def shofoot():
    X = 4200.0; palace(X); wiggle(shoe(X, -1.0, 0, 6, mood="worried", mouth="open", laces="undone")); g = empty((X, -0.4, 3.5)); block((0.95, 1.7, 0.6), mat("f2cba6", 0.65), (0, -0.25, 0.3), g, bevel=0.16); block((0.95, 0.9, 4.5), mat("f2cba6", 0.65), (0, 0.3, 2.5), g, bevel=0.14); [ball(0.14 - 0.012*k, mat("f2cba6", 0.65), (-0.36 + 0.18*k, -1.08, 0.2), g, sub=3) for k in range(5)]; TICKS.append(lambda t: setattr(g.location, "z", 3.5 - 0.35*bounce(t)))
scene_("shofoot", shofoot, ((4200.3, -6.2, 1.9), (4200.0, -0.6, 2.35), 41), "indoor")
def shodark():
    X = 4400.0; box((8, 0.2, 8), cloth("2a0f18"), (X, 1.5, 2), bevel=0); slab(8, 8, mat("1c0a10", 0.9), X, -1); g = empty((X, 0.0, 1.6)); shoeface(g, "sad", "closed", 0, 0, 1.5); lamp((X, -2.2, 2.0), 34, (1, 0.8, 0.7), 0.5); TICKS.append(smoke([(X - 1.2 + 0.5*k, 0.5, 0.2) for k in range(6)], "7a9a3c"))
scene_("shodark", shodark, ((4400.0, -4.2, 1.7), (4400.0, 0.0, 1.65), 46), "blackout")
def pair(m, X=4200.0): palace(X); wiggle(shoe(X - 0.95, -0.7, 0, 16, mood="worried", mouth="closed", laces="undone", s=0.95)); wiggle(shoe(X + 0.95, -0.7, 0, -14, mood="smug", mouth=m, s=0.95), 0.6)
scene_("shopair", pair, ((4200.1, -8.8, 2.0), (4200.0, -0.6, 1.25), 45), "indoor", talks=True)
def shopal(m): X = 4200.0; palace(X); wiggle(shoe(X, -1.2, 0, -8, mood="smug", mouth=m), 0.6)
scene_("shopal", shopal, ((4199.8, -5.6, 1.7), (4200.0, -1.0, 1.25), 45), "indoor", talks=True)
def shoplead(m): X = 4200.0; palace(X); wiggle(shoe(X, -1.2, 0, -8, mood="sad", mouth=m), 0.6)
scene_("shoplead", shoplead, ((4199.8, -5.2, 1.7), (4200.0, -1.0, 1.2), 47), "indoor", talks=True)
def shostairs(close=False, letter=True):
    X = 4500.0; box((9, 0.3, 14), rock("9b95a3"), (X, 9.0, 1), bevel=0)
    for k in range(18): box((5.0, 0.62, 0.36), rock("b3adb9"), (X, -1.2 - 0.6*k, -0.18 - 0.34*k), bevel=0.02); box((1.9, 0.64, 0.37), cloth("a8142b"), (X, -1.2 - 0.6*k, -0.17 - 0.34*k), bevel=0.02)
    box((5.0, 9.6, 0.36), tiles_floor("8f8894", 0.9, 0.9, 0.014, 0.6, 0.5), (X, 3.9, -0.18), bevel=0); box((1.9, 9.6, 0.03), cloth("a8142b"), (X, 3.9, 0.02), bevel=0); [torch(X + s*2.2, 8.7, 2.6) for s in (-1, 1)]
    king((X, 0.2, 0), 0, arms=(14, 14), swing=(48, 48), mood="smug", mouth="closed"); [(block((1.08*U, 1.36*U, 0.62*U), cloth("8f1d3f"), (0, -0.1*U, -1.72*U), leg, bevel=0.05), block((1.12*U, 1.4*U, 0.09*U), GOLD(), (0, -0.1*U, -1.95*U), leg, bevel=0.01)) for leg in RIGS[0]["legs"]]
    if letter: block((0.56, 0.05, 0.62), cloth("f3e6c6"), (X, -0.62, 0.98), None, (24, 0, 0), 0.01); [block((0.4, 0.02, 0.03), mat("6b5a45", 0.9), (X, -0.66 + 0.045*k, 0.84 + 0.1*k), None, (24, 0, 0), 0) for k in range(4)]
    foot = X - 0.15; [rod(a, b_, 0.022, cloth("f7f2e8")) for a, b_ in (((foot, -0.05, 0.12), (foot - 0.3, -0.35, 0.02)), ((foot - 0.3, -0.35, 0.02), (foot - 0.12, -0.62, 0.02)), ((foot, -0.05, 0.12), (foot + 0.28, -0.4, 0.02)), ((foot + 0.28, -0.4, 0.02), (foot + 0.5, -0.6, 0.02)))]
    if not close: TICKS.append(lambda t: move(RIGS[0], bob=0.03*bounce(t, 2), legs=(16*wave(t), -16*wave(t)), head=(9, 0, 0)))
scene_("shostairs", shostairs, ((4500.8, -6.0, 0.75), (4500.0, 0.2, 0.62), 45), "indoor"); scene_("sholaces", lambda: shostairs(True), ((4500.35, -2.1, 0.55), (4499.95, 0.1, 0.1), 46), "indoor")
def shohold(): X = 4200.0; palace(X); g = shoe(X, -1.2, 0, 4, mood="sad", mouth="open", laces="undone"); TICKS.append(lambda t: (setattr(g.location, "x", X + 0.03*wave(t, 14)), setattr(g.rotation_euler, "x", 0.05 + 0.03*wave(t, 9)))); [ball(0.09, mat("9fdcff", 0.1, emit=0.3), (X + sx*(0.95 + 0.1*k), -1.9, 1.5 + 0.35*k), None, (0.8, 0.8, 1.3), 2) for sx in (-1, 1) for k in range(2)]
scene_("shohold", shohold, ((4200.15, -4.6, 1.55), (4200.0, -1.0, 1.15), 47), "indoor")
def shotie(): shostairs(True, False); r_ = RIGS[0]; r_["root"].rotation_euler.x = math.radians(16); r_["root"].location.z = -0.05; r_["arms"][0].rotation_euler.x = r_["arms"][1].rotation_euler.x = math.radians(-70); r_["head"].rotation_euler.x = math.radians(26)
scene_("shotie", shotie, ((4500.7, -5.0, 1.25), (4500.0, 0.0, 0.85), 44), "indoor")
def shoglow(m): X = 4200.0; palace(X); wiggle(shoe(X, -0.9, 0.35, 6, mood="happy", mouth=m)); rays(X, 0.6, 1.7, "fff0a8", 16, 1.5, 3.2); lamp((X, -2.6, 1.4), 90, (1, 0.9, 0.5), 0.6)
scene_("shoglow", shoglow, ((4200.2, -6.2, 1.8), (4200.0, -0.6, 1.6), 44), "indoor", talks=True)

# ---------------------------------------------------------------- the school of grades
def student(loc, rz=0, who="kid", **k):
    shirt, hair = {"kid": ("24304a", "5a331b"), "nova": ("24304a", "7fc4ff"), "a": ("24304a", "24190f"), "b": ("24304a", "e7b842"), "c": ("24304a", "b5532a"), "d": ("24304a", "e86fa2")}[who]; up = k.pop("hair_up", 1.8 if who == "nova" else 1.0)
    g = r6(loc, rz, shirt, "3a4668", hair, mood=k.pop("mood", "smug"), hair_up=up, **k); block((0.3*U, 0.1*U, 1.0*U), cloth("d3142d"), (0, -0.6*U, 3.3*U), g, bevel=0.01); return g
def aura(X, y, z=0.0, c_="7fd4ff", n=14, r_=0.75):
    made = [(rod((0, 0, 0), (0, 0, 0.55), 0.05, mat(c_, 0.4, emit=1.5), r2=0.004, n=8), TAU*k/n, (k*0.37) % 1) for k in range(n)]
    def go(t):
        for o, a, late in made: q = (2*t + late) % 1; o.location = (X + r_*math.cos(a), y + r_*0.7*math.sin(a), z + 2.1*q); o.scale = (1 - q*0.7,)*3
    go(0); TICKS.append(go); lamp((X, y - 1.2, z + 1.2), 40, tuple(rgb(c_))[:3], 0.4)
def classroom(X):
    slab(8, 12, mat("b98a5a", 0.7), X, -2); box((8, 0.2, 6.5), mat("efe6d2", 0.9), (X, 3.0, 3.25), bevel=0); box((4.4, 0.12, 1.7), wood_of("a86f3c"), (X, 2.86, 2.1), bevel=0.02); box((4.2, 0.14, 1.5), mat("24543f", 0.8), (X, 2.84, 2.1), bevel=0); [see_through(box((0.2, 12, 6.5), mat("efe6d2", 0.9), (X + s*4.0, -2, 3.25), bevel=0)) for s in (-1, 1)]; lamp((X, -2.5, 4.0), 150, (1, 0.96, 0.88), 1.0)
    for s in (-1, 1): window(X + s*3.05, 2.88, 2.3, w=1.0, h=1.5)
def chalk(X, text_segs=None): [block((w, 0.03, 0.035), mat("f4f4ea", 0.9), (X + x, 2.75, z), None, bevel=0) for x, z, w in ((-1.3, 2.55, 1.0), (-1.2, 2.3, 1.2), (-1.4, 2.05, 0.8), (1.0, 2.5, 1.3), (1.1, 2.2, 0.9))]
def grame(m): X = 4600.0; classroom(X); chalk(X); student((X, -2.2, 0), 5, arms=(22, 40), mood="shock", mouth=m)
scene_("grame", grame, ((4600.15, -5.3, 1.6), (4600.0, -2.0, 1.55), 48), "indoor", talks=True); scene_("gravote", grame, ((4600.1, -6.6, 1.75), (4600.0, -1.0, 1.25), 48), "indoor", talks=True)
def island(X, y, z, tilt=0.0):
    """The school, on a rock in the sky."""
    g = empty((X, y, z)); g.rotation_euler.y = math.radians(tilt); block((9.5, 7, 0.6), photo("grass", 2.6, "c9f09a"), (0, 0, 0), g, bevel=0.2); p = random.Random(2)
    for k in range(5): block((8.6 - 1.75*k, 6.2 - 1.2*k, 0.9), noisy("7a6a78", "94839a", 1.6, 0.95, bump=0.6), (p.uniform(-.2, .2), 0, -0.65 - 0.82*k), g, (0, 0, p.uniform(-8, 8)), 0.14)
    wall = pattern("f0e0c4", "siding"); block((6.4, 2.4, 2.7), wall, (0, 0.8, 1.6), g, bevel=0.03); block((2.0, 2.7, 3.9), wall, (0, 0.7, 2.2), g, bevel=0.03); block((6.7, 2.7, 0.24), pattern("3f5fa9", "tiles"), (0, 0.8, 3.05), g, bevel=0.03); rod((0, 0.7, 4.1), (0, 0.7, 5.6), 1.5, pattern("3f5fa9", "tiles"), g, r2=0.03, n=4); rod((0, -0.7, 3.3), (0, -0.62, 3.3), 0.5, mat("ffffff", 0.4), g, n=32); block((0.05, 0.05, 0.36), mat("23252e", 0.5), (0, -0.74, 3.46), g, bevel=0); block((0.28, 0.05, 0.05), mat("23252e", 0.5), (0.12, -0.74, 3.3), g, bevel=0); block((0.9, 0.12, 1.4), mat("7a3f22", 0.6), (0, -0.7, 1.0), g, bevel=0.02)
    for sx in (-1, 1):
        for k in range(2): [block((0.62, 0.1, 0.6), mat("8fc6ea", 0.08, 0.3), (sx*(1.6 + 0.95*k), -0.42, zz), g, bevel=0.01) for zz in (1.05, 2.15)]
        for q in ((3.9, 1.0), (3.6, -2.0)): ball(0.6, noisy("4a9a35", "78bd4c", 5, 0.9, 0.35, 0.65, 0.5), (sx*q[0], q[1], 1.25), g, None or (1, 1, 1), 2, 0.06, sx, smooth=False); rod((sx*q[0], q[1], 0.2), (sx*q[0], q[1], 1.0), 0.09, mat("6b4a2b", 0.9), g)
    return g
def puffy(X, spots): [ball(q*s, mat("ffffff", 0.95, emit=0.12), (X + x + dx*s, y, z + dz*s), None, (1.25, 0.9, 0.75), 3) for x, y, z, s in spots for dx, dz, q in ((0, 0, 1.0), (-1.0, -0.2, 0.7), (1.0, -0.15, 0.75), (0.4, 0.4, 0.7))]
SKY_ = ((-4.5, 8, -3.2, 1.3), (5.0, 9, -1.0, 1.5), (-5.5, 13, 5.5, 1.4), (3.5, 5, -5.2, 1.2), (6.5, 15, 8.5, 1.6))
def grasky(): X = 4700.0; g = island(X, 7, 0); puffy(X, SKY_); TICKS.append(lambda t: setattr(g.location, "z", 0.16*wave(t)))
scene_("grasky", grasky, ((4700.5, -8.5, 1.2), (4700.0, 6.0, 1.0), 33), "day")
def yard(X): box((60, 60, 0.2), photo("grass", 2.6, "c9f09a"), (X, 12, -0.1), bevel=0); island(X, 13, 0.0); puffy(X, ((-6, 18, 8, 1.4), (6, 20, 9.5, 1.5)))
def grafly():
    X = 4800.0; yard(X); [(lambda q: (setattr(q.rotation_euler, "x", math.radians(28)), setattr(q.rotation_euler, "y", math.radians(tilt))))(student((X + x, y, z), rz, who, arms=(80, 80), legs=(-24, -10), mood="happy", mouth="open")) for x, y, z, rz, who, tilt in ((-0.75, -0.8, 1.55, 10, "b", -8), (0.85, 0.2, 2.35, -10, "d", 10), (-0.2, 2.2, 3.2, 0, "c", 4))]; drift(RIGS, 1, 0.12, 6)
scene_("grafly", grafly, ((4800.1, -6.6, 1.3), (4800.0, 0.4, 2.45), 41), "day")
def graspoon(): X = 4600.0; classroom(X); chalk(X); student((X, -2.1, 0), 0, "a", arms=(6, 6), swing=(0, 100), mood="shock", mouth="closed"); g = empty((X + 0.36, -2.72, 1.42), 0, None, 1.3); rod((0, 0, 0), (0, 0, 0.3), 0.025, mat("d8dde6", 0.2, 0.85), g); rod((0, 0, 0.29), (0.14, 0, 0.44), 0.025, mat("d8dde6", 0.2, 0.85), g); ball(0.085, mat("d8dde6", 0.2, 0.85), (0.2, 0, 0.5), g, (1, 0.35, 1.2), 3)
scene_("graspoon", graspoon, ((4600.2, -5.5, 1.65), (4600.12, -2.0, 1.55), 46), "indoor")
def granova(m, X=4600.0): classroom(X); chalk(X); student((X, -2.1, 0.25), -4, "nova", arms=(26, 26), mouth=m); aura(X, -2.0)
scene_("granova", granova, ((4599.9, -5.6, 1.75), (4600.0, -2.0, 1.75), 46), "indoor", talks=True)
def paper(X, y, z, grade, s=1.0):
    g = empty((X, y, z), 0, None, s); block((1.5, 0.04, 2.0), mat("fbfaf4", 0.8), (0, 0, 0), g, bevel=0.01); [block((1.1 if k % 3 else 0.8, 0.05, 0.03), mat("9aa3b8", 0.9), (-0.05, -0.005, 0.25 - 0.17*k), g, bevel=0) for k in range(7)]
    red = mat("e0202c", 0.6)
    if grade == 0: hoop((0.32, -0.04, 0.62), 0.24, 0.042, red, g)
    else: rod((-0.05, -0.04, 0.4), (-0.05, -0.04, 0.84), 0.04, red, g); hoop((0.2, -0.04, 0.62), 0.17, 0.04, red, g); hoop((0.55, -0.04, 0.62), 0.17, 0.04, red, g)
    return g
def grapaper(): X = 4600.0; classroom(X); g = paper(X, -1.6, 1.7, 0, 1.15); TICKS.append(lambda t: setattr(g.rotation_euler, "z", 0.08*wave(t)))
scene_("grapaper", grapaper, ((4600.15, -6.3, 1.75), (4600.0, -1.0, 1.72), 45), "indoor")
def gralaugh(mood="happy", mouth="open"):
    X = 4600.0; classroom(X); chalk(X); [(desk(X + x, y - 0.75), student((X + x, y, 0), rz, who, arms=(30, 30), mood=mood, mouth=mouth)) for x, y, rz, who in ((-1.0, -1.0, 6, "a"), (0.05, -1.5, 0, "b"), (1.05, -1.0, -6, "d"), (-0.55, 0.8, 3, "c"), (0.6, 0.8, -3, "a"))]
    if mood == "happy": hop(RIGS, 5, 0.05, 10)
scene_("gralaugh", gralaugh, ((4600.05, -6.2, 1.8), (4600.0, -0.6, 1.45), 43), "indoor")
def grateach(m): X = 4600.0; classroom(X); chalk(X); teacher((X, -2.0, 0), -5, arms=(120, 40), mood="shock", mouth=m)
scene_("grateach", grateach, ((4600.0, -5.2, 1.65), (4600.0, -1.8, 1.55), 48), "indoor", talks=True)
def grasum(): X = 4600.0; box((9, 0.2, 9), wood_of("a86f3c"), (X, 0.3, 2), bevel=0); box((5.6, 0.2, 7.2), mat("24543f", 0.85), (X, 0.2, 1.8), bevel=0); w = mat("f4f4ea", 0.9)
def chalksum():
    """10, and my 0 behind it: 100."""
    grasum(); X = 4600.0; w, mine = mat("f4f4ea", 0.9), mat("ffd23c", 0.9)
    rod((X - 1.0, 0.05, 2.1), (X - 1.0, 0.05, 2.75), 0.05, w); hoop((X - 0.42, 0.05, 2.42), 0.32, 0.05, w); hoop((X + 0.85, 0.05, 2.42), 0.32, 0.06, mine); [rod(a, b_, 0.04, mine) for a, b_ in (((X + 0.4, 0.05, 2.42), (X + 0.08, 0.05, 2.42)), ((X + 0.08, 0.05, 2.42), (X + 0.2, 0.05, 2.54)), ((X + 0.08, 0.05, 2.42), (X + 0.2, 0.05, 2.3)))]
    [rod((X - 1.35, 0.05, z), (X - 0.95, 0.05, z), 0.045, w) for z in (1.1, 0.88)]; rod((X - 0.55, 0.05, 0.62), (X - 0.55, 0.05, 1.36), 0.06, w); hoop((X + 0.05, 0.05, 1.0), 0.36, 0.06, w); hoop((X + 0.86, 0.05, 1.0), 0.36, 0.07, mine)
scene_("grasum", chalksum, ((4600.15, -9.4, 1.65), (4600.05, 0.0, 1.62), 45), "indoor")
def principal(loc, rz=0, **k): g = r6(loc, rz, "5a3f8f", "3a2a5c", "f4f4f8", mood=k.pop("mood", "smug"), **k); block((1.0*U, 0.22*U, 1.1*U), cloth("f4f4f8"), (0, -0.62*U, -0.9*U), RIGS[-1]["head"], bevel=0.05); block((2.4*U, 0.16*U, 3.4*U), cloth("43306e"), (0, 0.72*U, 2.3*U), g, bevel=0.03); return g
def graboss(): X = 4650.0; stone_hall(X); principal((X, -1.4, 0.35), 0, arms=(150, 150), mouth="closed"); aura(X, -1.3, 0, "c49aff", 18, 0.95)
scene_("graboss", graboss, ((4650.1, -6.0, 1.7), (4650.0, -0.6, 1.75), 44), "indoor")
def bent(loc, s_=1.0, parent=None, turn=0): g = empty(loc, turn, parent, s_); m = mat("d8dde6", 0.2, 0.85); rod((0, 0, -0.15), (0, 0, 0.15), 0.025, m, g); rod((0, 0, 0.14), (0.15, 0, 0.28), 0.025, m, g); ball(0.085, m, (0.21, 0, 0.34), g, (1, 0.35, 1.2), 3); return g
def seats(X, who, k_kid, k_who): classroom(X); chalk(X); desk(X - 0.62, -2.0); desk(X + 0.62, -2.0); student((X - 0.62, -1.25, 0), 14, **k_kid); student((X + 0.62, -1.25, 0), -14, who, **k_who)
def graseat(): seats(4600.0, "a", {"arms": (12, 12), "mood": "sad", "mouth": "closed"}, {"arms": (12, 24), "mood": "happy", "mouth": "closed"})
scene_("graseat", graseat, ((4600.05, -5.9, 1.85), (4600.0, -1.2, 1.35), 45), "indoor")
def graspoons():
    X = 4600.0; classroom(X); chalk(X); student((X, -1.5, 0), 0, "a", arms=(130, 130), mood="shock", mouth="open"); aura(X, -1.4); p = random.Random(9); made = [(bent((X + 1.75*math.cos(TAU*k/16)*p.uniform(0.75, 1.1), -1.4 + p.uniform(-0.9, 0.9), 1.75 + 1.45*math.sin(TAU*k/16)*p.uniform(0.7, 1.05)), p.uniform(0.9, 1.6), None, p.uniform(-40, 40)), k/16) for k in range(16)]; base = [o.location.z for o, _ in made]
    TICKS.append(lambda t: [(setattr(o.location, "z", z + 0.09*wave(t, 1, late)), setattr(o.rotation_euler, "y", 0.4*wave(t, 1, late + .2))) for (o, late), z in zip(made, base)])
scene_("graspoons", graspoons, ((4600.05, -6.2, 1.75), (4600.0, -1.0, 1.7), 44), "indoor")
def grafriends():
    X = 4600.0; classroom(X); chalk(X); student((X, -2.0, 0), 0, arms=(20, 20), mood="shock", mouth="closed"); [student((X + x, y, 0), rz, who, arms=(60, 120) if x > 0 else (120, 60), mood="happy", mouth="open") for x, y, rz, who in ((-0.95, -1.5, 28, "b"), (0.95, -1.5, -28, "d"), (-1.25, -0.3, 24, "c"), (1.25, -0.3, -24, "a"), (0.0, 0.2, 0, "b"))]; hop(RIGS[1:], 4, 0.09, 10)
scene_("grafriends", grafriends, ((4600.05, -6.0, 1.8), (4600.0, -1.0, 1.5), 44), "indoor")
def granear(): seats(4600.0, "nova", {"arms": (12, 12), "mood": "shock", "mouth": "closed"}, {"arms": (12, 24)})
scene_("granear", granear, ((4600.05, -5.9, 1.85), (4600.0, -1.2, 1.35), 45), "indoor")
def grarocket():
    X = 4800.0; yard(X); g = student((X + 0.5, 6.0, 7.0), 0, "nova", arms=(160, 160), legs=(8, -8), mood="shock", mouth="open"); aura(X + 0.5, 6.0, 7.0); [ball(0.42 + 0.09*k, mat("ffffff", 0.95, emit=0.15), (X + 0.5 + 0.12*math.sin(k*2), 6.2 + 0.3*k, 6.3 - 0.62*k), None, sub=3) for k in range(7)]; drift(RIGS, 3, 0.12, 5, 8)
scene_("grarocket", grarocket, ((4800.1, -6.0, 1.6), (4800.2, 6.0, 5.1), 38), "day")
def graspace():
    X = 4700.0; g = island(X, 7, 0); p = random.Random(5); [ball(p.uniform(0.05, 0.13), mat("ffffff", 0.5, emit=5), (X + p.uniform(-24, 24), 48, p.uniform(-22, 28)), None, sub=1) for _ in range(110)]; ball(7.5, noisy("3f8fd9", "6fc46a", 0.28, 0.8, 0.42, 0.56), (X - 5.5, 40, -13.5), None, sub=4); ball(1.7, noisy("d9dbe2", "a9adba", 1.2, 0.9), (X + 7.0, 42, 13.5), None, sub=4)
    TICKS.append(lambda t: (setattr(g.location, "z", 0.2*wave(t)), setattr(g.rotation_euler, "y", 0.07*wave(t)))); TICKS.append(smoke([(X - 2.6 + 1.3*k, 5.5, -5.4) for k in range(5)], "b9a8ff", -1))
scene_("graspace", graspace, ((4700.5, -8.5, 0.8), (4700.0, 6.0, 0.8), 33), "space")
def gratilt(m): X = 4600.0; classroom(X); chalk(X); student((X, -2.1, 0), 4, arms=(128, 128), splay=12, mood="shock", mouth=m); TICKS.append(lambda t: move(RIGS[0], bob=0.02*wave(t, 9), body=(0, 3*wave(t, 6), 0), left=(0, 9*wave(t, 5)), right=(0, 9*wave(t, 5))))
scene_("gratilt", gratilt, ((4600.1, -5.0, 1.55), (4600.0, -1.8, 1.6), 47), "indoor", talks=True)
def grabeside(): X = 4600.0; classroom(X); chalk(X); student((X - 0.75, -1.8, 0), 10, arms=(16, 16), mood="shock", mouth="closed"); principal((X + 0.7, -1.7, 0.2), -10, arms=(150, 150), mood="shock", mouth="open"); aura(X + 0.7, -1.6, 0, "c49aff", 18, 0.8)
scene_("grabeside", grabeside, ((4600.05, -6.2, 1.8), (4600.0, -1.2, 1.6), 44), "indoor")

# ================================================================ second parts
def tiny_crown(loc, parent, s): g = empty(loc, 0, parent, s); crown(g, 0, 1.0); return g
def kknightking(): X = 2000.0; stone_hall(X); throne(X, 1.6); sitting(knight, X, 1.42, 0.33, 0, "3f5f9a", arms=(26, 26), mood="smug", mouth="closed"); crown(RIGS[0]["head"], 1.15)
scene_("kknightking", kknightking, ((2000.15, -4.4, 1.95), (2000.0, 1.2, 1.8), 46), "indoor")
def kchick(): X = 2000.0; stone_hall(X); throne(X, 1.6); b = bird(X, 1.4, 0.8, 1.0, -10); tiny_crown((0, -0.32, 1.16), b, 0.42); TICKS.append(lambda t: (setattr(b.rotation_euler, "z", -0.17 + 0.12*wave(t)), setattr(b.location, "z", 0.8 + 0.03*bounce(t, 4))))
scene_("kchick", kchick, ((2000.15, -3.6, 1.7), (2000.0, 1.2, 1.6), 46), "indoor")
def kfree(): X = 2200.0; box((60, 60, 0.2), photo("grass", 2.6, "c9f09a"), (X, 12, -0.1), bevel=0); box((2.6, 26, 0.05), tiles_floor("b8a888", 0.7, 0.5, 0.02, 0.6, 0.8), (X, 0, 0.02), bevel=0); castle(X); voxel_tree(X - 4.3, 6.5); voxel_tree(X + 4.6, 5.5); peasant((X, -1.4, 0), 4, arms=(150, 150), mood="happy", mouth="open"); hop(RIGS, 4, 0.16, 16)
scene_("kfree", kfree, ((2200.15, -5.8, 1.35), (2200.0, 1.0, 1.95), 41), "day")
def two_thrones(hen):
    X = 2000.0; stone_hall(X, 9.0); throne(X - 1.15, 1.7); g = throne(X + 1.15, 1.7); g.scale = (1.25, 1.25, 1.25)
    if hen: b = bird(X - 1.15, 1.5, 0.8, 0.95, 6); tiny_crown((0, -0.32, 1.16), b, 0.42)
    else: sitting(knight, X - 1.15, 1.52, 0.33, 6, "3f5f9a", arms=(26, 26), mood="shock", mouth="closed"); crown(RIGS[0]["head"], 1.15)
    sitting(king, X + 1.15, 1.42, 0.5, -6, arms=(28, 28), mood="happy", mouth="closed")
scene_("ktwo", lambda: two_thrones(False), ((2000.0, -6.8, 2.1), (2000.0, 1.0, 1.95), 42), "indoor"); scene_("ktwohen", lambda: two_thrones(True), ((2000.0, -6.8, 2.1), (2000.0, 1.0, 1.95), 42), "indoor")

def pheavy():
    X = 2300.0; planet_set(X); g = astronaut((X - 0.1, -2.2, 0.32), 0, arms=(92, 92), mood="shock", mouth="open"); g.rotation_euler.x = math.radians(84); g.scale = (1.12, 1.12, 0.8)
    for k, (x, y, rz) in enumerate(((-1.35, -0.6, 24), (1.25, -0.5, -22), (0.1, 0.9, 4))): h_, s_ = SKINS[k]; q = alien((X + x, y, 0.32), 0, h_, s_, arms=(92, 92), mood="happy", mouth="open"); q.rotation_euler = (math.radians(84), 0, math.radians(rz)); q.scale = (1.12, 1.12, 0.8)
    TICKS.append(lambda t: [setattr(RIGS[k]["head"].rotation_euler, "x", 0.10*wave(t, 4, 0.2*k) - 1.3) for k in range(4)])
    for r_ in RIGS: r_["head"].rotation_euler.x = -1.3
scene_("pheavy", pheavy, ((2300.0, -7.4, 2.9), (2300.0, -1.6, 0.45), 40), "planet")

def hdinner(): X = 2500.0; lobby(X); dinner(X, -0.6); manager((X + 0.98, 0.45, 0), -30, arms=(6, 6), swing=(24, 24), mood="happy", mouth="open"); gentleman((X - 0.98, 0.45, 0), 30, arms=(6, 6), swing=(24, 24), mouth="closed")
scene_("hdinner", hdinner, ((2500.0, -6.0, 1.95), (2500.0, 0.0, 1.45), 44), "hotel")
def hsmile(m): X = 2500.0; lobby(X); manager((X, -2.2, 0), -5, arms=(16, 30), mood="happy", mouth=m)
scene_("hsmile", hsmile, ((2500.0, -5.0, 1.62), (2500.0, -2.0, 1.56), 49), "hotel", talks=True)
def hflood():
    X = 2620.0; closed13(X, 64); p = random.Random(3)
    for k in range(34):
        q = p.random(); c_ = p.choice(SHIRTS); at = (X + 0.15 + p.uniform(-0.75, 0.85)*(0.7 + q), 0.7 - 2.4*q, 0.16 + (1 - q)*p.uniform(0, 1.9)); spin = (p.uniform(-40, 40), p.uniform(-40, 40), p.uniform(0, 90)); kind = p.random()
        if kind < 0.4: block((0.42, 0.3, 0.28), wood_of(p.choice(("a86f3c", "7a3f22", "5b3420"))), at, None, spin, 0.03)
        elif kind < 0.7: ball(0.19, cloth(c_), at, None, (1, 1, 0.9), 2)
        else: block((0.36, 0.26, 0.09), cloth(c_), at, None, spin, 0.01)
    umbrella(X + 0.75, -0.7, 0.9, "d3453d", (30, 34, 0)); umbrella(X - 0.6, -1.1, 0.6, "f0a72c", (18, -52, 0)); bear(X + 0.35, -1.75, 0.0, 0.7, 14); orbs(X, ((-0.7, -0.6, 2.2), (0.9, -0.3, 2.6), (0.2, -1.0, 2.9), (-1.2, -1.2, 1.4), (1.3, -1.3, 1.6)))
scene_("hflood", hflood, ((2620.2, -5.6, 1.75), (2620.0, 0.4, 1.4), 43), "hotel")

def venmoon():
    X = 4000.0; street(X, False); kid((X - 0.5, -1.5, 0), 180, arms=(40, 40)); machine(X + 1.7, 0.9, -14); g = empty((X + 0.2, 34, 15.5)); ball(6.4, noisy("e8e2d0", "c9c0a8", 0.35, 0.9, bump=0.5), (0, 0, 0), g, sub=4); [ball(q, noisy("bdb49b", "a89f87", 0.6, 0.95), (x, -math.sqrt(max(1, 6.4**2 - x*x - z*z)) + q*0.55, z), g, (1, 0.4, 1), 3) for x, z, q in ((-3.6, 2.9, 1.0), (3.4, -3.4, 1.2), (3.9, 2.6, 0.7), (-3.2, -3.6, 0.8))]
    lids = []
    for s in (-1, 1): ball(1.35, mat("ffffff", 0.4, emit=0.5), (s*2.0, -5.5, 0.7), g, (1, 0.5, 0.9), 3); ball(0.62, mat("1a1020", 0.3), (s*1.85, -6.25, 0.55), g, (1, 0.5, 1), 3); lids.append(ball(1.5, noisy("d6cfba", "bdb49b", 0.6, 0.95), (s*2.0, -5.45, 1.75), g, (1, 0.62, 0.62), 3))
    block((2.6, 0.5, 0.34), mat("5b5340", 0.9), (0, -6.0, -2.4), g, bevel=0.12); TICKS.append(lambda t: ([setattr(o.location, "z", 1.75 + 0.22*wave(t)) for o in lids], setattr(g.rotation_euler, "z", 0.05*wave(t))))
scene_("venmoon", venmoon, ((4000.0, -6.6, 1.5), (4000.1, 6.0, 4.6), 34), "blackout")

def thief(loc, rz=0, **k):
    g = r6(loc, rz, "f1ece0", "23252e", "151112", mood=k.pop("mood", "smug"), **k); h = RIGS[-1]["head"]; ink_ = cloth("23252e")
    for z in (2.35, 2.85, 3.35): block((2.04*U, 1.04*U, 0.24*U), ink_, (0, 0, z*U), g, bevel=0.01)
    for sx in (-1, 1): block((0.56*U, 0.06*U, 0.46*U), mat("15161c", 0.6), (sx*0.31*U, -0.6*U, 0.12*U), h, bevel=0.01); [block((0.2*U, 0.05*U, 0.2*U), mat("ffffff", 0.4), (sx*0.31*U, -0.635*U, 0.12*U), h, bevel=0.005), block((0.1*U, 0.05*U, 0.13*U), mat("15161c", 0.4), (sx*0.31*U + 0.02, -0.65*U, 0.12*U), h, bevel=0)]
    return g
def shothief(m): X = 4200.0; palace(X); thief((X, -2.1, 0), -5, arms=(24, 128), mouth=m); crown(RIGS[-1]["head"], 1.05)
scene_("shothief", shothief, ((4200.05, -5.2, 1.7), (4200.0, -1.8, 1.65), 47), "indoor", talks=True)

def graflip():
    X = 4800.0; box((60, 60, 0.2), photo("grass", 2.6, "c9f09a"), (X, 12, -0.1), bevel=0); g = island(X, 9, 5.45); g.rotation_euler.y = math.radians(180); puffy(X, ((-6.5, 18, 10, 1.4), (6.5, 20, 12.5, 1.5))); [voxel_tree(X + x, y) for x, y in ((-5.4, 4.5), (5.6, 5.5))]
    TICKS.append(lambda t: setattr(g.rotation_euler, "y", math.radians(180 + 1.6*wave(t)))); TICKS.append(smoke([(X - 3 + 1.2*k, 5.2, 0.1) for k in range(6)], "cfc4a8"))
scene_("graflip", graflip, ((4800.4, -8.0, 2.2), (4800.0, 6.0, 4.0), 34), "day")

# ---------------------------------------------------------------- pictures that second parts asked for
def kegg(): X = 2000.0; stone_hall(X); throne(X, 1.6); b = bird(X - 0.12, 1.42, 0.8, 0.95, -14); tiny_crown((0, -0.32, 1.16), b, 0.42); ball(0.17, mat("fdf3e0", 0.35), (X + 0.3, 1.12, 0.98), None, (1, 1, 1.3), 4); TICKS.append(lambda t: setattr(b.rotation_euler, "z", -0.24 + 0.14*wave(t)))
scene_("kegg", kegg, ((2000.15, -3.0, 1.6), (2000.02, 1.2, 1.42), 47), "indoor")
def pgcrash():
    X = 2300.0; planet_set(X); rocket(X + 0.85, 2.2, 62); g = gork((X - 0.35, -0.3, 0.55), 0, arms=(120, 100), legs=(30, -20), splay=16, mood="shock", mouth="open"); g.rotation_euler = (math.radians(20), math.radians(48), 0); TICKS.append(smoke([(X + 0.3 + 0.35*k, 1.4, 0.3) for k in range(6)]))
scene_("pgcrash", pgcrash, ((2300.0, -6.8, 1.7), (2300.2, 0.8, 1.55), 42), "planet")
def ghostly(rig, alpha=0.32):
    """Somebody who is being forgotten: his own see-through copies of what he is made of."""
    for o in family(rig["root"]):
        if o.type != "MESH" or not o.data.materials: continue
        m = o.data.materials[0].copy(); m.name = "ghost"; m.surface_render_method = "DITHERED"; b = m.node_tree.nodes.get("Principled BSDF")
        if b and not b.inputs["Alpha"].is_linked: b.inputs["Alpha"].default_value = alpha
        o.data.materials[0] = m; o.visible_shadow = False
def hpair():
    hhall(); g = RIGS[0]["root"]; g.rotation_euler.z = math.radians(16); g.location.x -= 0.45; g.location.y = -0.6; gentleman((2600.62, -0.5, 0), -8, arms=(6, 6), swing=(20, -20), mood="sad", mouth="closed"); ghostly(RIGS[1]); TICKS.append(lambda t: [move(r_, bob=0.03*bounce(t, 4, 0.2*k), legs=(24*wave(t, 2, 0.1*k), -24*wave(t, 2, 0.1*k))) for k, r_ in enumerate(RIGS)])
scene_("hpair", hpair, ((2600.15, -5.4, 1.6), (2600.05, 2.0, 1.5), 41), "hotel")
def hback():
    X = 2660.0; box((5, 0.2, 6), wood_of("5b3420"), (X, 0.5, 2), bevel=0); g = empty((X, 0.1, 1.75)); g.rotation_euler.y = math.radians(-4); block((2.0, 0.06, 1.5), cloth("e6d3a8"), (0, 0, 0), g, bevel=0.01); ink_ = mat("3a2a5c", 0.8)
    for row, words in enumerate(((0.42, 0.5), (0.3, 0.46, 0.32), (0.4, 0.3))):
        x = -0.72
        for w in words: pts = [(x + w*q/8, -0.045, 0.42 - 0.38*row + 0.055*math.sin(q*2.6 + row)) for q in range(9)]; [rod(a, b_, 0.012, ink_, g, n=6) for a, b_ in zip(pts, pts[1:])]; x += w + 0.14
    for s in (-1, 1): ball(0.085, mat("d3142d", 0.5), (0.55 + s*0.055, -0.05, -0.42), g, (1, 0.4, 1), 3)
    box((0.13, 0.05, 0.13), mat("d3142d", 0.5), (0.55, -0.05, -0.48), g, 0.01, (0, 45, 0)); lamp((X - 0.8, -2.2, 2.9), 80, (1, 0.8, 0.52), 0.4); TICKS.append(lambda t: setattr(g.rotation_euler, "y", math.radians(-4 + 1.5*wave(t))))
scene_("hback", hback, ((2660.1, -4.5, 1.8), (2660.0, 0.0, 1.72), 48), "hotel")
def vensodas():
    X = 4000.0; street(X); machine(X, 1.2); p = random.Random(6)
    for k in range(40): row = k//10; q = can(None, (X - 1.35 + 0.3*(k % 10) + p.uniform(-.04, .04), -0.35 - 0.34*row + p.uniform(-.05, .05), 0.17 + (0.33 if k % 3 == 0 else 0)), p.choice(DRINKS), 0.95); q.rotation_euler = (0, 0, p.uniform(-0.6, 0.6))
scene_("vensodas", vensodas, ((4000.1, -5.2, 1.9), (4000.0, 0.2, 1.3), 45), "dusk")
def ventiny(): X = 4000.0; street(X); machine(X, 1.2); q = sword(None, (X, -1.5, 0.95), (0, 0, 0), 0.24); rays(X, -1.2, 1.12, r0=0.26, r1=0.5); floaty(q, 0.95, 0.03, 0.5); lamp((X, -2.4, 1.4), 20, (0.7, 0.9, 1), 0.3)
scene_("ventiny", ventiny, ((4000.05, -4.4, 1.5), (4000.0, 0.0, 1.3), 46), "dusk")
def shotrash():
    X = 4250.0; bedboy(X); steel = mat("8f98a8", 0.35, 0.6); rod((X, -0.9, 0), (X, -0.9, 1.15), 0.95, steel, r2=1.12, n=32); hoop_ = [rod((X + 1.13*math.cos(a), -0.9 + 1.13*math.sin(a), 1.15), (X + 1.13*math.cos(a + TAU/32), -0.9 + 1.13*math.sin(a + TAU/32), 1.15), 0.06, steel, n=8) for a in [TAU*k/32 for k in range(32)]]
    g = shoe(X, -0.75, 0.62, -8, mood="sad", s=0.62); g.rotation_euler.y = math.radians(14); [ball(0.24, cloth(c_), (X + x, y, 1.12), None, sub=2, rough=0.1, smooth=False) for x, y, c_ in ((-0.7, -1.3, "e8e2d2"), (0.72, -1.25, "d9c08c"), (0.8, -0.5, "e8e2d2"))]
scene_("shotrash", shotrash, ((4250.1, -5.6, 1.9), (4250.0, -0.6, 1.3), 45), "indoor")
def shobrick():
    X = 4200.0; palace(X); red = mat("e8372c", 0.3); block((0.95, 0.5, 0.42), red, (X, -1.5, 0.23), None, bevel=0.03); [rod((X + 0.3*sx, -1.5 + 0.13*sy, 0.44), (X + 0.3*sx, -1.5 + 0.13*sy, 0.54), 0.09, red, n=20) for sx in (-1, 0, 1) for sy in (-1, 1)]; skin_ = mat("f2cba6", 0.65); g = empty((X, -1.3, 1.5))
    block((0.95, 1.7, 0.5), skin_, (0, -0.1, 0.25), g, bevel=0.16); block((0.95, 0.9, 4.0), skin_, (0, 0.45, 2.2), g, bevel=0.14); [ball(0.14 - 0.012*k, skin_, (-0.36 + 0.18*k, -0.93, 0.16), g, sub=3) for k in range(5)]; TICKS.append(lambda t: setattr(g.location, "z", 1.5 - 0.3*bounce(t)))
scene_("shobrick", shobrick, ((4200.4, -5.4, 1.2), (4200.0, -1.0, 1.25), 44), "indoor")
def graout():
    X = 4600.0; box((9, 0.3, 9), mat("efe6d2", 0.9), (X, 0.0, 2), bevel=0); box((3.3, 0.34, 2.5), mat("f4efe2", 0.6), (X, -0.02, 1.95), bevel=0.03); box((3.0, 0.36, 2.2), mat("0a0a24", 0.5), (X, -0.03, 1.95), bevel=0); p = random.Random(8); [ball(p.uniform(0.012, 0.03), mat("ffffff", 0.5, emit=4), (X + p.uniform(-1.4, 1.4), -0.22, 1.95 + p.uniform(-1.0, 1.0)), None, sub=1) for _ in range(26)]
    student((X + 0.72, -0.42, 0.62), -10, "nova", arms=(24, 24), mood="smug", mouth="closed").scale = (0.72, 0.3, 0.72); box((0.09, 0.42, 2.2), mat("f4efe2", 0.6), (X, -0.1, 1.95), bevel=0); box((3.4, 0.6, 0.12), mat("f4efe2", 0.6), (X, -0.3, 0.68), bevel=0.02)
    student((X - 0.75, -1.35, 0), 158, arms=(10, 10), swing=(0, 100), mood="shock"); TICKS.append(lambda t: (idle_nova(t), None))
def idle_nova(t): move(RIGS[0], bob=0.05*wave(t), head=(0, 0, 8*wave(t))); move(RIGS[1], head=(0, 0, 6*wave(t)))
scene_("graout", graout, ((4599.9, -5.6, 1.75), (4600.0, 0.0, 1.62), 45), "indoor")
