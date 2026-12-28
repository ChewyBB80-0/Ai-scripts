"""The rest of the town. Loaded by render_shots.py, which provides the building blocks (box, rod, r6, tag...).

Each place is built far away from the others, only while one of its own shots is being rendered.
Shot = (people and set, signs, camera, light), the same as in render_shots.py.
"""
if not DETAILED:                    # the plain look has plain colours; look.py has the textured versions
    floor_of = lambda m: m
    stone_of, roof_of, wall_of, wood_of = (lambda c: mat(c, 0.8),)*4

def lamp(loc, energy, colour=(1, 0.8, 0.55), size=0.35):
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = energy; l.color = colour; l.shadow_soft_size = size
    link(bpy.data.objects.new("lamp", l)).location = loc

def slab(w, d, m, x, y, z=0.0):
    box((w, d, 0.2), floor_of(m), (x, y, z - 0.1), bevel=0)

REACH = [3.6]          # how far the ceiling and side walls run on towards the camera
ROOF = [True]          # a shot looking down into a room sets this to False while it builds
def see_through(o):
    """Seen by the camera, but light passes: a ceiling that does not put the room in the dark."""
    o.visible_shadow = o.visible_diffuse = False
    return o

def room(x, y, wall, floor, w=5.4, d=4.6, h=3.3, ceiling="f1ebdd", beams="8a5a35"):
    """Floor, back wall, two sides and a ceiling. Open at the front, like a stage; the ceiling runs on towards the camera."""
    slab(w, d + 6, mat(floor, 0.8), x, y - 3)
    box((w, 0.16, h), mat(wall, 0.9), (x, y + d/2, h/2), bevel=0)
    for s in (-1, 1):
        box((0.16, d, h), mat(wall, 0.9), (x + s*w/2, y, h/2), bevel=0)
        see_through(box((0.16, REACH[0], h), mat(wall, 0.9), (x + s*w/2, y - d/2 - REACH[0]/2, h/2), bevel=0))
    box((w, 0.05, 0.18), mat("f2ede2", 0.7), (x, y + d/2 - 0.1, 0.09), bevel=0)
    if ceiling:
        see_through(box((w + 0.16, d + REACH[0], 0.12), mat(ceiling, 0.9), (x, y - REACH[0]/2, h + 0.06), bevel=0))
        see_through(box((w, 0.1, 0.16), mat(beams, 0.8), (x, y + d/2 - 0.12, h - 0.08), bevel=0))
        for k in range(5): see_through(box((0.2, d + REACH[0], 0.2), wood_of(beams), (x - w/2 + w*(k + 0.5)/5, y - REACH[0]/2, h - 0.1), bevel=0.015))

def window(x, y, z, night=False, w=1.1, h=1.2):
    box((w + 0.16, 0.08, h + 0.16), mat("f4efe2", 0.6), (x, y, z), bevel=0.01)
    box((w, 0.1, h), mat("16245a" if night else "9fd4ff", 0.3, emit=0.5 if night else 0.9), (x, y - 0.01, z), bevel=0)
    box((0.05, 0.12, h), mat("f4efe2", 0.6), (x, y - 0.02, z), bevel=0); box((w, 0.12, 0.05), mat("f4efe2", 0.6), (x, y - 0.02, z), bevel=0)
    if night: rod((x + w*0.2, y - 0.07, z + h*0.22), (x + w*0.2, y - 0.09, z + h*0.22), 0.13, mat("fdf6d0", 0.5, emit=3))

SKIN = ("f2c14e", "f2c14e", "c98b52", "8a5a35", "f0c9a0")
SHIRTS = ("d3453d", "3f7fd9", "f0a72c", "47a55b", "8d5fc4", "e86fa2", "25a3a3", "e8e2d2", "6b6f7a", "c5592d")
HAIRS = ("24190f", "5a331b", "b5532a", "e7b842", "111111", "8a8a92")
def townie(loc, rz, n, **k):
    """A neighbour. The same number always gives the same person."""
    p = random.Random(n)
    return r6(loc, rz, p.choice(SHIRTS), p.choice(("2b2f38", "3a4a6b", "5b4636", "6b6f7a")), p.choice(HAIRS), mood=k.pop("mood", "smug"), **k)

