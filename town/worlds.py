"""Other worlds for the other series: a kingdom, a planet and a hotel. Loaded by render_shots.py after the town.

Same people-building and shot system as the town, but nothing here is used by a town episode. The narrator keeps his face and
hair in every world, so viewers know him; only his clothes change.
"""
OUTFIT.update({"8a6b3f": "tunic", "8f1d3f": "robe", "8d95a3": "armour", "e9edf2": "space", "4fae6a": "alien", "a3202c": "suit", "2f3d5c": "suit", "b9853e": "tunic"})
def scene_(name, build, cam, mood="day", who=(), width=1.0, talks=False):
    """Register a shot. who = people with a floating sign (usually nobody here). talks = build(mouth) is drawn with an open and a closed mouth."""
    for m in MOUTHS if talks else ("closed",):
        SHOTS[f"{name}_{m}"] = ((lambda m=m: build(m)) if talks else build, [(width, (cam[1][0], cam[1][1], 2.6), None) for _ in who], cam, mood)
    if who: ACTION_SIGNS[name] = tuple(who)
LIGHTS["planet"] = ((0.34, 0.2, 0.62), 0.95, 3.8, (1, 0.86, 0.78)); SKIES["planet"] = ("d26aa8", "1a0f3f", "7a4bb5")
LIGHTS["hotel"] = ((0.5, 0.36, 0.3), 0.5, 0.55, (1, 0.82, 0.6)); SKIES["hotel"] = ("2a1a22", "120b12", "2a1a22")
GOLD = lambda: mat("e8b32e", 0.22, 0.85)
town_hair = hair_for
def hair_for(h, hexc, style, up):          # hair_up=0: none, it is under a helmet
    if up > 0: town_hair(h, hexc, style, up)
def rock(hexc): return pattern(hexc, "brick", 0.9)

def crown(h, z=0.86, s=1.0):
    for sx, sy, w, d in ((0, -0.64, 1.36, 0.1), (0, 0.64, 1.36, 0.1), (-0.64, 0, 0.1, 1.36), (0.64, 0, 0.1, 1.36)):
        block((w*U*s, d*U*s, 0.34*U*s), GOLD(), (sx*U*s, sy*U*s, z*U), h, bevel=0.008)
    for k, (sx, sy) in enumerate(((-0.6, -0.64), (0, -0.64), (0.6, -0.64), (-0.6, 0.64), (0, 0.64), (0.6, 0.64), (-0.64, 0), (0.64, 0))):
        box((0.26*U*s, 0.12*U*s, 0.42*U*s), GOLD(), (sx*U*s, sy*U*s, (z + 0.34)*U), h, 0.004, taper=(0.15, 0.9)); ball(0.075*U*s*1.4, mat(("d3142d", "2f7de1", "46c42a")[k % 3], 0.1, 0.2), (sx*U*s, (sy + (-0.07 if sy < 0 else 0.07))*U*s, z*U), h, sub=2)

def peasant(loc, rz=0, mood="shock", **k): return r6(loc, rz, "8a6b3f", "4a3826", "5a331b", mood=mood, **k)
def king(loc, rz=0, hat=True, **k):
    g = r6(loc, rz, "8f1d3f", "3a2333", "d9d9de", mood=k.pop("mood", "smug"), **k); h = RIGS[-1]["head"]; fur = cloth("f7f2e8")
    block((2.5*U, 1.5*U, 0.42*U), fur, (0, 0.05*U, 3.86*U), g, bevel=0.05); block((0.36*U, 0.08*U, 1.9*U), fur, (0, -0.54*U, 2.95*U), g, bevel=0.02)
    block((2.5*U, 0.16*U, 3.5*U), cloth("7a1431"), (0, 0.72*U, 2.2*U), g, bevel=0.03)
    block((1.0*U, 0.22*U, 0.62*U), cloth("d9d9de"), (0, -0.62*U, -0.72*U), h, bevel=0.05)
    if hat: crown(h, 1.02)
    return g
def knight(loc, rz=0, plume="d3142d", **k):
    g = r6(loc, rz, "8d95a3", "5d6675", "24190f", mood=k.pop("mood", "smug"), hair_up=0, **k); rig = RIGS[-1]; h = rig["head"]; steel = mat("aeb6c4", 0.25, 0.85)
    block((1.5*U, 1.46*U, 0.62*U), steel, (0, 0.04*U, 0.62*U), h, bevel=0.05); block((1.5*U, 0.9*U, 1.3*U), steel, (0, 0.34*U, 0), h, bevel=0.05)
    for s in (-1, 1): block((0.2*U, 0.5*U, 1.2*U), steel, (s*0.68*U, -0.42*U, -0.04*U), h, bevel=0.02); block((1.2*U, 1.2*U, 0.5*U), steel, (0, 0, -0.02*U), rig["arms"][0 if s < 0 else 1], bevel=0.06)
    for q in range(4): block((0.2*U, 0.5*U, (0.95 - 0.12*q)*U), cloth(plume), (0, (-0.35 + 0.36*q)*U, (1.3 - 0.07*q)*U), h, (-14 - 12*q, 0, 0), 0.03)
    block((1.7*U, 0.12*U, 1.5*U), steel, (0, -0.54*U, 3.1*U), g, bevel=0.04); block((0.62*U, 0.08*U, 0.62*U), cloth("6a2a8a"), (0, -0.62*U, 3.15*U), g, (0, 45, 0), 0.01); block((0.36*U, 0.1*U, 0.36*U), GOLD(), (0, -0.64*U, 3.15*U), g, (0, 45, 0), 0.01)
    return g

def torch(x, y, z):
    rod((x, y, z - 0.35), (x, y - 0.1, z + 0.1), 0.04, mat("5b3420", 0.8)); ball(0.13, mat("ff9a2e", 0.5, emit=6), (x, y - 0.1, z + 0.24), None, (0.8, 0.8, 1.35)); ball(0.075, mat("fff0a0", 0.5, emit=9), (x, y - 0.17, z + 0.2), None, (0.8, 0.8, 1.3)); lamp((x, y - 0.4, z + 0.3), 45, (1, 0.62, 0.28), 0.2)
def throne(x, y, z=0.0):
    red = cloth("b0182e"); g = empty((x, y, z))
    block((1.7, 1.15, 0.3), rock("a9a2ae"), (0, 0, 0.15), g, bevel=0.02); block((1.15, 0.9, 0.42), GOLD(), (0, 0, 0.5), g, bevel=0.03); block((0.98, 0.8, 0.1), red, (0, -0.03, 0.75), g, bevel=0.03)
    block((1.2, 0.2, 2.2), GOLD(), (0, 0.42, 1.75), g, bevel=0.04); block((0.94, 0.1, 1.7), red, (0, 0.3, 1.7), g, bevel=0.03)
    for s in (-1, 1):
        block((0.2, 0.9, 0.18), GOLD(), (s*0.6, 0, 1.1), g, bevel=0.03); block((0.18, 0.18, 0.42), GOLD(), (s*0.6, -0.36, 0.85), g, bevel=0.02); ball(0.15, GOLD(), (s*0.56, 0.42, 2.98), g, sub=3)
    for k in range(5): box((0.2, 0.18, 0.34 + 0.16*(2 - abs(k - 2))), GOLD(), (-0.4 + 0.2*k, 0.42, 3.0 + 0.08*(2 - abs(k - 2))), g, 0.01, taper=(0.2, 0.8))
    return g
def stone_hall(X, w=7.0, h=7.6):
    box((w, 14, 0.2), tiles_floor("8f8894", 0.9, 0.9, 0.014, 0.6, 0.5), (X, -2.5, -0.1), bevel=0); box((w, 0.3, h), rock("9b95a3"), (X, 3.4, h/2), bevel=0)
    for s in (-1, 1): see_through(box((0.3, 13, h), rock("8d8796"), (X + s*w/2, -2.8, h/2), bevel=0)); block((0.62, 0.62, h), rock("b3adb9"), (X + s*(w/2 - 0.9), 2.6, h/2), None, bevel=0.03); torch(X + s*2.72, 2.1, 2.55)
    box((1.9, 12, 0.03), cloth("a8142b"), (X, -2.4, 0.02), bevel=0); [box((0.1, 12, 0.035), GOLD(), (X + s*0.88, -2.4, 0.02), bevel=0) for s in (-1, 1)]
    for s in (-1, 1):
        block((1.05, 0.06, 2.5), cloth("6a2a8a"), (X + s*1.65, 3.2, 3.5), None, bevel=0.01); block((0.5, 0.08, 0.5), GOLD(), (X + s*1.65, 3.16, 3.7), None, (0, 45, 0), 0.01); block((1.2, 0.1, 0.08), GOLD(), (X + s*1.65, 3.16, 4.78), None, bevel=0.01)
def sitting(maker, x, y, z, rz=0, shoes="5b3a22", **k):
    g = maker((x, y, z), rz, legs=(86, 86), **k); [block((1.04*U, 1.3*U, 0.1*U), cloth(shoes), (0, -0.1*U, -2.03*U), leg, bevel=0.02) for leg in RIGS[-1]["legs"]]; return g

def kthrone():
    X = 2000.0; stone_hall(X); throne(X, 1.6); sitting(peasant, X, 1.42, 0.33, 0, arms=(26, 40), mouth="open")
    king((X + 1.28, -0.35, 0), -38, arms=(128, 40), mood="shock", mouth="open"); knight((X - 1.45, 0.25, 0), 26, arms=(8, 8), mood="shock"); knight((X + 2.35, 1.5, 0), -36, "2f7de1", arms=(8, 8), mood="shock")
    rod((X - 0.72, -0.62, 0.05), (X - 1.0, 0.75, 0.12), 0.03, wood_of("a86f3c")); [ball(0.09, cloth("e8e2d2"), (X - 0.72 + 0.09*math.cos(a), -0.68 + 0.09*math.sin(a), 0.07), None, (1, 1, 0.6)) for a in (0, 1.3, 2.6, 3.9, 5.2)]
