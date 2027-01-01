"""TEST: six new town people. Each has an own outline, colour and job in a story."""
FACES["keen"] = "keen"; OWN = {}; basic_hair = hair_for
def hair_for(h, hexc, style, up):
    if hexc in OWN:
        HAIR[0] = True
        try: OWN[hexc](h, strands(hexc), up)
        finally: HAIR[0] = False
    else: basic_hair(h, hexc, style, up)
def H(h, size, m, at, rot=(0, 0, 0), bevel=0.05, **k): return box([v*U for v in size], m, [v*U for v in at], h, bevel, rot, **k)
def grow(g, s): g.scale = (s,)*3; return g
glossy = lambda c_, rough=0.25, metal=0.0, **k: mat(c_, rough, metal, **k)

# Dot: small, frog raincoat, knows everybody's secrets
def frog(h, m, up):
    green = glossy("57b84a", 0.28)
    H(h, (1.5, 1.42, 0.42), green, (0, 0.1, 0.72), bevel=0.1); H(h, (1.5, 0.45, 1.5), green, (0, 0.62, 0.02), bevel=0.1)
    for s in (-1, 1):
        H(h, (0.24, 1.1, 1.4), green, (s*0.72, 0.22, 0.0), bevel=0.06); ball(0.34*U, green, (s*0.42*U, -0.12*U, 1.12*U), h, sub=4)
        ball(0.24*U, mat("ffffff", 0.15, name="eyewhite"), (s*0.42*U, -0.3*U, 1.16*U), h, (1, 0.7, 1), 4); ball(0.12*U, mat("0d0808", 0.08, name="frogeye"), (s*0.4*U, -0.46*U, 1.16*U), h, (1, 0.4, 1.1), 3)
    for k in range(5): lock(h, m, -0.44 + k*0.22, -0.63, 0.44, 0.27, 0.36, 0.14, rx=180, ry=(k - 2)*7, tip=0.5)
OWN["3b2418"] = frog; OUTFIT["57b84a"] = "hoodie"
def dot(loc, rz=0, **k):
    k.setdefault("swing", (62, 62)); k.setdefault("arms", (-16, -16)); g = r6(loc, rz, "57b84a", "e8c33a", "3b2418", mood="keen", head=1.42, **k); glass = mat("bfe6f2", 0.05, name="jar"); b = glass.node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value = 0.28
    rod((0, -1.75*U, 2.35*U), (0, -1.75*U, 3.85*U), 0.72*U, glass, g); rod((0, -1.75*U, 3.85*U), (0, -1.75*U, 4.08*U), 0.66*U, glossy("d9483b"), g)
    for q, (x, z, r_) in enumerate(((-0.25, 2.8, 0.2), (0.22, 3.1, 0.15), (0.05, 3.45, 0.12), (-0.2, 3.35, 0.09))): ball(r_*U, mat("ffd95a", 0.4, emit=5), (x*U, -1.75*U, z*U), g, sub=3)
    return grow(g, 0.66)

# Officer Ned: tall, thin, enormous moustache, writes a ticket for everything
def police(h, m, up):
    navy, gold = glossy("1f3568", 0.5), glossy("f0bf3a", 0.2, 0.8)
    H(h, (1.36, 1.3, 0.34), navy, (0, 0, 0.68), bevel=0.05); H(h, (1.72, 1.66, 0.42), navy, (0, -0.02, 1.02), (-7, 0, 0), 0.12); H(h, (1.2, 0.62, 0.07), glossy("0c0d12", 0.08), (0, -0.84, 0.56), (-16, 0, 0), 0.02); H(h, (1.38, 1.32, 0.08), gold, (0, 0, 0.58), bevel=0.01)
    ball(0.17*U, gold, (0, -0.84*U, 1.04*U), h, (1, 0.35, 1.15), 3); H(h, (1.3, 0.3, 0.9), m, (0, 0.53, 0.1), bevel=0.05)
    for s in (-1, 1):
        box((0.66*U, 0.24*U, 0.27*U), m, (s*0.3*U, -0.7*U, -0.17*U), h, 0.05, (0, s*20, 0), taper=(0.75, 0.9)); ball(0.13*U, m, (s*0.66*U, -0.68*U, -0.2*U), h, (1, 0.9, 1.1), 3)
OWN["8a5a34"] = police; OUTFIT["27468c"] = "polo"
def ned(loc, rz=0, **k):
    k.setdefault("swing", (0, 74)); k.setdefault("arms", (8, 4)); g = r6(loc, rz, "27468c", "1b2747", "8a5a34", mood="smug", **k); g.scale = (0.96, 0.96, 1.26); hd = RIGS[-1]["head"]; hd.scale = (1, 1, 1/1.26); hd.location.z = 4.53*U
    for leg in RIGS[-1]["legs"]:
        for o in leg.children:
            if o.data.materials[0].name.startswith("clothd3453d"): o.data.materials[0] = glossy("15161b", 0.2)
    hand = RIGS[-1]["arms"][1]; box((0.75*U, 0.06, 0.9*U), mat("fff6c9", 0.7), (0, -0.56*U, -1.75*U), hand, 0.006, (-70, 0, 0)); ball(0.07, glossy("f0bf3a", 0.2, 0.8), (0.45*U, -0.52*U, 3.55*U), g, (1, 0.35, 1.2), 3)
    return g

