"""Object close-ups: clock, bell, chalkboard, red button, mayor's hat, wanted poster, door, counter board.
Loaded by render_shots.py at the end of setup. Every TICKS motion repeats after t = 1.
"""
TAU = 2*math.pi

def view(X, zc, d, lens, dx=0.0, dz=0.0):
    """Camera for an object centred at height zc, kept a little above the middle so captions miss it."""
    z = zc - 0.07*36/lens*d
    return ((X + dx, -d, z + dz), (X, 0, z), lens)

def lathe(profile, m, loc, parent=None, n=48, smooth=True):
    """Spin an outline [(radius, height), ...] round the upright axis."""
    v = [(r_*math.cos(TAU*i/n), r_*math.sin(TAU*i/n), z) for r_, z in profile for i in range(n)]
    f = [(k*n + i, k*n + (i + 1) % n, (k + 1)*n + (i + 1) % n, (k + 1)*n + i) for k in range(len(profile) - 1) for i in range(n)]
    return mesh(v, f, m, parent, loc, smooth=smooth)

def hoop(c, R, r_, m, parent=None, a0=0.0, a1=TAU, n=64):
    """A round rim facing the camera."""
    pts = [(c[0] + R*math.cos(a0 + (a1 - a0)*i/n), c[1], c[2] + R*math.sin(a0 + (a1 - a0)*i/n)) for i in range(n + 1)]
    for p_, q in zip(pts, pts[1:]):
        rod(p_, q, r_, m, parent, n=12); ball(r_, m, q, parent)

def town_behind(X, ground="cfc4b0"):
    slab(70, 60, mat(ground, 0.9), X, 14)
    for s, w, rf in ((-1, "e9c2a0", "6f4337"), (0, "b9c8cf", "4d5560"), (1, "e8d6b3", "8a4b36")): house(X + s*4.3, 10 + abs(s), w, rf)
    for s in (-1, 1): voxel_tree(X + s*2.3, 8.5)

GOLD = lambda: mat("ffbe1a", 0.22, 0.85)

# ---------------------------------------------------------------- clock on its tower
def clock(X=2000.0):
    town_behind(X)
    zc, ink = 6.6, mat("16171c", 0.4)
    box((2.2, 1.4, 8.0), pattern("b4503a", "brick"), (X, 0.95, 4.0), bevel=0.03)
    for z in (5.15, 8.1): box((2.55, 1.7, 0.24), stone_of("efe6d2"), (X, 0.95, z), bevel=0.04)
    rod((X, 0.95, 8.2), (X, 0.95, 9.6), 1.7, roof_of("2f5f8a"), r2=0.05, n=4)
    rod((X, 0.25, zc), (X, 0.05, zc), 1.12, mat("fff6dc", 0.55))
    hoop((X, 0.03, zc), 1.17, 0.13, GOLD())
    for k in range(60):
        a, big = TAU*k/60, k % 5 == 0
        r0, r1 = (0.78 if big else 0.93), 1.01
        rod((X + r0*math.sin(a), 0.02, zc + r0*math.cos(a)), (X + r1*math.sin(a), 0.02, zc + r1*math.cos(a)), 0.033 if big else 0.012, ink, n=8)
    hands = []
    for length, wide, y, m in ((0.55, 0.15, -0.04, ink), (0.88, 0.09, -0.1, mat("d3142d", 0.35))):
        g = empty((X, y, zc)); box((wide, 0.04, length + 0.15), m, (0, 0, length/2 - 0.075), g, 0.015, taper=(0.3, 1)); hands.append(g)
    ball(0.1, GOLD(), (X, -0.12, zc))
    TICKS.append(lambda t, g=hands[0]: setattr(g, "rotation_euler", (0, math.radians(-58) + 0.06*math.sin(TAU*t), 0)))
    TICKS.append(lambda t, g=hands[1]: setattr(g, "rotation_euler", (0, math.radians(60) + TAU*t, 0)))
    TICKS[-2](0); TICKS[-1](0)
SHOTS["clock_closed"] = (clock, [], view(2000.0, 6.5, 8.6, 55, dx=1.1, dz=-1.6), "day")