scene_("kthrone", kthrone, ((2000.1, -6.6, 1.95), (2000.0, 0.8, 1.72), 43), "indoor", ())

def kingsays(m):
    X = 2100.0; stone_hall(X); king((X, -2.2, 0), -6, arms=(24, 62), mouth=m)
scene_("kingsays", kingsays, ((2100.2, -5.5, 1.62), (2100.0, -2.0, 1.52), 46), "indoor", talks=True)

def knightsays(m):
    X = 2150.0; stone_hall(X); knight((X, -2.2, 0), 7, arms=(14, 14), mouth=m)
scene_("knightsays", knightsays, ((2149.8, -5.5, 1.62), (2150.0, -2.0, 1.55), 46), "indoor", talks=True)

def tower(x, y, h, r_=1.1, roof="3b4f9a"):
    rod((x, y, 0), (x, y, h), r_, rock("b7afb9"), n=20); rod((x, y, h), (x, y, h + 0.35), r_*1.16, rock("a39ba8"), n=20); rod((x, y, h + 0.35), (x, y, h + 2.7), r_*1.2, pattern(roof, "tiles"), r2=0.03, n=20)
    rod((x, y, h + 2.6), (x, y, h + 3.7), 0.03, GOLD()); box((0.85, 0.03, 0.45), mat("d3142d", 0.7), (x + 0.45, y, h + 3.4), bevel=0)
    for z in (h*0.45, h*0.78): block((0.34, 0.2, 0.75), mat("2b2636", 0.6), (x, y - r_ + 0.02, z), None, bevel=0.02)
def castle(X, y=13.0):
    wall = rock("c3bbc4"); box((11, 1.4, 4.6), wall, (X, y, 2.3), bevel=0.02)
    for k in range(11): block((0.6, 1.5, 0.6), wall, (X - 5 + k, y, 4.9), None, bevel=0.02)
    box((3.6, 1.9, 6.2), wall, (X, y - 0.2, 3.1), bevel=0.02); [block((0.55, 2.0, 0.55), wall, (X - 1.5 + k, y - 0.2, 6.45), None, bevel=0.02) for k in range(4)]
    block((1.9, 0.3, 2.9), mat("3a2618", 0.8), (X, y - 1.15, 1.45), None, bevel=0.02); [block((0.07, 0.36, 2.9), mat("22160f", 0.8), (X - 0.8 + 0.32*k, y - 1.17, 1.45), None, bevel=0) for k in range(6)]
    for s in (-1, 1): tower(X + s*5.6, y, 6.4); tower(X + s*2.5, y + 2.6, 8.6, 0.95, "a5263b"); block((0.9, 0.06, 2.2), cloth("6a2a8a"), (X + s*1.35, y - 1.2, 4.3), None, bevel=0.01)
def kcastle():
    X = 2200.0; box((60, 60, 0.2), photo("grass", 2.6, "c9f09a"), (X, 12, -0.1), bevel=0); box((2.6, 26, 0.05), tiles_floor("b8a888", 0.7, 0.5, 0.02, 0.6, 0.8), (X, 0, 0.02), bevel=0); castle(X)
    for s in (-1, 1): voxel_tree(X + s*4.3, 6.5); voxel_tree(X + s*6.2, 3.8); rod((X + s*2.0, 4.6, 0), (X + s*2.0, 4.6, 2.6), 0.045, wood_of("8a5a35")); box((0.7, 0.03, 0.9), cloth("d3142d"), (X + s*2.0 + 0.38, 4.6, 2.15), bevel=0)
    peasant((X - 0.35, -1.7, 0), 6, arms=(150, 150), mood="happy"); crown(RIGS[-1]["head"], 1.05); knight((X + 1.0, 0.1, 0), -10, arms=(8, 8), mood="shock"); knight((X - 1.65, 0.5, 0), 12, "2f7de1", arms=(8, 8), mood="shock")
scene_("kcastle", kcastle, ((2200.1, -7.4, 1.75), (2200.0, 1.0, 2.35), 40), "day", ())

# ---------------------------------------------------------------- the planet
def space_kit(rig, tint="e9edf2"):
    h, g = rig["head"], rig["root"]; shell = mat(tint, 0.35)
    block((1.7*U, 0.5*U, 1.75*U), shell, (0, 0.72*U, 0.06*U), h, bevel=0.06); block((1.7*U, 1.5*U, 0.3*U), shell, (0, 0.14*U, 0.98*U), h, bevel=0.06); block((1.7*U, 1.4*U, 0.26*U), shell, (0, 0.1*U, -0.74*U), h, bevel=0.05)
    for s in (-1, 1): block((0.26*U, 1.3*U, 1.75*U), shell, (s*0.78*U, 0.16*U, 0.06*U), h, bevel=0.05); block((0.14*U, 0.5*U, 0.5*U), mat("ff8a2b", 0.4), (s*0.93*U, 0.1*U, 0.1*U), h, bevel=0.03)
    block((1.7*U, 0.8*U, 1.9*U), mat("c3cad6", 0.5), (0, 0.85*U, 3.1*U), g, bevel=0.06); block((1.0*U, 0.12*U, 0.7*U), mat("3a4152", 0.4), (0, -0.55*U, 3.2*U), g, bevel=0.02)
    for k, c_ in enumerate(("ff4b42", "3ef57a", "facc15")): block((0.18*U, 0.06*U, 0.18*U), mat(c_, 0.4, emit=2.5), ((-0.28 + 0.28*k)*U, -0.63*U, 3.25*U), g, bevel=0.005)
def astronaut(loc, rz=0, mood="shock", **k): g = r6(loc, rz, "e9edf2", "d5dbe4", "5a331b", mood=mood, hair_up=0.35, **k); space_kit(RIGS[-1]); return g
def alien(loc, rz=0, hair="8a4bd6", skin="7fd45f", **k):
    g = r6(loc, rz, "4fae6a", "2c5a6b", hair, mood=k.pop("mood", "smug"), skin=skin, **k); h = RIGS[-1]["head"]
    for s in (-1, 1): rod((s*0.36*U, 0, 0.8*U), (s*0.62*U, -0.05*U, 2.0*U), 0.018, mat(skin, 0.6), h, n=8); ball(0.075, mat("ffe14a", 0.4, emit=3), (s*0.62*U, -0.05*U, 2.05*U), h, sub=2)
    return g
def planet_set(X):
    box((70, 60, 0.2), noisy("a4557f", "c9718f", 1.3, 0.95, 0.4, 0.62, 0.7), (X, 14, -0.1), bevel=0); p = random.Random(5)
    for cx, cy, cr in ((-2.4, 2.6, 0.9), (2.9, 4.6, 1.3), (-4.6, 7.5, 1.7), (1.0, 9.5, 1.1)):
        for q in range(16): a = TAU*q/16; ball(0.17*cr, noisy("8b4470", "b8628a", 3, 0.95, bump=0.5), (X + cx + cr*math.cos(a), cy + cr*0.8*math.sin(a), 0.03), None, (1.3, 1.1, 0.7), 1, 0.1, q, smooth=False)
        rod((X + cx, cy, 0.0), (X + cx, cy, 0.02), cr*0.92, mat("6d3159", 0.95), n=24)
    for q in range(16): x, y = p.uniform(-11, 11), p.uniform(9, 22); ball(p.uniform(0.6, 1.9), noisy("8b4470", "b8628a", 1.6, 0.95, bump=0.6), (X + x, y, 0.1), None, (1, 1, p.uniform(0.7, 1.5)), 2, 0.14, q, smooth=False)
    for q in range(70): a, z = p.uniform(-24, 24), p.uniform(6, 34); ball(p.uniform(0.05, 0.13), mat("ffffff", 0.5, emit=5), (X + a, 48, z), None, sub=1)
    ball(4.6, noisy("f0b35a", "d9793f", 0.5, 0.8, 0.35, 0.65), (X + 6.2, 40, 18.5), None, (1, 1, 1), 4)
    for q in range(48):
        a, b_ = TAU*q/48, TAU*(q + 1)/48; f = lambda t, r_: (X + 6.2 + r_*math.cos(t), 40 + r_*0.8*math.sin(t), 18.5 + r_*0.32*math.cos(t) + r_*0.16*math.sin(t))
        for r_, c_ in ((6.4, "ffe2a8"), (7.2, "e8a86a")): rod(f(a, r_), f(b_, r_), 0.22, mat(c_, 0.6, emit=0.5), n=6)
def dome(x, y, s=1.0):
    ball(1.7*s, mat("dfe6ee", 0.35, 0.2), (x, y, 0.1), None, (1, 1, 0.85), 4); rod((x, y, 0), (x, y, 0.35*s), 1.8*s, mat("8f9bb0", 0.5, 0.4), n=28); block((0.8*s, 0.4, 1.25*s), mat("3a4152", 0.4), (x, y - 1.62*s, 0.62*s), None, bevel=0.05); block((0.6*s, 0.42, 1.0*s), mat("ff8a2b", 0.4), (x, y - 1.66*s, 0.56*s), None, bevel=0.04)
    for q in (-1, 1): ball(0.24*s, mat("ffd98a", 0.3, emit=2.5), (x + q*0.85*s, y - 1.3*s, 0.95*s), None, (1, 0.4, 1), 3)
    rod((x, y, 1.5*s), (x + 0.3, y, 2.6*s), 0.03, mat("c3cad6", 0.4, 0.6)); ball(0.1, mat("ff4b42", 0.4, emit=5), (x + 0.3, y, 2.65*s), None, sub=2)

def pjoke(m):
    X = 2300.0; planet_set(X); dome(X - 2.5, 6.4); dome(X + 3.6, 9.0, 0.8); astronaut((X - 0.55, -1.7, 0), 6, arms=(40, 112), mouth=m); alien((X + 0.95, -0.7, 0), -14, arms=(12, 12)); alien((X + 1.75, 1.2, 0), -18, "f08a24", "6fb7e8", arms=(12, 12)); alien((X - 1.75, 1.0, 0), 18, "e8455a", "d98ae0", arms=(12, 12))