def tophat(h, z=0.0, s=1.0):
    hat = mat("0e0f13", 0.5)
    block((1.9*U*s, 1.9*U*s, 0.14*U*s), hat, (0, 0, z + 0.98*U*s), h); block((1.2*U*s, 1.2*U*s, 1.35*U*s), hat, (0, 0, z + 1.7*U*s), h)
    block((1.24*U*s, 1.24*U*s, 0.24*U*s), mat("d8a728", 0.35, 0.5), (0, 0, z + 1.2*U*s), h)

def mayor(loc, rz=0, hat=True, **k):
    g = r6(loc, rz, "15161c", "15161c", "d9d9de", mood=k.pop("mood", "smug"), **k); h = RIGS[-1]["head"]
    if hat: tophat(h)
    block((0.5*U, 0.05*U, 1.1*U), mat("d8a728", 0.4, 0.4), (0, -0.53*U, 3.3*U), g)
    return g

def teacher(loc, rz=0, **k):
    return r6(loc, rz, "5b7f4a", "4a3a2c", "8a8a92", mood=k.pop("mood", "smug"), **k)

if DETAILED: pigeon = detailed_pigeon

def pal(loc, rz=-25, scale=1.6):      # the pigeon, big enough to act
    pigeon(loc, rz, scale)

def desk(x, y, w=0.9):
    top = mat("c78d4e", 0.6)
    box((w, 0.5, 0.07), top, (x, y, 0.62), bevel=0.015)
    for sx in (-1, 1):
        for sy in (-1, 1): box((0.05, 0.05, 0.6), mat("555a63", 0.5), (x + sx*(w/2 - 0.06), y + sy*0.19, 0.3), bevel=0)

def small_house(x, y, n):
    p = random.Random(n*7 + 3)
    w = p.choice(("e8d6b3", "b9c8cf", "e9c2a0", "d9d4c8", "c9d3b4", "e6cf9e", "d7b0a8")); rf = p.choice(("8a4b36", "4d5560", "6f4337", "7d4a3a", "3f5f7a"))
    g = empty((x, y, 0), p.choice((0, 0, 90, 180)))
    box((2.6, 2.2, 1.9), wall_of(w), (0, 0, 0.95), g, 0.02)
    mesh([(-1.45, -1.25, 1.9), (1.45, -1.25, 1.9), (1.45, 1.25, 1.9), (-1.45, 1.25, 1.9), (-1.45, 0, 2.9), (1.45, 0, 2.9)],
         [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)], roof_of(rf), g, smooth=False)
    for wx in (-0.75, 0.75): box((0.5, 0.06, 0.6), mat("40566b", 0.1, 0.5), (wx, -1.12, 1.05), g, 0)
    box((0.5, 0.06, 1.0), mat("6b3d25", 0.7), (0, -1.12, 0.5), g, 0)

# ---------------------------------------------------------------- the whole town from above (a moving shot)
def town_model(X):
    slab(120, 120, mat("6cae45", 0.95), X, 20)
    for i in range(-3, 4):
        slab(2.4, 90, mat("56575c", 0.9), X + i*9.0, 20, 0.02)
        for j in range(12): slab(0.12, 1.4, mat("e8b93c", 0.8), X + i*9.0, -16 + j*6.4, 0.03)
    for j in range(-1, 5): slab(70, 2.4, mat("56575c", 0.9), X, j*13.0 - 2, 0.025)
    n = 0
    for i in range(-3, 3):
        for j in range(-1, 4):
            for a in (2.6, 6.4):
                for b in (3.2, 8.6):
                    x, y = X + i*9.0 + a, j*13.0 - 2 + b; n += 1
                    if i in (-1, 0) and j == 1: continue          # room for the square
                    if n % 5: small_house(x, y, n)
                    else: voxel_tree(x, y); voxel_tree(x + 1.1, y + 1.3)
    slab(16, 9, mat("cfc4b0", 0.9), X, 17.2, 0.04)                 # the square, with the town hall on it
    hall(X, 19.6, 0.62)
    p = random.Random(5)
    for k in range(90):                                              # tiny people on the roads
        x = X + p.choice((-9, 0, 9)) + p.uniform(-0.9, 0.9); y = p.uniform(-8, 34)
        block((0.34, 0.22, 0.5), mat(p.choice(SHIRTS), 0.8), (x, y, 0.55), None); block((0.3, 0.2, 0.3), mat("2b2f38", 0.8), (x, y, 0.15), None)
        block((0.26, 0.26, 0.26), mat(p.choice(SKIN), 0.75), (x, y, 0.94), None); block((0.28, 0.28, 0.08), mat(p.choice(HAIRS), 0.8), (x, y, 1.1), None)