# ---------------------------------------------------------------- bell in an arch
def bell(X=2100.0):
    town_behind(X, "6cae45")
    stone, dark = stone_of("d9cdb0"), mat("5b3420", 0.6)
    for s in (-1, 1):
        for k in range(9): box((0.44, 0.6, 0.34), stone, (X + s*1.22, 0, 0.18 + k*0.355), bevel=0.05)
    for k in range(11):
        a = math.pi*(k + 0.5)/11
        box((0.36, 0.6, 0.46), stone, (X + 1.22*math.cos(a), 0, 3.17 + 1.22*math.sin(a)), bevel=0.05, rot=(0, 90 - math.degrees(a), 0))
    box((3.3, 0.9, 0.3), stone, (X, 0, 0.9), bevel=0.05)
    rod((X - 1.15, 0, 3.55), (X + 1.15, 0, 3.55), 0.12, dark)
    swing = empty((X, 0, 3.55))
    box((0.55, 0.34, 0.28), dark, (0, 0, -0.04), swing, 0.05)
    lathe([(0.02, -0.14), (0.25, -0.18), (0.39, -0.3), (0.45, -0.55), (0.49, -0.95), (0.6, -1.25), (0.77, -1.45), (0.8, -1.52),
           (0.72, -1.53), (0.55, -1.3), (0.43, -0.9), (0.38, -0.45), (0.02, -0.3)], GOLD(), (0, 0, 0), swing)
    for z, r_ in ((-1.34, 0.685), (-0.6, 0.46)): lathe([(r_ - 0.02, z - 0.04), (r_ + 0.035, z), (r_ - 0.02, z + 0.04)], mat("c8860f", 0.3, 0.8), (0, 0, 0), swing)
    clap = empty((0, 0, -0.5), 0, swing)
    rod((0, 0, 0), (0, 0, -1.15), 0.05, mat("33363b", 0.4, 0.8), clap); ball(0.17, mat("33363b", 0.35, 0.8), (0, 0, -1.22), clap)
    def ring(t, s=swing, c=clap):
        s.rotation_euler.y = math.radians(17)*math.sin(TAU*t + 0.7); c.rotation_euler.y = math.radians(13)*math.sin(TAU*t - 0.6)
    TICKS.append(ring); ring(0)
SHOTS["bell_closed"] = (bell, [], view(2100.0, 2.8, 7.4, 52, dx=0.7, dz=-1.1), "day")

# ---------------------------------------------------------------- chalkboard
def chalkboard(X=2200.0):
    room(X, 0.0, "f2cf7c", "b98a5a", w=7.0, d=1.6, h=5.0)
    wood = wood_of("9a5a2c")
    box((2.45, 0.1, 1.75), mat("1f7a4d", 0.85), (X, 0.66, 2.3), bevel=0)
    for z in (1.37, 3.23): box((2.7, 0.2, 0.17), wood, (X, 0.6, z), bevel=0.04)
    for s in (-1, 1): box((0.17, 0.2, 2.0), wood, (X + s*1.29, 0.6, 2.3), bevel=0.04)
    box((2.6, 0.34, 0.09), wood, (X, 0.42, 1.26), bevel=0.025)
    for x, c in ((-0.95, "ffffff"), (-0.65, "ffd23c"), (-0.4, "ff7ab0")): rod((X + x, 0.34, 1.355), (X + x + 0.22, 0.3, 1.355), 0.045, mat(c, 0.9, emit=0.2))
    box((0.46, 0.2, 0.09), mat("d3453d", 0.7), (X + 0.75, 0.34, 1.35), bevel=0.03); box((0.46, 0.2, 0.11), mat("33363b", 0.95), (X + 0.75, 0.34, 1.45), bevel=0.035)
    for x, z in ((-0.95, 2.95), (-0.75, 2.95), (0.85, 1.65), (1.0, 1.65)): box((0.12, 0.02, 0.025), mat("cfe8d8", 0.9, emit=0.4), (X + x, 0.6, z), bevel=0, rot=(0, 30, 0))
    for k, c in enumerate(("d3453d", "3f7fd9", "47a55b")): box((0.62, 0.45, 0.14), mat(c, 0.6), (X - 0.75 + k*0.03, 0.0, 0.62 + k*0.145), bevel=0.025)
    desk(X - 0.75, 0.0, 1.0); desk(X + 0.85, -0.1, 1.0); ball(0.17, mat("e8202c", 0.3), (X + 0.85, -0.1, 0.83))
    rod((X + 0.85, -0.1, 0.97), (X + 0.9, -0.1, 1.09), 0.018, mat("5b3420", 0.8)); box((0.16, 0.07, 0.02), mat("47a55b", 0.6), (X + 0.97, -0.1, 1.05), bevel=0.01, rot=(0, -20, 0))
    hoop((X, 0.66, 3.85), 0.34, 0.05, mat("2b2d33", 0.4)); rod((X, 0.72, 3.85), (X, 0.68, 3.85), 0.33, mat("fffaf0", 0.6))
    for dx, dz in ((0, 0.24), (0.15, 0)): rod((X, 0.65, 3.85), (X + dx, 0.65, 3.85 + dz), 0.022, mat("16171c", 0.4))
    lamp((X - 1.6, -2.5, 3.6), 80)