scene_("pjoke", pjoke, ((2300.1, -7.2, 1.8), (2300.05, 0.6, 2.05), 40), "planet", talks=True)
def pfloat():
    X = 2350.0; planet_set(X); dome(X - 2.7, 7.4)
    for o, x, y, z, tilt, kw in ((astronaut, -0.3, -1.3, 0.75, -14, {"arms": (130, 118), "mouth": "open"}), (alien, 0.85, 0.7, 1.75, 24, {"arms": (112, 140), "mood": "shock"}), (alien, -1.0, 2.6, 2.35, -30, {"arms": (96, 128), "mood": "shock", "hair": "e8455a", "skin": "d98ae0"}), (alien, 1.3, 3.2, 0.5, 12, {"arms": (150, 120), "mood": "shock", "hair": "f08a24", "skin": "6fb7e8"})):
        g = o((X + x, y, z), 0, splay=22, legs=(26, -22), **kw); g.rotation_euler.y = math.radians(tilt)
    for k, (x, y, z) in enumerate(((-0.9, -0.8, 0.55), (0.55, 0.2, 0.7), (1.9, 0.9, 3.0), (-0.4, 1.9, 3.3))): ball(0.17 + 0.05*(k % 2), noisy("8b4470", "b8628a", 3, 0.95, bump=0.5), (X + x, y, z), None, (1, 1, 0.8), 1, 0.14, k, smooth=False)
scene_("pfloat", pfloat, ((2350.1, -7.0, 1.55), (2350.05, 0.4, 2.0), 40), "planet", (0,))
def aliensays(m):
    X = 2400.0; planet_set(X); dome(X - 2.3, 7.0); alien((X, -2.2, 0), -7, arms=(20, 58), mouth=m)
scene_("aliensays", aliensays, ((2400.2, -5.6, 1.6), (2400.0, -2.0, 1.62), 44), "planet", talks=True)

# ---------------------------------------------------------------- the hotel
def pillbox(h):
    block((1.12*U, 1.12*U, 0.5*U), cloth("a3202c"), (0, 0.02*U, 1.12*U), h, bevel=0.03); block((1.15*U, 1.15*U, 0.14*U), GOLD(), (0, 0.02*U, 0.94*U), h, bevel=0.01)
def bellboy(loc, rz=0, mood="shock", **k):
    g = r6(loc, rz, "a3202c", "2b2230", "5a331b", mood=mood, hair_up=0.4, **k); pillbox(RIGS[-1]["head"]); [ball(0.028, GOLD(), (s*0.42*U, -0.56*U, (2.6 + 0.4*q)*U), g, sub=2) for s in (-1, 1) for q in range(4)]; return g
def manager(loc, rz=0, **k): g = r6(loc, rz, "2f3d5c", "23242c", "e4e4ea", mood=k.pop("mood", "smug"), **k); block((0.7*U, 0.1*U, 0.26*U), cloth("d3142d"), (0, -0.6*U, 3.78*U), g, bevel=0.02); return g
def glow_lamp(x, y, z, e=30): ball(0.13, mat("ffb95a", 0.5, emit=0.9), (x, y, z), None, sub=3); rod((x, y, z + 0.1), (x, y, z + 0.17), 0.09, GOLD(), n=12); lamp((x, y - 0.3, z), e, (1, 0.72, 0.4), 0.25)
def framed(x, y, z, w, h, c_): block((w, 0.06, h), GOLD(), (x, y, z), None, bevel=0.01); block((w - 0.12, 0.07, h - 0.12), mat(c_, 0.7), (x, y - 0.01, z), None, bevel=0)