def hall(X, Y, s=1.0):
    g = empty((X, Y, 0), 0, None, s); stone = stone_of("efe6d2")
    box((9, 4, 0.7), mat("d8cdb6", 0.85), (0, 0, 0.35), g, 0.02)
    for k in range(3): box((4.2, 0.5, 0.23*(3 - k)), mat("cfc3ab", 0.85), (0, -2.2 - 0.4*k, 0.115*(3 - k)), g, 0.01)
    box((8, 3, 3.6), stone, (0, 0.3, 2.5), g, 0.03)
    for x in (-3.2, -1.9, 1.9, 3.2, -0.75, 0.75): rod((x, -1.6, 0.7), (x, -1.6, 4.1), 0.2, mat("fbf6e9", 0.6), g)
    box((8.6, 3.9, 0.35), stone, (0, 0, 4.3), g, 0.02)
    mesh([(-4.3, -1.95, 4.47), (4.3, -1.95, 4.47), (4.3, 1.95, 4.47), (-4.3, 1.95, 4.47), (0, -1.95, 5.9), (0, 1.95, 5.9)],
         [(0, 1, 4), (2, 3, 5), (1, 2, 5, 4), (3, 0, 4, 5), (0, 3, 2, 1)], roof_of("4d6f8a"), g, smooth=False)
    box((1.3, 0.1, 2.2), mat("5b3420", 0.6), (0, -1.23, 1.8), g, 0.02)
    for x in (-2.6, 2.6): box((0.9, 0.1, 1.5), mat("40566b", 0.1, 0.5), (x, -1.23, 2.4), g, 0)

AERIAL = 90
def aerial(t):
    X = 400.0; e = t*t*(3 - 2*t)
    return ((lambda: town_model(X)), [(5.0, (X - 5.5, 7.0, 6.2), 2.2), (4.4, (X + 5.2, 15.0, 7.4), 2.6), (4.4, (X - 3.6, 25.0, 9.0), 3.0)],
            ((X + 3.5 - 4*e, -27 + 7*e, 25 - 7.5*e), (X, 13 + 1.5*e, 1.5), 34), "day")
for i in range(AERIAL): SHOTS[f"aerial_{i:02d}"] = aerial(i/(AERIAL - 1))