SHOTS["chalkboard_closed"] = (chalkboard, [(2.15, (2200.0, 0.6, 2.32), None)], view(2200.0, 2.35, 6.6, 55, dx=0.45, dz=0.1), "indoor")

# ---------------------------------------------------------------- the red button
def redbutton(X=2300.0):
    slab(20, 20, mat("20222b", 0.8), X, 0)
    box((8, 0.2, 8), mat("1b2140", 0.9), (X, 2.6, 3.0), bevel=0)
    for k in range(-5, 6): box((0.05, 0.06, 8), mat("39447a", 0.6), (X + k*0.7, 2.47, 3.0), bevel=0)
    steel = mat("9aa3b2", 0.32, 0.85)
    box((3.6, 2.2, 0.2), steel, (X, 0, 0.9), bevel=0.06); box((3.3, 2.0, 0.85), mat("596072", 0.4, 0.7), (X, 0.1, 0.4), bevel=0.04)
    lathe([(1.1, 1.0), (1.08, 1.18), (0.98, 1.22), (0.02, 1.22)], mat("ffc91f", 0.4), (X, 0, 0))
    for k in range(14):
        a = TAU*k/14; box((0.17, 0.11, 0.17), mat("16171c", 0.5), (X + 1.09*math.cos(a), 1.09*math.sin(a), 1.09), bevel=0.01, rot=(0, 0, math.degrees(a) + 90))
    lathe([(0.93, 1.2), (0.93, 1.3), (0.83, 1.32)], mat("ff5a2a", 0.3, emit=5), (X, 0, 0))
    cap = lathe([(0.8, 1.22), (0.8, 1.52), (0.72, 1.66), (0.55, 1.75), (0.3, 1.8), (0.01, 1.82)], mat("e8101c", 0.18, emit=0.25), (X, 0, 0))
    hand = empty((X, -0.02, 0)); skin, sleeve = mat("f2c14e", 0.65), cloth("2f4a8a")
    box((0.22, 0.24, 0.62), skin, (0, -0.05, 0.31), hand, 0.09)
    box((0.66, 0.42, 0.52), skin, (0.14, 0.03, 0.78), hand, 0.11)
    for k in range(3): box((0.17, 0.24, 0.26), skin, (0.04 + k*0.17, -0.16, 0.56), hand, 0.07)
    box((0.2, 0.26, 0.44), skin, (-0.27, -0.08, 0.68), hand, 0.08, rot=(0, -28, 0))
    box((0.74, 0.5, 0.16), mat("f4f1ea", 0.6), (0.14, 0.03, 1.1), hand, 0.04); box((0.7, 0.46, 1.6), sleeve, (0.14, 0.03, 1.95), hand, 0.08)
    hand.rotation_euler.y = math.radians(10)
    def press(t, h=hand, c=cap):
        down = (0.5 - 0.5*math.cos(TAU*t))**2
        h.location.z = 2.35 - 0.6*down; c.location.z = -0.07*max(0.0, down - 0.85)/0.15
    TICKS.append(press); press(0)
    lamp((X - 1.8, -1.8, 3.4), 150, (1, 0.92, 0.85)); lamp((X + 1.9, 0.8, 2.6), 120, (0.35, 0.55, 1)); lamp((X, -0.9, 1.7), 14, (1, 0.25, 0.15), 0.2)