def hdesk():
    X = 2500.0; slab(6.4, 11, mat("8a6242", 0.7), X, -2.2); box((6.4, 0.2, 7.0), pattern("2f5a52", "siding"), (X, 2.8, 3.5), bevel=0); framed(X - 1.0, 2.66, 4.1, 0.9, 1.1, "7a8f6a"); framed(X + 0.6, 2.66, 4.2, 1.3, 0.9, "a5683f"); box((6.4, 0.26, 1.1), wood_of("5b3420"), (X, 2.76, 0.55), bevel=0)
    for s in (-1, 1): see_through(box((0.2, 10, 7.0), pattern("2f5a52", "siding"), (X + s*3.2, -2.2, 3.5), bevel=0)); glow_lamp(X + s*1.95, 2.5, 2.75, 55)
    block((2.9, 0.14, 1.7), wood_of("6f4426"), (X, 2.62, 2.35), None, bevel=0.02)
    for q in range(24):
        kx, kz = X - 1.2 + 0.34*(q % 8), 2.95 - 0.5*(q//8); block((0.27, 0.06, 0.4), mat("3a2416", 0.8), (kx, 2.54, kz), None, bevel=0.01)
        if q != 12: rod((kx, 2.46, kz + 0.1), (kx, 2.46, kz - 0.1), 0.018, GOLD(), n=8); rod((kx, 2.44, kz + 0.12), (kx, 2.48, kz + 0.12), 0.045, GOLD(), n=12)
    block((4.3, 0.85, 1.0), wood_of("7a3f22"), (X + 0.2, 0.7, 0.5), None, bevel=0.03); block((4.5, 1.0, 0.09), mat("d9c7a0", 0.3), (X + 0.2, 0.7, 1.05), None, bevel=0.02); [block((0.9, 0.05, 0.62), wood_of("5b3420"), (X - 1.3 + 1.0*q, 0.26, 0.5), None, bevel=0.02) for q in range(4)]
    rod((X + 1.0, 0.5, 1.1), (X + 1.0, 0.5, 1.13), 0.12, wood_of("3a2416")); ball(0.1, GOLD(), (X + 1.0, 0.5, 1.13), None, (1, 1, 0.75), 3); glow_lamp(X - 1.5, 0.75, 1.42, 22)
    bellboy((X - 0.5, -1.15, 0), 14, arms=(14, 60), mouth="open"); manager((X + 0.75, 1.5, 0.12), -10, arms=(10, 40))
scene_("hdesk", hdesk, ((2500.15, -6.9, 1.95), (2500.05, 0.3, 1.72), 41), "hotel", ())

def hhall():
    X = 2600.0; box((3.4, 26, 0.2), wood_of("5b3420"), (X, 5, -0.1), bevel=0); box((1.7, 26, 0.03), cloth("7a1431"), (X, 5, 0.02), bevel=0); [box((0.08, 26, 0.035), GOLD(), (X + s*0.76, 5, 0.02), bevel=0) for s in (-1, 1)]
    box((3.4, 0.2, 3.4), pattern("4b2f4a", "siding"), (X, 16, 1.7), bevel=0); see_through(box((3.4, 26, 0.12), mat("3a2a34", 0.9), (X, 5, 3.42), bevel=0))
    for s in (-1, 1):
        see_through(box((0.2, 26, 3.4), pattern("4b2f4a", "siding"), (X + s*1.7, 5, 1.7), bevel=0)); box((0.24, 26, 0.95), wood_of("4a2a1a"), (X + s*1.68, 5, 0.47), bevel=0)
        for k in range(5): y = 1.0 + 3.1*k; block((0.16, 1.15, 2.3), wood_of("6f3a20"), (X + s*1.56, y, 1.15), None, bevel=0.02); ball(0.06, GOLD(), (X + s*1.44, y - 0.4, 1.1), None, sub=2); glow_lamp(X + s*1.42, y + 1.55, 2.15, 9)
    block((1.6, 0.16, 2.75), wood_of("3a1c12"), (X, 15.85, 1.37), None, bevel=0.02); block((1.36, 0.2, 2.5), mat("7fe0c4", 0.5, emit=2.2), (X, 15.84, 1.3), None, bevel=0); block((1.24, 0.24, 2.4), wood_of("5a2417"), (X, 15.8, 1.27), None, bevel=0.02); ball(0.08, GOLD(), (X + 0.45, 15.62, 1.2), None, sub=2)
    lamp((X, 14.6, 0.5), 160, (0.45, 1, 0.82), 0.4); lamp((X, 14.8, 2.4), 90, (0.45, 1, 0.82), 0.4)
    def digit(x, segs):
        for q, (dx, dz, w, h_) in enumerate(((0, 0.2, 0.2, 0.05), (0.1, 0.1, 0.05, 0.2), (0.1, -0.1, 0.05, 0.2), (0, -0.2, 0.2, 0.05), (0, 0, 0.2, 0.05))):
            if q in segs: block((w, 0.05, h_), mat("ffd23c", 0.3, emit=2.5), (X + x + dx, 15.64, 1.95 + dz), None, bevel=0)
    digit(-0.24, (1, 2)); digit(0.16, (0, 1, 2, 3, 4))
    bellboy((X - 0.1, -1.6, 0), 180, arms=(12, 34)); rod((X + 0.62, -2.05, 1.0), (X + 0.62, -2.05, 1.12), 0.09, GOLD()); ball(0.1, mat("ffc56a", 0.5, emit=1.0), (X + 0.62, -2.05, 0.92), None, sub=3); lamp((X + 0.6, -2.4, 1.1), 26, (1, 0.8, 0.5), 0.2)
scene_("hhall", hhall, ((2600.35, -6.0, 1.85), (2600.0, 4.0, 1.55), 38), "hotel", ())

def umbrella(x, y, z, c_, tilt=(0, 0, 0)):
    g = empty((x, y, z)); g.rotation_euler = [math.radians(a) for a in tilt]; rod((0, 0, 0), (0, 0, 1.0), 0.02, mat("2b2b30", 0.5), g, n=8); rod((0, 0, 0.72), (0, 0, 1.0), 0.62, cloth(c_), g, r2=0.03, n=8)
def hroom():
    X = 2700.0; slab(7.0, 11, mat("8a6242", 0.7), X, -2.0); box((7.0, 0.2, 7.4), pattern("35506b", "siding"), (X, 3.2, 3.7), bevel=0); [see_through(box((0.2, 11, 7.4), pattern("35506b", "siding"), (X + s*3.5, -2.0, 3.7), bevel=0)) for s in (-1, 1)]
    p = random.Random(11); heap = [(x, y) for x in [-2.9 + 0.42*q for q in range(15)] for y in (0.9, 1.5, 2.1, 2.7) if abs(x) > 0.75 or y > 1.4]
    for x, y in heap:                                         # a mountain of everything anybody ever forgot
        top = 0.35 + 0.55*(y - 0.6) + 0.35*abs(x)*0.6
        for lvl in range(int(top/0.3) + 1):
            c_ = p.choice(SHIRTS); at = (X + x + p.uniform(-.1, .1), y + p.uniform(-.1, .1), 0.16 + 0.3*lvl); spin = (p.uniform(-22, 22), p.uniform(-22, 22), p.uniform(0, 90)); kind = p.random()
            if kind < 0.4: block((0.46, 0.34, 0.3), wood_of(p.choice(("a86f3c", "7a3f22", "5b3420"))), at, None, spin, 0.03); block((0.48, 0.05, 0.32), GOLD(), at, None, spin, 0.01)
            elif kind < 0.65: ball(0.2, cloth(c_), at, None, (1, 1, 0.9), 2)
            elif kind < 0.85: block((0.36, 0.26, 0.09), cloth(c_), at, None, spin, 0.01); block((0.34, 0.27, 0.06), mat("f4efe2", 0.8), at, None, spin, 0)
            else: block((0.42, 0.42, 0.1), cloth(c_), at, None, spin, 0.04); block((0.26, 0.26, 0.26), cloth(c_), (at[0], at[1], at[2] + 0.1), None, spin, 0.04)
    for q, (x, y, z, c_, t) in enumerate(((-1.7, 0.7, 1.0, "d3453d", (18, -24, 0)), (2.0, 0.9, 1.25, "3f7fd9", (12, 28, 0)), (0.7, 2.2, 1.55, "f0a72c", (-6, 12, 0)), (-0.6, 2.5, 1.75, "8d5fc4", (4, -14, 0)))): umbrella(X + x, y, z, c_, t)
    for q in range(11):                                       # forgotten thoughts, floating
        x, y, z = p.uniform(-2.6, 2.6), p.uniform(-0.6, 2.4), p.uniform(2.6, 4.4); ball(p.uniform(0.07, 0.15), mat(("4fe0b8", "ffc04a", "a47bff")[q % 3], 0.5, emit=0.95), (X + x, y, z), None, sub=3)
        if q % 3 == 0: lamp((X + x, y - 0.3, z), 38, ((0.5, 1, 0.86), (1, 0.86, 0.55), (0.75, 0.62, 1))[q//3 % 3], 0.3)
    lamp((X, -2.6, 3.4), 130, (1, 0.86, 0.68), 0.8); bellboy((X - 0.15, -1.5, 0), 5, arms=(100, 128), mouth="open")
scene_("hroom", hroom, ((2700.1, -7.0, 1.9), (2700.0, 0.5, 1.95), 41), "hotel", ())

# ================================================================ more kingdom
def drift(rigs, turns=1, up=0.1, tilt=6, wave_arms=12):
    """Everybody hanging in the air."""
    def go(t):
        for k, r_ in enumerate(rigs): w = wave(t, turns, k*0.27); move(r_, bob=up*w, body=(3*wave(t, 1, k*.2), tilt*wave(t, 1, k*.31 + .2), 0), head=(3*w, 0, 7*wave(t, 1, k*.4)), left=(9*w, wave_arms*wave(t, 2, k*.2)), right=(-9*w, wave_arms*wave(t, 2, k*.3)), legs=(10*w, -10*w))
    TICKS.append(go)
def hop(rigs, turns=4, high=0.12, arms_=12):
    def go(t):
        for k, r_ in enumerate(rigs): j = bounce(t, turns, k*0.37); move(r_, bob=high*j, body=(0, 3*wave(t, 2, k*.3), 0), head=(-5*j, 0, 6*wave(t, 1, k*.2)), left=(0, arms_*wave(t, 4, k*.37)), right=(0, arms_*wave(t, 4, k*.37)), legs=(8*j, -8*j))
    TICKS.append(go)

def kingseat(m, mood="smug"):
    X = 2000.0; stone_hall(X); throne(X, 1.6); sitting(king, X, 1.42, 0.33, 0, arms=(26, 26), mood=mood, mouth=m)
scene_("kingsit", kingseat, ((2000.15, -4.2, 1.95), (2000.0, 1.2, 1.78), 47), "indoor", talks=True)
def kingsleep():
    kingseat("closed", "sleep"); X = 2000.0; z = zeds((X + 0.45, 0.75, 2.35), 0.2, colour="ffffff", glow=0.6)
    rod((X - 0.6, 1.0, 1.2), (X - 0.6, 1.0, 1.23), 0.2, mat("f4efe2", 0.3)); ball(0.11, mat("b5642a", 0.6), (X - 0.62, 1.0, 1.3), None, (1.2, 1, 0.8), 3); rod((X - 0.55, 1.0, 1.3), (X - 0.4, 1.0, 1.4), 0.025, mat("f4efe2", 0.6))
    def go(t): s = 0.5 + 0.5*wave(t); move(RIGS[0], bob=0.012*s, head=(12 + 6*s, 8, 0)); z(t)
    TICKS.append(go)
scene_("kingsleep", kingsleep, ((2000.15, -4.4, 1.95), (2000.0, 1.2, 1.82), 46), "indoor")
def mop(rig, reach=1.0):
    g = empty((0.0, -0.75*U*2, 0), 0, rig["root"]); rod((0.05, -0.02, 0.1), (0.18, 0.16, 1.55), 0.028, wood_of("a86f3c"), g)
    for a in range(7): ball(0.1, cloth("e8e2d2"), (0.05 + 0.11*math.cos(a), -0.05 + 0.11*math.sin(a), 0.07), g, (1, 1, 0.6))
    return g
def kmop():
    X = 2000.0; stone_hall(X); throne(X + 0.9, 2.1); sitting(king, X + 0.9, 1.92, 0.33, 0, arms=(26, 26)); facing(peasant, X - 0.55, -1.6, 14, (48, 62), (4, 4), mood="sad", mouth="closed"); g = mop(RIGS[1])
    def go(t): w = wave(t, 2); move(RIGS[1], body=(5, 5*w, 0), head=(6, 0, 6*w), left=(8*w, 5*w), right=(8*w, 5*w)); g.location.x = 0.13*w; g.rotation_euler.z = 0.25*w; move(RIGS[0], bob=0.01*wave(t))
    TICKS.append(go)
scene_("kmop", kmop, ((2000.0, -6.7, 1.85), (2000.05, 0.2, 1.6), 43), "indoor")
def kguards(mood="smug"):
    X = 2000.0; stone_hall(X)
    for k in range(4): knight((X - 1.45 + 0.98*k, -1.1 + 0.85*k, 0), -14, ("d3142d", "2f7de1", "f0a72c", "46c42a")[k], arms=(5, 5), mood=mood, mouth="closed"); rod((X - 1.0 + 0.98*k, -1.35 + 0.85*k, 0), (X - 1.0 + 0.98*k, -1.35 + 0.85*k, 2.5), 0.03, wood_of("8a5a35")); rod((X - 1.0 + 0.98*k, -1.35 + 0.85*k, 2.5), (X - 1.0 + 0.98*k, -1.35 + 0.85*k, 2.85), 0.09, mat("c9d0db", 0.2, 0.9), r2=0.0, n=8)
scene_("kguards", kguards, ((1999.4, -6.6, 1.75), (2000.0, 0.2, 1.7), 42), "indoor"); scene_("kgasp", lambda: kguards("shock"), ((1999.4, -5.6, 1.7), (2000.0, 0.2, 1.6), 46), "indoor")
def kdust():
    X = 2000.0; stone_hall(X); throne(X + 0.45, 1.6); sitting(king, X + 0.45, 1.42, 0.33, -6, arms=(26, 26)); facing(peasant, X - 0.95, 0.35, 108, (10, 118), (4, 6), mood="happy", mouth="closed")
    g = empty((1.5*U, -1.9*U, 5.0*U), 0, RIGS[1]["root"]); rod((0, 0, -0.35), (0, 0, 0.1), 0.02, wood_of("8a5a35"), g); [ball(0.12, cloth(("f0a72c", "e86fa2")[a % 2]), (0.07*math.cos(a), 0.07*math.sin(a), 0.2 + 0.03*(a % 3)), g, (1, 1, 1.3)) for a in range(6)]
    puffs_ = [(ball(0.05, mat("efe6d2", 0.9), (X - 0.1, 0.6, 2.4), None, sub=2), k/6) for k in range(6)]
    def go(t):
        w = wave(t, 4); move(RIGS[1], body=(4, 3*w, 0), right=(12*w, 0)); g.rotation_euler = (0.2, 0.45*w, 0); move(RIGS[0], bob=0.008*wave(t), head=(0, 0, 16))
        for o, late in puffs_: q = (t + late) % 1; o.location = (X - 0.25 + 0.55*q + 0.12*math.sin(9*late), 0.55, 2.75 - 0.75*q); o.scale = (math.sin(math.pi*q) + 0.01,)*3
    TICKS.append(go)
scene_("kdust", kdust, ((2000.0, -5.9, 2.0), (2000.02, 0.8, 1.85), 45), "indoor")
def ksneeze():
    X = 2100.0; stone_hall(X); king((X, -2.2, 0), 0, arms=(118, 118), mood="shock", mouth="open")
    drops = [(ball(0.03 + 0.012*(k % 3), mat("bfe6ff", 0.1, emit=0.4), (X, -3, 1.2), None, sub=2), k/9, random.Random(k).uniform(-0.55, 0.55)) for k in range(9)]
    def go(t):
        k = max(0, wave(t, 2)); move(RIGS[0], body=(9*k, 0, 0), head=(20*k - 10, 0, 3*wave(t, 6)), left=(10*k, 10*k), right=(10*k, 10*k))
        for o, late, side in drops: q = (2*t + late) % 1; o.location = (X + side*q, -2.6 - 0.9*q, 1.25 - 0.4*q*q)
    TICKS.append(go)
scene_("ksneeze", ksneeze, ((2100.1, -5.0, 1.6), (2100.0, -2.0, 1.52), 50), "indoor")
def kfly():
    X = 2000.0; stone_hall(X); throne(X, 1.9); g = king((X + 0.35, -0.6, 1.35), 14, arms=(140, 120), legs=(50, -30), mood="shock", mouth="open"); g.rotation_euler = (math.radians(-28), math.radians(24), math.radians(14)); facing(peasant, X - 1.35, 0.3, 40, (0, 60), (110, 10), mood="shock", mouth="open")
    for k in range(9): a = TAU*k/9; rod((X + 1.35*math.cos(a)*0.55, 1.3, 1.75 + 1.35*math.sin(a)*0.55), (X + 1.35*math.cos(a), 1.3, 1.75 + 1.35*math.sin(a)), 0.03, mat("ffffff", 0.5, emit=1.2), n=8)
    drift([RIGS[0]], 2, 0.07, 10, 18)
scene_("kfly", kfly, ((2000.1, -6.6, 1.55), (2000.0, 0.4, 1.95), 43), "indoor")
def kempty():
    X = 2000.0; stone_hall(X); throne(X, 1.6); lamp((X, -0.6, 3.6), 150, (1, 0.85, 0.5), 0.5); star = [(ball(0.045, mat("fff3b0", 0.4, emit=4), (X + x, 0.9, z), None, sub=2), k/6) for k, (x, z) in enumerate(((-0.6, 2.9), (0.65, 2.5), (0.3, 3.4), (-0.75, 1.3), (0.8, 1.2), (-0.2, 3.7)))]
    def go(t): [setattr(o, "scale", (0.15 + 1.3*bounce(t, 2, late),)*3) for o, late in star]
    TICKS.append(go)
scene_("kempty", kempty, ((2000.0, -4.6, 1.5), (2000.0, 1.4, 1.9), 44), "indoor")
def kheroseat(m, mood="shock"):
    X = 2000.0; stone_hall(X); throne(X, 1.6); sitting(peasant, X, 1.42, 0.33, 0, arms=(26, 26), mood=mood, mouth=m); crown(RIGS[0]["head"], 1.05)
scene_("kherosit", kheroseat, ((2000.15, -4.1, 1.95), (2000.0, 1.2, 1.72), 47), "indoor", talks=True)
scene_("kheroface", kheroseat, ((2000.05, -1.55, 1.95), (2000.0, 1.2, 1.86), 60), "indoor", talks=True)
scene_("kvote", kheroseat, ((2000.1, -4.9, 1.95), (2000.0, 1.2, 1.35), 47), "indoor", talks=True)
def kkneel():
    X = 2000.0; stone_hall(X); throne(X, 2.0); sitting(peasant, X, 1.82, 0.33, 0, arms=(30, 60), mouth="open")
    for k, (x, y) in enumerate(((-1.3, -1.7), (0.0, -2.2), (1.3, -1.7), (-1.7, -0.2), (1.7, -0.2))):
        knight((X + x, y, -0.3), 180 - 9*x, ("d3142d", "2f7de1", "f0a72c", "46c42a", "8d5fc4")[k], arms=(4, 4), swing=(34, 34), legs=(88, -4)); RIGS[-1]["head"].rotation_euler.x = math.radians(16)
scene_("kkneel", kkneel, ((2000.1, -7.0, 2.35), (2000.0, 1.0, 1.55), 42), "indoor")
def stool(x, y): block((0.62, 0.55, 0.09), wood_of("a86f3c"), (x, y, 0.42), None, bevel=0.02); block((0.62, 0.09, 0.75), wood_of("8a5a35"), (x, y + 0.27, 0.8), None, bevel=0.02); [block((0.08, 0.08, 0.42), wood_of("8a5a35"), (x + sx*0.24, y + sy*0.2, 0.2), None, bevel=0) for sx in (-1, 1) for sy in (-1, 1)]
def kchairs(mood="happy", turn=0):
    X = 2000.0; stone_hall(X)
    for k, (x, y) in enumerate(((-0.95, -1.5), (0.0, -0.9), (0.95, -1.5), (-1.6, 0.4), (1.6, 0.4), (0.0, 0.9))): stool(X + x, y); sitting(knight, X + x, y - 0.12, -0.07, 0, "3f5f9a", arms=(8, 8), swing=(28, 28), plume=("d3142d", "2f7de1", "f0a72c", "46c42a", "8d5fc4", "e86fa2")[k], mood=mood, mouth="closed", look=turn)
scene_("kchairs", kchairs, ((2000.1, -6.4, 2.0), (2000.0, 0.0, 1.25), 42), "indoor"); scene_("kstare", lambda: kchairs("smug", 0), ((2000.0, -4.6, 1.3), (2000.0, 0.0, 1.05), 46), "indoor")
def kcry():
    X = 2150.0; stone_hall(X); knight((X, -2.2, 0), 5, arms=(6, 6), swing=(30, 30), mood="sad", mouth="open")
scene_("kcry", kcry, ((2149.9, -4.9, 1.62), (2150.0, -2.0, 1.55), 50), "indoor")
def kdance():
    X = 2000.0; stone_hall(X); throne(X, 2.3); sitting(peasant, X, 2.12, 0.33, 0, arms=(26, 26), mouth="closed"); crown(RIGS[0]["head"], 1.05); king((X + 0.75, -1.4, 0), -8, hat=False, arms=(140, 100), mood="happy")
    def go(t):
        w = wave(t, 2); move(RIGS[1], bob=0.14*bounce(t, 4), body=(0, 9*w, 14*w), head=(0, -8*w, 0), left=(20*w, 22*w), right=(-20*w, -22*w), legs=(30*w, -30*w)); move(RIGS[0], head=(0, 0, 9*wave(t)))
    TICKS.append(go)
scene_("kdance", kdance, ((2000.1, -6.5, 1.85), (2000.1, 0.6, 1.62), 43), "indoor")
def krun():
    X = 2200.0; box((60, 60, 0.2), photo("grass", 2.6, "c9f09a"), (X, 12, -0.1), bevel=0); box((2.6, 26, 0.05), tiles_floor("b8a888", 0.7, 0.5, 0.02, 0.6, 0.8), (X, 0, 0.02), bevel=0); castle(X); voxel_tree(X - 4.3, 6.5); voxel_tree(X + 4.6, 5.5)
    king((X, -1.2, 0), 4, hat=False, mood="happy", mouth="open", arms=(20, 20)); TICKS.append(lambda t: runner(RIGS[0], t, lean=16, reach=95))
scene_("krun", krun, ((2200.2, -5.6, 1.15), (2200.0, 1.0, 1.95), 41), "day")

# ================================================================ more planet
def pface(m, X=2300.0): planet_set(X); dome(X - 2.2, 6.4); astronaut((X, -2.2, 0), 5, arms=(22, 40), mouth=m)
scene_("pface", pface, ((2300.15, -5.3, 1.6), (2300.0, -2.0, 1.55), 48), "planet", talks=True); scene_("pvote", pface, ((2300.1, -6.6, 1.75), (2300.0, -1.0, 1.25), 48), "planet", talks=True)
def stage(X, y): rod((X, y, 0), (X, y, 0.34), 1.35, mat("6a4bb0", 0.5), n=40); rod((X, y, 0.34), (X, y, 0.38), 1.28, mat("ffd23c", 0.4), n=40); [ball(0.07, mat("ffe9a8", 0.4, emit=1.4), (X + 1.37*math.cos(a), y + 1.37*math.sin(a), 0.2), None, sub=2) for a in [TAU*k/22 for k in range(22)]]; rod((X + 0.42, y - 0.75, 0.38), (X + 0.42, y - 0.75, 1.42), 0.022, mat("c3cad6", 0.3, 0.8)); ball(0.085, mat("2b2d36", 0.4, 0.4), (X + 0.42, y - 0.75, 1.48), None, sub=3)
SKINS = (("8a4bd6", "7fd45f"), ("e8455a", "d98ae0"), ("f08a24", "6fb7e8"), ("25a3a3", "f0c95a"), ("e86fa2", "8fe0c4"))
def folks(X, spots, **k):
    for q, (x, y, z, rz) in enumerate(spots): h_, s_ = SKINS[q % 5]; alien((X + x, y, z), rz, h_, s_, **k)
def gork(loc, rz=0, **k): g = alien(loc, rz, "f4f4f8", "f0c95a", **k); block((0.95*U, 0.1*U, 0.34*U), cloth("d3142d"), (0, -0.58*U, 3.75*U), g, bevel=0.03); tophat(RIGS[-1]["head"], 0.25*U, 0.72); return g
def pgork():
    X = 2350.0; planet_set(X); stage(X, 0.6); gork((X - 0.1, 0.5, 0.38), 0, arms=(30, 118), mood="happy", mouth="open"); n = len(RIGS); folks(X, ((-1.5, -2.0, 0, 150), (-0.55, -2.5, 0, 172), (0.6, -2.5, 0, 188), (1.55, -2.0, 0, 210)), arms=(14, 14)); hop(RIGS[n:], 4, 0.07, 10)
scene_("pgork", pgork, ((2350.1, -7.6, 2.5), (2350.0, 0.6, 1.75), 42), "planet")
def rocket(X, y, tilt=0.0, broken=True):
    g = empty((X, y, 0.0 if not broken else -0.15)); g.rotation_euler.y = math.radians(tilt); body = mat("e9edf2", 0.3, 0.2); red = mat("d3142d", 0.35)
    lathe([(0.55, 0.5), (0.82, 1.1), (0.9, 2.0), (0.78, 3.0), (0.45, 3.9), (0.02, 4.6)], body, (0, 0, 0), g); lathe([(0.6, 3.6), (0.45, 3.95), (0.02, 4.66)], red, (0, 0, 0.01), g)
    for a in (0, 1, 2, 3): r_ = TAU*a/4 + 0.4; box((0.75, 0.1, 1.1), red, (0.95*math.cos(r_), 0.95*math.sin(r_), 0.6), g, 0.03, (0, 0, math.degrees(r_)), taper=(0.35, 1))
    ball(0.34, GOLD(), (0, -0.72, 2.45), g, (1, 0.4, 1), 3); ball(0.27, mat("6fc3ff", 0.08, 0.3), (0, -0.8, 2.45), g, (1, 0.4, 1), 3); return g
def smoke(spots, colour="59505f", turns=1):
    puffs_ = [(ball(0.2, mat(colour, 0.95), (0, 0, -5), None, sub=2), x, y, z, k/len(spots)) for k, (x, y, z) in enumerate(spots)]
    def go(t):
        for o, x, y, z, late in puffs_: q = (turns*t + late) % 1; o.location = (x + 0.3*q, y, z + 1.6*q); o.scale = ((0.4 + 1.6*q)*min(1, 4*(1 - q)),)*3
    return go
def pship():
    X = 2300.0; planet_set(X); rocket(X + 0.75, 1.9, 24); [ball(0.3 + 0.1*(k % 2), noisy("8b4470", "b8628a", 3, 0.95, bump=0.5), (X - 0.4 + 0.5*k, 1.0 + 0.2*(k % 3), 0.05), None, (1, 1, 0.7), 2, 0.12, k, smooth=False) for k in range(6)]
    astronaut((X - 0.85, -1.2, 0), 12, arms=(120, 120), mood="sad", mouth="open"); go = smoke([(X + 0.9 + 0.1*k, 1.3, 2.0) for k in range(5)]); TICKS.append(go)
scene_("pship", pship, ((2300.0, -7.0, 1.7), (2300.1, 0.8, 1.95), 41), "planet")
def pmute():
    X = 2350.0; planet_set(X); stage(X, 0.6); gork((X, 0.4, 0.38), 0, arms=(-14, -14), swing=(128, 128), mood="shock", mouth="closed")
scene_("pmute", pmute, ((2350.1, -3.7, 1.95), (2350.0, 0.4, 1.95), 46), "planet")
def pcrowd(m=None):
    X = 2400.0; planet_set(X); dome(X + 2.6, 6.8); folks(X, ((-1.0, -1.6, 0, 8), (0.05, -2.1, 0, 0), (1.05, -1.6, 0, -8), (-0.55, 0.0, 0, 5), (0.6, 0.1, 0, -5)), arms=(6, 6), mood="shock", mouth="closed")
scene_("pcrowd", pcrowd, ((2400.05, -6.2, 1.7), (2400.0, -1.0, 1.55), 43), "planet")
def pboots():
    X = 2300.0; planet_set(X); astronaut((X, -1.6, 0.42), 14, arms=(60, 60), legs=(8, -8), splay=6); drift(RIGS, 1, 0.1, 3)
    for k, (x, y) in enumerate(((-0.6, -1.9), (0.55, -1.4), (0.2, -2.2))): ball(0.08, noisy("8b4470", "b8628a", 3, 0.95, bump=0.5), (X + x, y, 0.32 + 0.1*k), None, sub=1, rough=0.12, seed=k, smooth=False)
scene_("pboots", pboots, ((2300.5, -4.3, 0.42), (2300.0, -1.5, 0.62), 50), "planet")
def bird(x, y, z, s=1.0, rz=-30):
    g = empty((x, y, z), rz, scale=s); white, red, beak = cloth("fbf7ef"), cloth("d3142d"), mat("f0a030", 0.5)
    block((0.5, 0.72, 0.46), white, (0, 0.05, 0.5), g, bevel=0.07); block((0.32, 0.32, 0.42), white, (0, -0.32, 0.86), g, bevel=0.05); block((0.16, 0.2, 0.08), beak, (0, -0.54, 0.86), g, bevel=0.015); block((0.1, 0.1, 0.14), red, (0, -0.5, 0.74), g, bevel=0.02); block((0.3, 0.2, 0.3), white, (0, 0.46, 0.68), g, (24, 0, 0), 0.04)
    for q in range(3): block((0.08, 0.12, 0.14 + 0.05*(q == 1)), red, (0, -0.42 + 0.12*q, 1.12), g, bevel=0.02)
    for s_ in (-1, 1): block((0.08, 0.42, 0.28), cloth("efe6d6"), (s_*0.28, 0.08, 0.52), g, bevel=0.03); ball(0.035, mat("141414", 0.2), (s_*0.165, -0.38, 0.93), g, sub=2); rod((s_*0.12, 0, 0.3), (s_*0.12, 0, 0.04), 0.025, beak, g, n=8); block((0.12, 0.2, 0.03), beak, (s_*0.12, -0.05, 0.02), g, bevel=0.008)
    return g
def pchicken():
    X = 2400.0; planet_set(X); g = astronaut((X - 0.78, -1.5, 0.75), 16, arms=(20, 86), mouth="open"); block((1.35, 0.07, 1.15), mat("2a3150", 0.4), (X + 0.42, -0.9, 2.0), None, bevel=0.04); block((1.23, 0.08, 1.03), mat("bfeaff", 0.4, emit=0.5), (X + 0.42, -0.92, 2.0), None, bevel=0.02); b_ = bird(X + 0.5, -1.02, 1.55, 0.72, -32); drift(RIGS, 1, 0.08, 4)
    alien((X + 1.0, 1.6, 1.2), -20, *SKINS[2], arms=(30, 30), mood="shock", mouth="closed"); alien((X - 1.4, 1.8, 1.6), 20, *SKINS[1], arms=(30, 30), mood="shock", mouth="closed")
scene_("pchicken", pchicken, ((2400.05, -6.0, 1.9), (2400.0, 0.2, 2.0), 43), "planet")
def phigh():
    X = 2450.0; planet_set(X); [dome(X + x, y, 0.8) for x, y in ((-2.4, 3.0), (1.9, 2.2), (0.0, 6.0), (4.6, 6.6), (-5.0, 7.5))]; a_ = astronaut((X - 0.2, -1.6, 4.3), 8, arms=(110, 120), splay=20, legs=(24, -20), mouth="open"); folks(X, ((1.1, -0.4, 4.7, -16), (-1.35, 0.3, 5.1, 18), (0.75, 1.8, 3.6, -8)), arms=(110, 120), splay=18, legs=(-20, 22), mood="shock", mouth="open"); drift(RIGS, 1, 0.12, 9)
scene_("phigh", phigh, ((2450.1, -6.6, 7.6), (2450.0, 0.2, 4.2), 40), "planet", (0,), 1.05)
def pyell(m): X = 2300.0; planet_set(X); g = astronaut((X, -2.0, 1.1), 0, arms=(128, 128), splay=14, mood="sad", mouth=m); drift(RIGS, 2, 0.05, 6, 20)
scene_("pyell", pyell, ((2300.1, -5.2, 2.35), (2300.0, -1.8, 2.62), 47), "planet", talks=True)
def psnort(): X = 2400.0; planet_set(X); alien((X, -2.1, 0.9), -6, arms=(24, 24), mood="happy", mouth="open"); drift(RIGS, 4, 0.05, 6)
scene_("psnort", psnort, ((2400.1, -5.0, 2.4), (2400.0, -1.9, 2.48), 48), "planet")
def plaugh():
    X = 2400.0; planet_set(X); dome(X - 2.8, 6.6); folks(X, ((-1.05, -1.5, 0, 10), (0.0, -2.0, 0, 0), (1.05, -1.5, 0, -10), (-0.55, 0.1, 0, 5), (0.6, 0.2, 0, -5)), arms=(26, 26), mood="happy", mouth="open"); hop(RIGS, 6, 0.06, 12)
scene_("plaugh", plaugh, ((2400.05, -6.2, 1.7), (2400.0, -1.0, 1.5), 43), "planet")
def pheap():
    X = 2300.0; planet_set(X); g = astronaut((X - 0.1, -1.7, 0.0), 0, arms=(70, 70), legs=(88, 88), splay=18, mood="shock", mouth="open"); g.location.z = -0.42
    for k, (x, y, rz, lean) in enumerate(((-1.15, -0.7, 24, -14), (1.05, -0.6, -26, 16), (-0.5, 0.7, 10, 12), (0.75, 0.9, -14, -18))):
        h_, s_ = SKINS[k]; q = alien((X + x, y, -0.42), rz, h_, s_, arms=(60, 110) if k % 2 else (110, 60), legs=(88, 84), splay=16, mood="happy", mouth="open"); q.rotation_euler.y = math.radians(lean)
    TICKS.append(smoke([(X + x, -1.4 + 0.3*(k % 2), 0.1) for k, x in enumerate((-1.6, -0.8, 0.8, 1.6, 0.1))], "c98aa6"))
scene_("pheap", pheap, ((2300.1, -5.9, 2.2), (2300.0, -0.6, 0.85), 43), "planet")
def pstage():
    X = 2350.0; planet_set(X); stage(X, 0.6); astronaut((X - 0.05, 0.5, 0.38), 0, arms=(40, 40), mood="sad", mouth="closed"); n = len(RIGS); folks(X, ((-1.5, -2.0, 0, 150), (-0.55, -2.5, 0, 172), (0.6, -2.5, 0, 188), (1.55, -2.0, 0, 210)), arms=(120, 120)); hop(RIGS[n:], 4, 0.09, 14)
scene_("pstage", pstage, ((2350.1, -7.6, 2.5), (2350.0, 0.6, 1.7), 42), "planet")
def pfixed(back=False):
    X = 2300.0; planet_set(X); rocket(X + 0.3, 2.4, 0, False)
    if back: astronaut((X - 0.25, -2.2, 0), 180, arms=(6, 6)); folks(X, ((-1.45, 0.6, 0, 16), (1.75, 0.4, 0, -18), (-2.0, 1.7, 0, 20)), arms=(10, 130), mood="sad", mouth="closed")
    else: folks(X, ((-1.25, -0.9, 0, 10), (1.35, -0.7, 0, -12), (-0.35, -1.7, 0, 4), (1.95, 0.9, 0, -16)), arms=(130, 130), mood="happy", mouth="open"); hop(RIGS, 4, 0.1, 14)
scene_("pfixed", pfixed, ((2300.0, -7.0, 1.6), (2300.2, 0.8, 2.05), 40), "planet"); scene_("pleave", lambda: pfixed(True), ((2300.2, -6.6, 1.95), (2300.1, 1.0, 1.95), 41), "planet")

# ================================================================ more hotel
def lobby(X=2500.0):
    slab(6.4, 11, mat("8a6242", 0.7), X, -2.2); box((6.4, 0.2, 7.0), pattern("2f5a52", "siding"), (X, 2.8, 3.5), bevel=0); box((6.4, 0.26, 1.1), wood_of("5b3420"), (X, 2.76, 0.55), bevel=0); [see_through(box((0.2, 10, 7.0), pattern("2f5a52", "siding"), (X + s*3.2, -2.2, 3.5), bevel=0)) for s in (-1, 1)]
    for s in (-1, 1): glow_lamp(X + s*1.95, 2.5, 2.75, 55)
    framed(X, 2.66, 2.7, 1.5, 1.1, "a5683f"); lamp((X, -3.2, 3.2), 120, (1, 0.85, 0.66), 0.8)
def hface(m): X = 2500.0; lobby(X); bellboy((X, -2.2, 0), 5, arms=(20, 44), mouth=m)
scene_("hface", hface, ((2500.15, -5.3, 1.6), (2500.0, -2.0, 1.55), 48), "hotel", talks=True); scene_("hvote", hface, ((2500.1, -6.6, 1.75), (2500.0, -1.0, 1.25), 48), "hotel", talks=True)
def hboss(m): X = 2500.0; lobby(X); manager((X, -2.2, 0), -5, arms=(16, 56), mood="shock", mouth=m)
scene_("hboss", hboss, ((2500.0, -5.3, 1.6), (2500.0, -2.0, 1.55), 48), "hotel", talks=True)
def candle(x, y, z): rod((x, y, z), (x, y, z + 0.24), 0.03, mat("f7f2e2", 0.6)); f = ball(0.04, mat("ffb347", 0.4, emit=5), (x, y, z + 0.3), None, (0.75, 0.75, 1.5), 3); lamp((x, y - 0.2, z + 0.45), 5, (1, 0.7, 0.36), 0.15); TICKS.append(lambda t, f=f: setattr(f, "scale", (1 + 0.1*wave(t, 5), 1, 1 + 0.22*wave(t, 7))))
def dinner(X, y=-0.4):
    rod((X, y, 0), (X, y, 0.72), 0.09, wood_of("3a2416")); rod((X, y, 0.72), (X, y, 0.78), 0.92, cloth("f4efe2"), n=48); rod((X, y, 0.45), (X, y, 0.74), 0.93, cloth("efe8d8"), r2=0.92, n=48)
    for s in (-1, 1): rod((X + s*0.52, y - 0.1, 0.78), (X + s*0.52, y - 0.1, 0.8), 0.23, mat("ffffff", 0.25), n=36); rod((X + s*0.52, y - 0.1, 0.8), (X + s*0.52, y - 0.1, 0.806), 0.16, mat("dfe6ee", 0.25), n=36); [block((0.02, 0.24, 0.012), mat("c9d0db", 0.2, 0.9), (X + s*0.52 + q*0.3, y - 0.1, 0.79), None, bevel=0) for q in (-1, 1)]
    candle(X, y, 0.78); candle(X + 0.13, y + 0.12, 0.78)
def htable(): X = 2500.0; lobby(X); dinner(X); manager((X + 0.15, 0.95, 0), 0, arms=(8, 8), swing=(44, 44), mood="sad", mouth="closed")
scene_("htable", htable, ((2500.05, -5.6, 2.0), (2500.0, 0.4, 1.35), 45), "hotel")
def htalk(): X = 2500.0; lobby(X); dinner(X, -0.6); manager((X + 0.95, 0.35, 0), -28, arms=(6, 6), swing=(20, 20), mood="sad", mouth="closed"); bellboy((X - 1.0, 0.1, 0), 34, arms=(10, 10), swing=(20, 72), mouth="open")
scene_("htalk", htalk, ((2500.0, -6.0, 1.9), (2500.0, 0.0, 1.45), 44), "hotel")
def hplate(): X = 2500.0; lobby(X); dinner(X, -0.4)
scene_("hplate", hplate, ((2500.9, -2.2, 1.65), (2500.42, -0.35, 0.82), 48), "hotel")
def bear(x, y, z, s=1.0, rz=0):
    g = empty((x, y, z), rz, scale=s); fur, pale = cloth("a86a3a"), cloth("e2b98a"); ball(0.27, fur, (0, 0, 0.27), g, (1, 0.85, 1.05), 3); ball(0.18, pale, (0, -0.12, 0.27), g, (1, 0.75, 1.05), 3); ball(0.22, fur, (0, -0.02, 0.68), g, sub=3); ball(0.1, pale, (0, -0.19, 0.63), g, (1, 0.8, 0.8), 3); ball(0.03, mat("2a1a12", 0.3), (0, -0.27, 0.66), g, sub=2)
    for s_ in (-1, 1): ball(0.085, fur, (s_*0.17, 0, 0.86), g, sub=3); ball(0.1, fur, (s_*0.27, -0.06, 0.36), g, (0.9, 0.9, 1.4), 3); ball(0.11, fur, (s_*0.16, -0.22, 0.09), g, (0.95, 1.5, 0.95), 3); ball(0.024, mat("141414", 0.15), (s_*0.075, -0.205, 0.73), g, sub=2)
    block((0.24, 0.05, 0.09), cloth("d3142d"), (0, -0.2, 0.47), g, bevel=0.02); return g
def bedroom_(X):
    slab(6.4, 11, mat("8a6242", 0.7), X, -2.2); box((6.4, 0.2, 7.0), pattern("6d4a63", "siding"), (X, 2.4, 3.5), bevel=0); window(X - 1.2, 2.3, 2.1, True); box((2.3, 1.5, 0.5), wood_of("6f4426"), (X + 0.45, 1.2, 0.25), bevel=0.03); box((2.2, 1.4, 0.24), cloth("f4efe2"), (X + 0.45, 1.2, 0.6), bevel=0.06); glow_lamp(X + 2.1, 2.0, 1.6, 40); lamp((X, -3.0, 3.0), 90, (0.8, 0.82, 1), 0.8)
def hgirl():
    X = 2550.0; bedroom_(X); g = r6((X, -1.4, 0), 6, "f0c9e0", "f0c9e0", "b5532a", mood="sad", arms=(8, 8), swing=(30, 30), mouth="open"); g.scale = (0.78,)*3
scene_("hgirl", hgirl, ((2550.1, -5.0, 1.35), (2550.0, -1.0, 1.2), 46), "hotel")
def hkey():
    X = 2580.0; box((4, 0.2, 5), wood_of("5b3420"), (X, 0.4, 1.8), bevel=0); block((1.0, 0.08, 1.5), wood_of("3a2416"), (X, 0.27, 1.75), None, bevel=0.03); rod((X, 0.25, 2.25), (X, 0.05, 2.25), 0.035, GOLD()); g = empty((X, 0.08, 2.2)); hoop((0, 0, -0.16), 0.15, 0.03, GOLD(), g); rod((0, 0, -0.3), (0, 0, -0.95), 0.04, GOLD(), g); [block((0.17, 0.05, 0.08), GOLD(), (0.1, 0, z), g, bevel=0.008) for z in (-0.78, -0.92)]
    block((0.42, 0.03, 0.42), cloth("7a1431"), (-0.24, -0.02, -0.5), g, (0, 12, 0), 0.02); lamp((X - 0.8, -1.8, 2.8), 60, (1, 0.8, 0.5), 0.3); lamp((X + 0.7, -1.4, 1.2), 26, (0.45, 1, 0.82), 0.3)
    for x, segs in ((-0.37, (1, 2)), (-0.19, (0, 1, 2, 3, 4))):
        for q, (dx, dz, w, h_) in enumerate(((0, 0.1, 0.1, 0.025), (0.05, 0.05, 0.025, 0.1), (0.05, -0.05, 0.025, 0.1), (0, -0.1, 0.1, 0.025), (0, 0, 0.1, 0.025))):
            if q in segs: block((w, 0.02, h_), mat("ffd23c", 0.3, emit=0.8), (x + dx, -0.045, -0.5 + dz), g, bevel=0)
    TICKS.append(lambda t: setattr(g.rotation_euler, "y", 0.14*wave(t)))
scene_("hkey", hkey, ((2580.15, -2.6, 1.95), (2580.0, 0.2, 1.72), 50), "hotel")
def closed13(X, open_=0.0):
    box((6, 0.2, 7), pattern("4b2f4a", "siding"), (X, 1.0, 3.5), bevel=0); slab(6, 8, mat("5b3420", 0.7), X, -2.6); box((1.9, 8, 0.03), cloth("7a1431"), (X, -2.8, 0.02), bevel=0); block((1.75, 0.16, 2.95), wood_of("3a1c12"), (X, 0.9, 1.47), None, bevel=0.03); block((1.45, 0.17, 2.7), mat("8ff0d2", 0.5, emit=1.3), (X, 0.88, 1.36), None, bevel=0)
    g = empty((X - 0.69, 0.78, 0)); g.rotation_euler.z = -math.radians(open_); block((1.38, 0.1, 2.58), wood_of("5a2417"), (0.69, 0, 1.33), g, bevel=0.02); [block((0.98, 0.04, 0.95), wood_of("47190f"), (0.69, -0.05, z), g, bevel=0.03) for z in (0.75, 1.95)]; ball(0.075, GOLD(), (1.22, -0.12, 1.25), g, sub=3)
    for x, segs in ((0.5, (1, 2)), (0.86, (0, 1, 2, 3, 4))):
        for q, (dx, dz, w, h_) in enumerate(((0, 0.16, 0.17, 0.045), (0.085, 0.08, 0.045, 0.17), (0.085, -0.08, 0.045, 0.17), (0, -0.16, 0.17, 0.045), (0, 0, 0.17, 0.045))):
            if q in segs: block((w, 0.04, h_), GOLD(), (x + dx, -0.09, 1.95 + dz), g, bevel=0)
    for s in (-1, 1): glow_lamp(X + s*1.35, 0.7, 2.2, 20)
    glow = [bpy.data.lights.new("g", "POINT") for _ in range(2)]
    for l, z in zip(glow, (0.15, 1.2 if open_ else 0.2)): l.energy = 60; l.color = (0.45, 1, 0.82); link(bpy.data.objects.new("g", l)).location = (X, 0.1 if not open_ else -0.2, z)
    TICKS.append(lambda t: [setattr(l, "energy", 60 + 25*wave(t, 1)) for l in glow]); return g
def hdoor(): closed13(2620.0)
scene_("hdoor", hdoor, ((2620.2, -4.2, 1.2), (2620.0, 0.8, 1.45), 44), "hotel")
def hopen():
    X = 2620.0; closed13(X, 58); g = r6((X + 0.18, 0.55, 0), 0, "23242c", "23242c", "d9d9de", arms=(6, 6), mood="happy", mouth="closed"); bowler(RIGS[-1]["head"])
def bowler(h): block((1.75*U, 1.75*U, 0.12*U), cloth("2b2d36"), (0, 0, 0.98*U), h, bevel=0.01); ball(0.62*U, cloth("2b2d36"), (0, 0, 1.0*U), h, (1, 1, 1.05), 3); block((1.27*U, 1.27*U, 0.2*U), cloth("7a1431"), (0, 0, 1.12*U), h, bevel=0.02)
scene_("hopen", hopen, ((2620.3, -4.6, 1.5), (2620.05, 0.8, 1.45), 44), "hotel")
def gentleman(loc, rz=0, **k): g = r6(loc, rz, "2f3d5c", "2f3d5c", "d9d9de", mood=k.pop("mood", "happy"), **k); bowler(RIGS[-1]["head"]); block((0.62*U, 0.1*U, 0.3*U), cloth("f0a72c"), (0, -0.6*U, 3.72*U), g, bevel=0.03); return g
def heap(X, n=11, low=0.0):
    p = random.Random(n)
    for x in [-2.9 + 0.42*q for q in range(15)]:
        for y in (1.3, 1.9, 2.5):
            for lvl in range(int((0.5 + 0.6*(y - 0.9) + 0.2*abs(x))/0.3)):
                c_ = p.choice(SHIRTS); at = (X + x + p.uniform(-.1, .1), y + p.uniform(-.1, .1), 0.16 + 0.3*lvl); spin = (p.uniform(-22, 22), p.uniform(-22, 22), p.uniform(0, 90)); kind = p.random()
                if kind < 0.45: block((0.46, 0.34, 0.3), wood_of(p.choice(("a86f3c", "7a3f22", "5b3420"))), at, None, spin, 0.03); block((0.48, 0.05, 0.32), GOLD(), at, None, spin, 0.01)
                elif kind < 0.7: ball(0.2, cloth(c_), at, None, (1, 1, 0.9), 2)
                else: block((0.36, 0.26, 0.09), cloth(c_), at, None, spin, 0.01); block((0.34, 0.27, 0.06), mat("f4efe2", 0.8), at, None, spin, 0)
def room13(X):
    slab(7.0, 11, mat("8a6242", 0.7), X, -2.0); box((7.0, 0.2, 7.4), pattern("35506b", "siding"), (X, 3.2, 3.7), bevel=0); [see_through(box((0.2, 11, 7.4), pattern("35506b", "siding"), (X + s*3.5, -2.0, 3.7), bevel=0)) for s in (-1, 1)]; heap(X); lamp((X, -2.6, 3.4), 130, (1, 0.86, 0.68), 0.8)
def orbs(X, spots):
    made = [(ball(0.09 + 0.03*(k % 3), mat(("4fe0b8", "ffc04a", "a47bff")[k % 3], 0.5, emit=0.95), (X + x, y, z), None, sub=3), z, k*0.17) for k, (x, y, z) in enumerate(spots)]; [lamp((X + x, y - 0.3, z), 26, ((0.5, 1, 0.86), (1, 0.86, 0.55), (0.75, 0.62, 1))[k % 3], 0.3) for k, (x, y, z) in enumerate(spots[:3])]
    TICKS.append(lambda t: [setattr(o.location, "z", z + 0.09*wave(t, 1, late)) for o, z, late in made])
def hbear():
    X = 2700.0; room13(X); bear(X + 0.05, 0.75, 1.12, 1.25, 8); block((0.95, 0.7, 0.55), wood_of("a86f3c"), (X, 0.8, 0.28), None, bevel=0.03); block((0.75, 0.6, 0.5), wood_of("7a3f22"), (X + 0.05, 0.8, 0.82), None, (0, 0, 14), 0.03); orbs(X, ((-1.1, 0.6, 2.4), (1.2, 0.9, 2.7), (0.7, 1.4, 1.4)))
scene_("hbear", hbear, ((2700.2, -3.0, 1.75), (2700.0, 0.8, 1.6), 46), "hotel")
def hlights():
    X = 2700.0; room13(X); bellboy((X - 0.32, -1.5, 0), 34, arms=(10, 10), swing=(0, 122), mood="happy", mouth="closed"); orbs(X, ((0.3, -2.1, 1.78), (1.1, -0.6, 2.5), (-1.2, 0.0, 2.75), (0.6, 0.4, 3.1), (1.3, 0.6, 1.7), (-0.4, 0.8, 3.4)))
scene_("hlights", hlights, ((2700.1, -5.8, 1.8), (2700.0, 0.0, 1.85), 45), "hotel")
def hmemory(): X = 2700.0; room13(X); orbs(X, ((0.0, -1.2, 2.0), (0.85, -0.4, 2.7), (-0.85, -0.6, 1.45), (0.7, -0.9, 1.35), (-0.75, 0.0, 2.8), (0.1, 0.4, 3.2), (1.4, 0.2, 2.0), (-1.5, 0.3, 2.1)))
scene_("hmemory", hmemory, ((2700.0, -4.6, 1.9), (2700.0, 0.0, 2.1), 46), "hotel")
def holdman():
    X = 2700.0; room13(X); block((1.0, 0.55, 0.62), wood_of("7a3f22"), (X + 0.15, 0.3, 0.3), None, bevel=0.04); [block((0.08, 0.57, 0.64), GOLD(), (X + 0.15 + s*0.3, 0.3, 0.3), None, bevel=0.01) for s in (-1, 1)]; sitting(gentleman, X + 0.15, 0.12, 0.05, 0, "23242c", arms=(4, 4), swing=(36, 36), mouth="closed"); orbs(X, ((-1.2, 0.2, 2.5), (1.35, 0.4, 2.7), (0.9, 0.9, 3.3)))
scene_("holdman", holdman, ((2700.0, -5.4, 1.75), (2700.1, 0.3, 1.35), 45), "hotel")
def holdsays(m): X = 2700.0; room13(X); gentleman((X, -1.9, 0), -5, arms=(12, 40), mouth=m); orbs(X, ((-1.0, 0.0, 2.5), (1.1, 0.2, 2.7), (0.8, 0.9, 1.7)))
scene_("holdsays", holdsays, ((2700.1, -5.0, 1.65), (2700.0, -1.8, 1.6), 48), "hotel", talks=True)
def hphoto():
    X = 2660.0; box((5, 0.2, 6), pattern("35506b", "siding"), (X, 2.2, 2), bevel=0); block((2.1, 0.12, 2.6), GOLD(), (X, 0.0, 1.7), None, bevel=0.04); box((1.85, 0.08, 2.35), mat("d9c08c", 0.7), (X, -0.04, 1.7), bevel=0); g = manager((X, -0.2, 0.42), 0, arms=(6, 6), mood="happy", mouth="open"); g.scale = (1.0, 0.16, 1.0)
    for z in (0.35,): box((2.3, 0.5, 0.9), mat("35506b", 0.9), (X, -0.3, z - 0.22), bevel=0)
    block((2.1, 0.2, 0.16), GOLD(), (X, -0.36, 0.62), None, bevel=0.03); lamp((X - 1.0, -2.4, 2.8), 110, (1, 0.82, 0.56), 0.5)
scene_("hphoto", hphoto, ((2660.2, -5.0, 1.8), (2660.0, 0.0, 1.62), 44), "hotel")
def hrun():
    hhall(); RIGS[0]["root"].rotation_euler.z = math.radians(4); RIGS[0]["root"].location.y = -0.9; b_ = bear(0.0, -0.42, 0.72, 0.62); b_.parent = RIGS[0]["root"]; TICKS.append(lambda t: runner(RIGS[0], t, lean=14, reach=40))
scene_("hrun", hrun, ((2600.2, -5.6, 1.5), (2600.0, 2.0, 1.5), 40), "hotel")