# Gus: the biggest man in town, a baker, scared of the pigeon
def chef(h, m, up):
    w = plain_cloth("fbf8f0"); H(h, (1.34, 1.3, 0.5), w, (0, 0, 0.8), bevel=0.05)
    for x, y, z, r_ in ((-0.42, 0, 1.3, 0.5), (0.42, 0, 1.3, 0.5), (0, -0.25, 1.42, 0.52), (0, 0.35, 1.4, 0.5), (0, 0, 1.62, 0.46)): ball(r_*U, w, (x*U, y*U, z*U), h, sub=4)
    H(h, (1.3, 0.3, 0.8), m, (0, 0.52, 0.1), bevel=0.05)
    for s in (-1, 1): ball(0.2*U, m, (s*0.2*U, -0.68*U, -0.16*U), h, (1.25, 0.5, 0.6), 3)
OWN["2b1a12"] = chef; OUTFIT["f29bb0"] = "apron"
def gus(loc, rz=0, **k):
    k.setdefault("swing", (0, 66)); k.setdefault("arms", (22, 6)); g = r6(loc, rz, "f29bb0", "6b4a3a", "2b1a12", mood="happy", puff=1.4, head=1.05, **k); hand = RIGS[-1]["arms"][1]
    for a_, s in zip(RIGS[-1]["arms"], (-1, 1)): a_.location.x = s*1.95*U
    w = plain_cloth("fdf6ec"); block((1.9*U, 0.1*U, 2.1*U), w, (0, -0.95*U, 2.75*U), g, bevel=0.03); block((0.7*U, 0.08*U, 0.5*U), plain_cloth("f29bb0"), (0, -1.0*U, 2.6*U), g, bevel=0.02)
    for s in (-1, 1): block((0.2*U, 0.1*U, 0.5*U), w, (s*0.7*U, -0.93*U, 3.95*U), g, bevel=0.02)
    cup = empty((0, -0.3*U, -2.0*U), 0, hand); cup.rotation_euler.x = math.radians(66); rod((0, 0, 0), (0, 0, 0.3*U), 0.14*U, glossy("3aa0c8", 0.5), cup, 0.2*U); ball(0.22*U, glossy("ff8fb8", 0.35), (0, 0, 0.4*U), cup, (1, 1, 0.8), 3); ball(0.07*U, glossy("e02a3a", 0.1), (0, 0, 0.6*U), cup, sub=3)
    return grow(g, 1.22)

# Professor Fizz: inventor. Every machine works, with one thing wrong
def wild(h, m, up):
    p = random.Random(3); H(h, (1.3, 0.34, 1.0), m, (0, 0.52, 0.2), bevel=0.06)
    for s in (-1, 1):
        for q in range(7): lock(h, m, s*(0.72 + 0.16*(q % 2)), -0.1 + 0.11*q, 0.1 + 0.13*q, 0.36, p.uniform(0.9, 1.35), 0.36, ry=s*(96 - q*13), rx=p.uniform(-12, 12), tip=0.15)
    brass = glossy("c9973a", 0.22, 0.85); H(h, (1.3, 1.28, 0.16), glossy("3a2a22", 0.6), (0, 0, 0.5), bevel=0.02)
    for s in (-1, 1): rod((s*0.3*U, -0.58*U, 0.52*U), (s*0.3*U, -0.84*U, 0.56*U), 0.27*U, brass, h); rod((s*0.3*U, -0.8*U, 0.555*U), (s*0.3*U, -0.86*U, 0.565*U), 0.2*U, mat("49e0d0", 0.05, emit=0.6), h)
OWN["f0702a"] = wild; OUTFIT["f1f3f4"] = "suit"
def fizz(loc, rz=0, **k):
    k.setdefault("arms", (20, 138)); g = r6(loc, rz, "f1f3f4", "4a3a6b", "f0702a", mood="keen", **k); hand = RIGS[-1]["arms"][1]; f_ = empty((0, 0, -2.0*U), 0, hand); f_.rotation_euler.y = math.radians(180 - 0)
    rod((0, 0, -0.1*U), (0, 0, 0.5*U), 0.38*U, mat("7dff5a", 0.1, emit=1.6), f_, 0.14*U); rod((0, 0, 0.5*U), (0, 0, 0.85*U), 0.13*U, mat("cfeef2", 0.05), f_)
    for q in range(3): ball((0.1 - 0.02*q)*U, mat("a8ff8a", 0.2, emit=2), ((-0.1 + 0.12*q)*U, 0, (1.05 + 0.25*q)*U), f_, sub=3)
    return g