SHOTS["redbutton_closed"] = (redbutton, [], view(2300.0, 2.15, 6.6, 55, dx=0.6, dz=1.5), "night")

# ---------------------------------------------------------------- the mayor's hat on its cushion
def mayorhat(X=2400.0):
    slab(20, 20, mat("2a2230", 0.8), X, 0)
    for k in range(-14, 15): rod((X + k*0.34, 2.4 + 0.12*(k % 2), 0), (X + k*0.34, 2.4 + 0.12*(k % 2), 7), 0.22, cloth("3a1c70"))
    box((1.5, 1.1, 0.9), stone_of("efe6d2"), (X, 0, 0.45), bevel=0.05); box((1.8, 1.35, 0.14), GOLD(), (X, 0, 0.97), bevel=0.04)
    box((1.9, 1.45, 0.42), cloth("c80f3c"), (X, 0, 1.24), bevel=0.2)
    for s in (-1, 1):
        ball(0.11, GOLD(), (X + s*0.93, -0.7, 1.24)); rod((X + s*0.93, -0.7, 1.2), (X + s*0.95, -0.72, 0.85), 0.04, GOLD(), r2=0.1)
    beak = mat("ff9d1c", 0.5, emit=0.25)
    for s in (-1, 1):
        rod((X + s*0.22, -0.66, 1.82), (X + s*0.22, -0.74, 1.47), 0.05, beak)
        for a in (-0.13, 0.0, 0.13): rod((X + s*0.22, -0.74, 1.475), (X + s*0.22 + a, -0.96, 1.455), 0.045, beak)
    hat = empty((X, 0, 1.6))
    tophat(hat, -0.91*U*2.8, 2.8)
    for o in hat.children: o.modifiers["b"].width = 0.1          # softer than a character's hat, so it catches the light
    def wobble(t, h=hat):
        h.rotation_euler = (0, math.radians(7)*math.sin(TAU*3*t) - 0.05, 0.55); h.location.z = 1.8 + 0.09*abs(math.sin(math.pi*4*t))
    TICKS.append(wobble); wobble(0)
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = 900; l.color = (1, 0.9, 0.7); l.spot_size = math.radians(40); l.spot_blend = 0.35
    link(bpy.data.objects.new("spot", l)).location = (X, -1.2, 6.0)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.radians(12.5), 0, 0)
    lamp((X - 2.0, -2.2, 2.4), 70, (0.7, 0.75, 1)); lamp((X + 1.3, 0.7, 3.0), 130, (1, 0.5, 0.8)); lamp((X, 1.7, 2.5), 160, (1, 0.62, 0.85), 0.6); lamp((X - 1.2, -1.7, 3.2), 120, (1, 0.95, 0.85), 0.25)
SHOTS["mayorhat_closed"] = (mayorhat, [], view(2400.0, 2.0, 6.6, 58, dx=0.55, dz=0.85), "night")

# ---------------------------------------------------------------- wanted poster
LETTERS = {"W": ("10001", "10001", "10101", "11011", "10001"), "A": ("010", "101", "111", "101", "101"), "N": ("110", "101", "101", "101", "101"),
           "T": ("111", "010", "010", "010", "010"), "E": ("111", "100", "110", "100", "111"), "D": ("110", "101", "101", "101", "110")}