# ---------------------------------------------------------------- rooms and streets
for m in MOUTHS:
    def bedroom(m=m):
        X = 500.0; room(X, 0, "4a5a86", "8a6242", ceiling=ROOF[0] and "3f4c74", beams="5b3a24")
        window(X + 1.35, 2.2, 1.85, night=True)
        box((1.5, 2.2, 0.42), mat("7a4a2a", 0.6), (X - 1.5, 1.0, 0.24), bevel=0.03); box((1.42, 2.05, 0.24), mat("3f7fd9", 0.9), (X - 1.5, 0.95, 0.55), bevel=0.07)
        box((1.0, 0.45, 0.2), mat("f4efe2", 0.9), (X - 1.5, 1.8, 0.75), bevel=0.07)
        box((0.6, 0.5, 0.6), mat("7a4a2a", 0.6), (X - 0.4, 1.9, 0.3), bevel=0.02); rod((X - 0.4, 1.9, 0.6), (X - 0.4, 1.9, 0.85), 0.05, mat("d8a728", 0.4, 0.5)); rod((X - 0.4, 1.9, 0.85), (X - 0.4, 1.9, 1.15), 0.22, mat("ffe9a8", 0.6, emit=2.5), r2=0.13)
        for k, c in enumerate(("d3453d", "f0a72c", "47a55b")): box((0.5, 0.04, 0.66), mat(c, 0.8), (X - 1.95 + k*0.62, 2.2, 2.25), bevel=0)
        lamp((X - 0.4, 1.3, 1.5), 60); lamp((X + 0.4, -2.6, 2.6), 90, (0.75, 0.82, 1), 0.8)
        hero((X + 0.3, -1.2, 0), -4, arms=(20, 20), mouth=m); pal((X - 0.95, -0.02, 0.45), 22, 2.2)
    SHOTS[f"bedroom_{m}"] = (bedroom, [(1.25, (500.0 - 0.1, 0.6, 2.62), 0.6)], ((500.2, -6.3, 1.75), (499.95, 0.0, 1.5), 43), "night")

    def school(m=m):
        X = 600.0; room(X, 0.6, "e6dcc0", "b98a5a", w=6.4)
        box((2.9, 0.1, 1.45), mat("7a4a2a", 0.6), (X - 0.7, 2.8, 2.5), bevel=0.02); window(X + 2.3, 2.85, 1.9, w=0.9)
        teacher((X + 1.12, 1.95, 0), -10, arms=(110, 12))
        for k, (dx, dy) in enumerate(((-1.75, 0.0), (0.1, 0.35), (1.75, -0.75))):
            desk(X + dx, dy); townie((X + dx, dy + 0.45, 0), 0, 30 + k, arms=(12, 12))
        desk(X - 0.55, -1.75); hero((X - 0.55, -1.25, 0), 0, arms=(14, 14), mouth=m)
        for k, c in enumerate(("d3453d", "3f7fd9", "f0a72c", "47a55b")): box((0.5, 0.36, 0.09), mat(c, 0.7), (X + 1.95 + (k % 2)*0.03, -0.5, 0.7 + k*0.09), bevel=0.01)
    SHOTS[f"school_{m}"] = (school, [(2.7, (600.0 - 0.7, 2.7, 2.5), 0.01)], ((600.25, -7.2, 2.25), (599.95, 0.2, 1.6), 41), "indoor")

    def shop(m=m):
        X = 700.0; room(X, 0.4, "cfe6dc", "d9cdb8", w=6.0); p = random.Random(3)
        for lvl in range(4):
            box((5.2, 0.5, 0.07), mat("a86f3c", 0.6), (X, 2.4, 0.55 + lvl*0.62), bevel=0)
            for k in range(15):
                h = p.uniform(0.24, 0.48); box((0.27, 0.27, h), mat(p.choice(SHIRTS), 0.6), (X - 2.4 + k*0.34, 2.35, 0.59 + lvl*0.62 + h/2), bevel=0.02)
        box((3.4, 0.7, 0.95), wood_of("a86f3c"), (X + 0.9, 0.3, 0.475), bevel=0.03); box((3.6, 0.85, 0.08), mat("f4efe2", 0.5), (X + 0.9, 0.3, 0.99), bevel=0.02)
        box((0.5, 0.4, 0.34), mat("3a3f4a", 0.5), (X + 1.9, 0.3, 1.2), bevel=0.03)
        r6((X + 0.85, 1.05, 0), -4, "f4efe2", "2b2f38", "24190f", mood="smug", arms=(12, 60)); hero((X - 0.62, -1.35, 0), 12, arms=(20, 64), mouth=m)
    SHOTS[f"shop_{m}"] = (shop, [(1.25, (700.0 + 0.95, 1.5, 2.72), 0.2), (0.9, (700.0 - 0.62, -1.1, 2.3), 0.1)], ((700.05, -6.9, 1.95), (700.12, 0.0, 1.55), 41), "indoor")

    def cityhall(m=m):
        X = 800.0; slab(60, 60, mat("cfc4b0", 0.9), X, 10); hall(X, 6.5)
        for s in (-1, 1): voxel_tree(X + s*5.6, 4.6); rod((X + s*2.6, 3.0, 0), (X + s*2.6, 3.0, 3.4), 0.04, mat("9a9ea6", 0.35, 0.9)); box((0.9, 0.03, 0.55), mat("d3142d", 0.7), (X + s*2.6 + 0.47, 3.0, 3.1), bevel=0)
        box((1.0, 0.5, 1.0), mat("5b3420", 0.6), (X, 1.75, 0.95), bevel=0.03); box((1.7, 1.5, 0.45), mat("a2937a", 0.8), (X, 2.2, 0.22), bevel=0.02)
        mayor((X, 2.45, 0.45), 0, arms=(70, 130), mouth=m)
        for k in range(7): townie((X - 1.95 + (k % 4)*1.3 + (0.65 if k > 3 else 0), -1.7 - (k//4)*1.0, 0), 180, 50 + k, arms=(8, 8))
    SHOTS[f"cityhall_{m}"] = (cityhall, [(2.5, (800.0, 3.6, 4.15), 0.3)], ((800.4, -8.2, 2.35), (800.0, 2.4, 2.2), 45), "day")

    def secret(m=m):
        X = 900.0; room(X, 0.4, "3a2f45", "2a2230", w=6.0, ceiling="2b2336", beams="4b5160")
        box((3.5, 0.18, 1.85), mat("20222b", 0.4, 0.4), (X, 2.55, 2.15), bevel=0.03)
        for s in (-1, 1):
            box((0.7, 0.6, 2.6), mat("4b5160", 0.4, 0.5), (X + s*1.95, 1.9, 1.3), bevel=0.03)
            for k in range(6): box((0.12, 0.04, 0.12), mat(("ff4b42", "3ef57a", "facc15")[(k + (s > 0)) % 3], 0.4, emit=4), (X + s*1.95 - 0.18 + 0.18*(k % 3), 1.58, 1.5 + 0.3*(k//3)), bevel=0)
        box((2.0, 0.7, 0.1), mat("5b3420", 0.4), (X + 0.1, 0.4, 0.95), bevel=0.02); box((1.9, 0.6, 0.9), mat("6b4027", 0.5), (X + 0.1, 0.4, 0.45), bevel=0.02)
        rod((X - 0.3, 0.3, 1.0), (X - 0.3, 0.3, 1.14), 0.17, mat("d3142d", 0.35, emit=1.5))
        mayor((X + 0.72, 1.05, 0), -4, arms=(60, 74), mouth=m)       # beside the sign, so his hat shows
        lamp((X, 1.9, 2.95), 260, (0.45, 0.72, 1), 0.7); lamp((X - 1.3, -2.6, 2.5), 420, (1, 0.8, 0.62), 0.9)
    SHOTS[f"secret_{m}"] = (secret, [(2.0, (900.0 - 0.72, 2.42, 2.3), 0.01)], ((899.7, -6.4, 1.75), (900.02, 0.6, 1.62), 41), "night")

    def forest(m=m):
        X = 1000.0; p = random.Random(8); slab(60, 60, noisy("22381f", "2f4a26", 5, 0.95), X, 14)
        for k in range(46):
            x, y = X + p.uniform(-8, 8), p.uniform(1.6, 17)
            if abs(x - X) < 0.8 + y*0.06: continue
            h = p.uniform(3.2, 5.6); rod((x, y, 0), (x, y, h), 0.17, mat("3a2718", 0.9))
            for q in range(3): rod((x, y, 1.3 + q*h*0.24), (x, y, 1.3 + q*h*0.24 + h*0.36), 1.15 - q*0.28, mat("1f4030" if k % 2 else "27503a", 0.95), r2=0.04, n=7)
        for x, y, z in ((-1.55, 3.0, 1.35), (1.75, 3.6, 1.8), (1.15, 6.5, 1.5)):
            for s in (-1, 1): box((0.16, 0.04, 0.1), mat("ffd23c", 0.4, emit=7), (X + x + s*0.14, y - 1.2, z), bevel=0)
        hero((X - 0.15, -1.6, 0), 4, arms=(26, 30), swing=(0, 50), mouth=m); rod((X + 0.4, -2.05, 0.95), (X + 0.44, -2.35, 1.0), 0.05, mat("d3142d", 0.4), r2=0.08)
        pal((X - 0.18, -1.58, 1.68), -20, 1.0); lamp((X + 0.5, -2.7, 1.2), 95, (1, 0.93, 0.7), 0.2); lamp((X, 3.2, 4.2), 420, (0.35, 0.5, 1), 1.2)
    SHOTS[f"forest_{m}"] = (forest, [(1.1, (1000.0 - 0.1, 0.2, 2.75), 0.55)], ((1000.25, -6.0, 1.45), (1000.0, 0.0, 1.6), 45), "night")

    def roof(m=m):
        X = 1100.0; slab(120, 120, mat("6cae45", 0.95), X, 30, -4.2)
        for k in range(26): small_house(X - 14 + (k % 7)*4.7, 9 + (k//7)*6.2, 200 + k)
        for o in [o for o in scene.collection.objects if o.name.startswith("e") and o.parent is None and o.location.x > X - 16 and o.location.y > 8]: o.location.z = -4.2
        mesh([(X - 3.6, -3.4, -0.3), (X + 3.6, -3.4, -0.3), (X + 3.6, 0.4, 0.62), (X - 3.6, 0.4, 0.62), (X + 3.6, 4.2, -0.3), (X - 3.6, 4.2, -0.3)], [(0, 1, 2, 3), (3, 2, 4, 5)], mat("8a4b36", 0.85), smooth=False)
        for q in range(7): box((7.2, 0.05, 0.05), mat("6f3a29", 0.85), (X, -3.2 + q*0.52, -0.22 + q*0.126), bevel=0, rot=(13.6, 0, 0))
        box((0.75, 0.75, 1.5), mat("a0503a", 0.85), (X + 1.2, 0.9, 1.0), bevel=0.02); box((0.9, 0.9, 0.14), mat("6f3a29", 0.85), (X + 1.2, 0.9, 1.8), bevel=0.02)
        hero((X - 0.62, 0.15, 0.55), 6, arms=(24, 24), mouth=m); pal((X + 1.2, 0.75, 1.86), 4, 2.7)
    SHOTS[f"roof_{m}"] = (roof, [(1.15, (1100.0 - 0.72, 0.9, 3.25), 0.4), (1.1, (1100.0 + 1.12, 1.0, 3.4), 0.35)], ((1100.3, -6.9, 2.3), (1100.2, 0.4, 2.05), 41), "sunset")

    def jail(m=m):
        X = 1200.0; room(X, 0.4, "8f959c", "6d7278", w=4.6, ceiling="7d838b", beams="5d636b"); window(X, 2.65, 2.5, w=0.8, h=0.5)
        for k in range(4): rod((X - 0.3 + k*0.2, 2.55, 2.2), (X - 0.3 + k*0.2, 2.55, 2.8), 0.025, mat("33363b", 0.4, 0.8))
        box((1.7, 0.7, 0.12), mat("555a63", 0.6), (X + 1.2, 1.9, 0.55), bevel=0.02); box((1.6, 0.65, 0.12), mat("c9c2b0", 0.9), (X + 1.2, 1.9, 0.66), bevel=0.04)
        r6((X, -0.1, 0), 4, "f08a24", "f08a24", "151112", mood="shock", shades=True, arms=(24, 24), swing=(75, 75), mouth=m)
        for k in range(12): rod((X - 2.2 + k*0.4, -1.0, 0), (X - 2.2 + k*0.4, -1.0, 3.3), 0.045, mat("44484f", 0.35, 0.85))
        for z in (0.12, 1.02, 3.1): box((4.6, 0.09, 0.1), mat("44484f", 0.35, 0.85), (X, -1.0, z), bevel=0)
    SHOTS[f"jail_{m}"] = (jail, [(1.4, (1200.0, -1.25, 2.62), 0.01)], ((1200.2, -6.0, 1.6), (1200.0, 0.0, 1.5), 46), "indoor")

def party():
    X = 1300.0; slab(80, 80, mat("cfc4b0", 0.9), X, 20); hall(X, 16, 1.15)
    for s in (-1, 1): voxel_tree(X + s*6.4, 12); house(X + s*9.5, 15, "e9c2a0", "6f4337")
    p = random.Random(12); n = 0
    for row in range(6):
        for k in range(5 + row):
            n += 1; x = X + (k - (4 + row)/2)*(1.24 + row*0.02) + p.uniform(-0.12, 0.12)
            if row == 0 and k == 2: hero((X, -1.6, 0), 0, arms=(160, 160), mood="smug", mouth="open")
            else: townie((x, -1.2 + row*1.45, 0), p.uniform(-14, 14), 70 + n, arms=(p.choice((150, 160, 25)), p.choice((150, 160, 165))), mouth=p.choice(("open", "closed")))
SHOTS["party_closed"] = (party, [(3.4, (1300.0, 9.2, 5.1), 0.8)], ((1300.0, -8.2, 3.1), (1300.0, 2.0, 1.9), 40), "day")

# ---------------------------------------------------------------- close-ups, for when somebody else talks
def closeup(who):
    return [(1.0, (STREET + 0.05, -0.5, 2.5), 0.35)], ((STREET + 0.32, -4.9, 1.72), (STREET + 0.02, -2.0, 1.62), 48), "day"
for m in MOUTHS:
    SHOTS[f"chadsays_{m}"] = ((lambda m=m: chad((STREET, -2.2, 0), -8, arms=(18, 48), mouth=m)), *closeup("chad"))
    SHOTS[f"grannysays_{m}"] = ((lambda m=m: granny((STREET, -2.2, 0), 7, arms=(40, 16), mouth=m)), *closeup("granny"))
    SHOTS[f"mayorsays_{m}"] = ((lambda m=m: (hall(STREET, 6.5), mayor((STREET, -2.2, 0), -6, arms=(20, 60), mouth=m))), [(1.0, (STREET + 0.05, -0.3, 2.95), 0.3)],
                               ((STREET + 0.32, -5.3, 1.8), (STREET + 0.02, -2.0, 1.85), 46), "day")
SHOTS["pigeonsays_closed"] = ((lambda: pal((STREET + 0.12, -1.9, 0.7), -12, 3.6)), [(1.0, (STREET + 0.08, -0.9, 2.42), 0.2)], ((STREET + 0.25, -5.4, 1.45), (STREET, -2.0, 1.75), 46), "day")
for m in MOUTHS:
    SHOTS[f"nohat_{m}"] = ((lambda m=m: (hall(STREET, 6.5), mayor((STREET, -2.2, 0), -6, hat=False, mood="shock", arms=(130, 130), mouth=m))), [(1.15, (STREET + 0.05, -0.3, 2.62), 0.3)],
                           ((STREET + 0.32, -5.3, 1.75), (STREET + 0.02, -2.0, 1.72), 46), "day")
def bird_mayor():
    X = 1400.0; slab(60, 60, mat("cfc4b0", 0.9), X, 10); hall(X, 6.5)
    box((1.0, 0.5, 1.0), mat("5b3420", 0.6), (X, 0.9, 0.5), bevel=0.03); pal((X + 0.05, 0.75, 1.0), -8, 5.0)
    tophat(list(PIGEONS)[-1], 0.19, 0.31)
    for k, dx in enumerate((-2.0, -1.15, 1.2, 2.05, -1.6, 1.65)): townie((X + dx, -1.2 - (k//4)*1.0, 0), 180, 50 + k, arms=(165 if k % 2 else 12, 165 if k % 3 else 12))
SHOTS["birdmayor_closed"] = (bird_mayor, [(1.7, (1400.0, 2.2, 4.35), 0.3)], ((1400.3, -7.2, 2.1), (1400.0, 1.4, 2.35), 45), "day")