# Beep: second-hand robot helper, takes every word literally
def beep(loc, rz=0, face="smile", **k):
    k.setdefault("arms", (14, 62)); g = r6(loc, rz, "36b3a8", "2f6f78", "151112", mood="smug", **k); rig = RIGS[-1]; h = rig["head"]; shell, dark, lit = glossy("41c4b6", 0.28, 0.25), glossy("20464d", 0.35, 0.5), mat("7ffcff", 0.3, emit=5)
    for o in list(h.children): bpy.data.objects.remove(o)
    rig.update(eyes=[], lids=[], iris=[])           # his eyes are on the screen, and those blink instead
    for o in family(g):
        if o.type == "MESH": o.data.materials[0] = dark if o.data.materials[0].name.startswith("cloth2f6f") or o.parent in rig["legs"] else shell
    H(h, (1.62, 1.25, 1.34), shell, (0, 0, 0.06), bevel=0.11); H(h, (1.34, 0.1, 1.02), glossy("07141a", 0.06), (0, -0.62, 0.06), bevel=0.05)
    for s in (-1, 1):
        rig["eyes"].append(H(h, (0.2, 0.05, 0.36), lit, (s*0.33, -0.69, 0.2), bevel=0.012)); rod((s*0.8*U, 0, 0.06*U), (s*0.96*U, 0, 0.06*U), 0.26*U, dark, h)
    for x, z in ((-0.28, -0.16), (-0.14, -0.24), (0, -0.26), (0.14, -0.24), (0.28, -0.16)): H(h, (0.13, 0.05, 0.09), lit, (x, -0.69, z), bevel=0.004)
    rod((0.35*U, 0, 0.7*U), (0.55*U, 0, 1.35*U), 0.03*U, dark, h, n=10); ball(0.13*U, mat("ff5a4a", 0.2, emit=3), (0.56*U, 0, 1.4*U), h, sub=3)
    block((1.1*U, 0.08*U, 0.7*U), dark, (0, -0.55*U, 3.15*U), g, bevel=0.02)
    for q, c_ in enumerate(("ff5a4a", "ffd23c", "7dff8a")): ball(0.1*U, mat(c_, 0.2, emit=1.5), ((-0.3 + 0.3*q)*U, -0.6*U, 3.15*U), g, sub=3)
    return g

# Vivi: dares everybody, never explains
def buns(h, m, up):
    H(h, (1.34, 1.2, 0.46), m, (0, 0.08, 0.6), bevel=0.1); H(h, (1.34, 0.36, 1.1), m, (0, 0.52, 0.12), bevel=0.07)
    for s in (-1, 1):
        ball(0.42*U, m, (s*0.56*U, 0.1*U, 1.08*U), h, sub=4); ball(0.2*U, glossy("35d0c0", 0.4), (s*0.47*U, 0.08*U, 0.82*U), h, (1.3, 1.3, 0.5), 3); H(h, (0.18, 0.34, 0.9), m, (s*0.66, -0.3, 0.1), bevel=0.04, taper=(0.8, 0.8))
    for k, w in enumerate((0.42, 0.4, 0.36, 0.34)): lock(h, m, -0.42 + k*0.27, -0.63, 0.5, w, 0.42 - 0.05*k, 0.16, rx=180, ry=-18, tip=0.35)
OWN["ff6fae"] = buns; OUTFIT["ffc42e"] = "hoodie"
def vivi(loc, rz=0, **k):
    k.setdefault("arms", (24, 10)); k.setdefault("skin", "c98b52"); g = r6(loc, rz, "ffc42e", "33394d", "ff6fae", mood="smug", **k); hand = RIGS[-1]["arms"][0]
    b_ = empty((-0.62*U, 0, -1.2*U), 0, hand); box((0.1*U, 0.75*U, 3.0*U), glossy("35d0c0", 0.35), (0, 0, 0), b_, 0.03)
    for z in (-1.0, 1.0):
        for y in (-0.3, 0.3): rod((-0.1*U, y*U, z*U), (-0.3*U, y*U, z*U), 0.16*U, glossy("ff5a7a", 0.4), b_)
    return grow(g, 0.9)

for n_, f_ in {"dot": dot, "ned": ned, "gus": gus, "fizz": fizz, "beep": beep, "vivi": vivi}.items():
    big = {"dot": (1.02, 4.5), "ned": (1.42, 7.1), "gus": (1.3, 7.3), "fizz": (1.2, 5.9), "beep": (1.15, 5.9), "vivi": (1.1, 5.5)}[n_]
    SHOTS[f"cast{n_}_closed"] = ((lambda f_=f_: f_((STREET, -2.2, 0), -4)), [(1.0 if n_ != "dot" else 0.8, (STREET, -2.2, 2.6), None)], ((STREET + 0.3, -2.2 - big[1], big[0] + 0.3), (STREET, -2.2, big[0]), 50), "day")
    OVER[f"cast{n_}"] = (0,)                          # a name sign over the head