def wantedposter(X=2500.0):
    town_behind(X)
    wood, ink, grey = wood_of("7a4a2a"), mat("2a1c12", 0.8), mat("7f8da3", 0.8)
    box((0.42, 0.3, 4.6), wood, (X, 0.3, 2.3), bevel=0.05)
    paper = mat("f7e3b0", 0.9)
    mesh([(-0.95, 0, -1.3), (0.95, 0, -1.3), (0.95, 0, 0.85), (0.5, 0, 1.3), (-0.95, 0, 1.3)], [(0, 1, 2, 3, 4)], paper, loc=(X, 0.1, 2.45), smooth=False)
    for i, ch in enumerate("WANTED"):
        for row, bits in enumerate(LETTERS[ch]):
            for col, bit in enumerate(bits):
                if bit == "1": box((0.064, 0.02, 0.076), ink, (X - 0.83 + i*0.25 + col*0.062 + (0.124 if i else 0), 0.08, 3.58 - row*0.074), bevel=0)
    def disc(x, z, rx, rz, m, y=0.08):
        ball(1.0, m, (X + x, y, z), None, (rx, 0.012, rz), 3)
    disc(0.05, 2.55, 0.46, 0.33, grey); disc(-0.28, 2.93, 0.23, 0.23, mat("63728a", 0.8), 0.06); disc(0.18, 2.55, 0.29, 0.17, mat("46546b", 0.8), 0.06)
    disc(-0.33, 2.98, 0.075, 0.085, mat("ffffff", 0.5), 0.035); disc(-0.345, 2.975, 0.038, 0.045, ink, 0.015)
    box((0.2, 0.02, 0.1), mat("f0902a", 0.6), (X - 0.56, 0.07, 2.9), bevel=0, taper=(0.3, 1), rot=(0, -90, 0))
    box((0.3, 0.02, 0.05), ink, (X - 0.32, 0.015, 3.12), bevel=0, rot=(0, 20, 0))
    for a, b, c in ((0.42, 0.72, 0.1), (0.42, 0.72, -0.05)): rod((X + a, 0.08, 2.55 + c*0.3), (X + b, 0.08, 2.55 + c), 0.05, grey)
    for x in (-0.05, 0.18): rod((X + x, 0.07, 2.25), (X + x, 0.07, 2.1), 0.022, mat("f0902a", 0.6))
    for x, z in ((-0.85, 3.66), (-0.85, 1.25), (0.85, 1.25)): ball(0.06, mat("44484f", 0.3, 0.9), (X + x, 0.06, z))
    flap = empty((X + 0.725, 0.095, 3.525))
    mesh([(0.225, 0, -0.225), (0.225, 0, 0.225), (-0.225, 0, 0.225)], [(0, 1, 2)], mat("fff1cc", 0.9), flap, smooth=False)
    flap.rotation_mode = "AXIS_ANGLE"
    def flutter(t, g=flap): g.rotation_axis_angle = (0.55 + 0.4*math.sin(TAU*3*t), -0.707, 0, 0.707)
    TICKS.append(flutter); flutter(0)
SHOTS["wantedposter_closed"] = (wantedposter, [(1.6, (2500.0, 0.09, 1.62), None)], view(2500.0, 2.5, 6.2, 55, dx=-0.6, dz=-0.25), "day")

# ---------------------------------------------------------------- front door at night
def door(X=2600.0):
    slab(20, 20, mat("6d7278", 0.85), X, 0)
    box((8, 0.3, 7), pattern("8f3f34", "brick"), (X, 0.5, 3.5), bevel=0)
    trim = mat("f4efe2", 0.6); paint = mat("1f7f8a", 0.4)
    for s in (-1, 1): box((0.2, 0.2, 2.95), trim, (X + s*0.9, 0.28, 1.47), bevel=0.03)
    box((2.1, 0.24, 0.22), trim, (X, 0.28, 3.02), bevel=0.04)
    box((1.6, 0.14, 2.82), paint, (X, 0.28, 1.53), bevel=0.02)
    for z, h in ((2.2, 0.95), (0.8, 0.85)):
        for s in (-1, 1): box((0.55, 0.08, h), mat("2a9ca8", 0.4), (X + s*0.35, 0.21, z), bevel=0.035)
    box((1.6, 0.16, 0.07), mat("ffd56a", 0.5, emit=7), (X, 0.27, 0.085), bevel=0); lamp((X, -0.02, 0.1), 22, (1, 0.72, 0.3), 0.08)
    for s in (-0.5, 0.0, 0.5): lamp((X + s, 0.06, 0.07), 6, (1, 0.7, 0.25), 0.05)
    box((0.2, 0.04, 0.42), GOLD(), (X + 0.55, 0.19, 1.45), bevel=0.03)
    knob = empty((X + 0.55, 0.06, 1.53))
    rod((0, 0.13, 0), (0, 0, 0), 0.06, GOLD(), knob); ball(0.15, GOLD(), (0, -0.03, 0), knob, (1, 0.7, 1), 3)
    box((0.09, 0.03, 0.24), mat("9a6a10", 0.3, 0.8), (0, -0.14, 0), knob, 0.015)
    TICKS.append(lambda t, k=knob: setattr(k, "rotation_euler", (0, math.radians(100)*(0.5 - 0.5*math.cos(TAU*2*t)), 0)))
    box((1.7, 0.72, 0.07), mat("c98a3c", 0.95), (X, -0.28, 0.04), bevel=0.02); box((1.42, 0.5, 0.02), mat("8a3424", 0.95), (X, -0.28, 0.078), bevel=0)
    box((1.26, 0.36, 0.02), mat("d9a352", 0.95), (X, -0.28, 0.088), bevel=0)
    for x in (-0.3, 0.0, 0.3): box((0.14, 0.14, 0.02), mat("8a3424", 0.95), (X + x, -0.28, 0.1), bevel=0, rot=(0, 0, 45))
    for s in (-1, 1):
        box((0.26, 0.2, 0.42), mat("ffd56a", 0.4, emit=2.5), (X + s*1.22, 0.2, 2.35), bevel=0.04); box((0.36, 0.28, 0.08), mat("16171c", 0.4), (X + s*1.22, 0.2, 2.6), bevel=0.02)
        lamp((X + s*1.22, -0.15, 2.35), 28)
    lamp((X - 1.2, -2.8, 3.2), 90, (0.6, 0.7, 1), 0.8)
SHOTS["door_closed"] = (door, [], view(2600.0, 1.55, 7.2, 56, dz=1.1), "night")

# ---------------------------------------------------------------- the counter board
def counter(X=2700.0):
    town_behind(X)
    red, dark = mat("d3202c", 0.35), mat("2b2d33", 0.4, 0.7)
    for s in (-1, 1):
        box((0.26, 0.26, 2.6), dark, (X + s*0.85, 0.15, 1.3), bevel=0.04); box((0.55, 0.55, 0.25), stone_of("d9cdb0"), (X + s*0.85, 0.15, 0.12), bevel=0.05)
    box((2.5, 0.3, 1.75), red, (X, 0.15, 3.2), bevel=0.1)
    box((2.1, 0.08, 1.3), mat("fff0c8", 0.6), (X, -0.02, 3.2), bevel=0.04)
    for z in (2.27, 4.13): box((2.7, 0.42, 0.16), GOLD(), (X, 0.15, z), bevel=0.05)
    gears = []
    for x, r_ in ((-0.55, 0.3), (0.0, 0.22), (0.45, 0.28)):
        g = empty((X + x, 0.1, 4.21 + r_*0.8)); gears.append(g)
        rod((0, 0.08, 0), (0, -0.08, 0), r_, GOLD(), g); rod((0, -0.08, 0), (0, -0.11, 0), r_*0.35, dark, g)
        for k in range(8):
            a = TAU*k/8; box((0.09, 0.14, 0.12), GOLD(), (r_*math.sin(a), 0, r_*math.cos(a)), g, 0.015, rot=(0, math.degrees(a), 0))
    for i, g in enumerate(gears):
        TICKS.append(lambda t, g=g, s=(-1)**i: setattr(g, "rotation_euler", (0, s*TAU*t/4, 0)))     # 8 teeth: a quarter turn repeats
    spots = [(-1.14 + 0.38*k, z) for z in (2.445, 3.955) for k in range(7)] + [(s*1.15, 2.82 + 0.38*k) for s in (-1, 1) for k in range(3)]
    for i, (x, z) in enumerate(spots):
        ball(0.075, mat("7a4a10", 0.4), (X + x, -0.02, z))
        lit = ball(0.098, mat(("fff27a", "5ce8ff")[i % 2], 0.4, emit=2.2), (X + x, -0.06, z))
        TICKS.append(lambda t, o=lit, k=i % 2: setattr(o, "scale", (1, 1, 1) if math.sin(TAU*3*t + k*math.pi + 0.5) > 0 else (0.35,)*3))
    for f in TICKS: f(0)
SHOTS["counter_closed"] = (counter, [(1.9, (2700.0, -0.05, 3.2), 0.01)], view(2700.0, 3.3, 7.7, 54, dx=0.8, dz=-0.8), "day")
