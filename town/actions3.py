"""Pictures the stories kept asking for: Granny running, Granny carrying the narrator, Granny nodding off, Chad asleep, the cable, the soup.

Loaded by render_shots.py after actions2.py, whose helpers it uses. Same rules: every motion loops, and start(go) sets the first frame.
"""
def zeds(at, size=0.2, n=3, colour="ffffff", glow=1.6):
    """Little Zs that float up from somebody asleep. Returns the function that moves them."""
    white, out = mat(colour, 0.5, emit=glow), []
    for k in range(n):
        g = empty(at)
        for z in (-0.5, 0.5): box((1.0, 0.24, 0.24), white, (0, 0, z), g, bevel=0.03)
        box((1.28, 0.24, 0.24), white, (0, 0, 0), g, bevel=0.03, rot=(0, -42, 0)); out.append((g, k/n))
    def go(t):
        for g, late in out:
            p = (t + late) % 1; grow = size*min(1, 5*p, 5*(1 - p))*(0.6 + 0.6*p)
            g.location = Vector(at) + Vector((0.28*p + 0.05*wave(2*p), 0, 0.62*p)); g.scale = (max(grow, 1e-4),)*3; g.rotation_euler.y = math.radians(12*wave(p))
    return go

def sleepy_granny(loc, rz=0, **k): return r6(loc, rz, "d67bb0", "6b5a86", "e4e4ea", mood="sleep", **k)

# ---------------------------------------------------------------- Granny runs
def grannyrun():
    main_street(walkers=False); granny((MAIN - 0.12, -2.0, 0), 34, arms=(4, 4), mouth="open")
    jogger((MAIN + 1.35, 2.6, 0), -14, arms=(10, 10), legs=(62, -12), swing=(-60, 62)); pigeon((MAIN + 1.33, 2.56, 1.68))
    puffs = dust([((MAIN - 0.57, -1.35, 0.1), 0.13), ((MAIN - 0.87, -1.05, 0.16), 0.17), ((MAIN - 0.32, -0.95, 0.12), 0.11)])
    def go(t): runner(RIGS[0], t, lean=18, reach=80); puffs(t)
    start(go)
action("grannyrun", grannyrun, (0,), ((MAIN + 0.1, -8.7, 1.2), (MAIN, -2.0, 0.95), 50), width=0.76)

# ---------------------------------------------------------------- Granny carries the narrator
def grannycarry():
    main_street(walkers=False); g = granny((MAIN - 0.1, -1.9, 0), 0, arms=(6, 6), swing=(72, 72), legs=(4, -4), splay=9, mouth="closed")
    me = hero((-0.66, -0.42, 0.42), 0, arms=(0, 0), swing=(8, 8), legs=(20, 38), **NARR); me.parent = g; me.rotation_euler.y = math.radians(78); me.scale = (0.88,)*3
    RIGS[1]["head"].rotation_euler.y = math.radians(-52)
    def go(t):
        s = wave(t, 2)
        move(RIGS[0], body=(-6, 5*s, 0), bob=0.02*bounce(t, 4), head=(4, -3*s, 8*s), left=(3*s, 0), right=(-3*s, 0), legs=(16*wave(t, 4), -16*wave(t, 4)))
        move(RIGS[1], head=(0, 6*wave(t, 2, 0.2), 0), left=(8*wave(t, 4), 0), legs=(10*wave(t, 4, 0.25), -10*wave(t, 4, 0.25)))
    start(go)
action("grannycarry", grannycarry, (0, 1), ((MAIN, -7.9, 1.6), (MAIN - 0.06, -2.0, 0.93), 54), width=0.66)

# ---------------------------------------------------------------- Granny nods off on her feet
def grannynod():
    main_street(walkers=False); sleepy_granny((MAIN - 0.05, -2.0, 0), 8, arms=(6, 6), swing=(0, 62), mouth="closed")
    z = zeds((MAIN + 0.3, -2.3, 1.62), 0.17, colour="2f6fe0", glow=0.3)
    def go(t):
        s = 0.5 + 0.5*wave(t); move(RIGS[0], body=(5*s, 2*wave(t), 0), bob=0.01*s, head=(16 + 8*s, 7*wave(t), 0), left=(6*s, 0), right=(-10*s, 0)); z(t)
    start(go)
action("grannynod", grannynod, (0,), ((MAIN + 0.2, -6.2, 1.6), (MAIN + 0.02, -2.0, 1.3), 48), width=0.8)

# ---------------------------------------------------------------- Chad asleep in the car
def chadsleep():
    back_seat(); sleep = snooze(*asleep(chad, CAR - 0.05, 16, mouth="closed")); z = zeds((CAR + 0.45, -0.35, 1.45), 0.16)
    def go(t): sleep(t); z(t)
    start(go)
action("chadsleep", chadsleep, (0,), ((CAR + 0.25, -4.5, 1.75), (CAR, 0.2, 1.22), 46), "night", 0.9)

# ---------------------------------------------------------------- the cable under the door
def cableshot():
    X = 2600.0; door(X)
    path = [Vector(p) for p in ((X - 1.35, -4.6, 0.07), (X - 1.0, -3.7, 0.07), (X - 0.2, -3.0, 0.07), (X + 0.55, -2.35, 0.07), (X + 0.5, -1.6, 0.07), (X + 0.05, -1.0, 0.07), (X - 0.05, -0.4, 0.1), (X - 0.05, 0.3, 0.1))]
    def along(p):
        p = p*(len(path) - 1); k = min(int(p), len(path) - 2); f = p - k
        a, b, c, d = path[max(k - 1, 0)], path[k], path[k + 1], path[min(k + 2, len(path) - 1)]
        return 0.5*((2*b) + (c - a)*f + (2*a - 5*b + 4*c - d)*f*f + (3*b - a - 3*c + d)*f*f*f)
    pts = [along(k/90) for k in range(91)]
    for a, b in zip(pts, pts[1:]): rod(a, b + (b - a)*0.25, 0.06, mat("d3142d", 0.4), n=16)
    lumps = [(ball(0.105, mat("fff06a", 0.4, emit=5), pts[0], None, sub=2), k/5) for k in range(5)]
    def go(t):
        for o, late in lumps: o.location = along((t + late) % 1)
    start(go)
action("cable", cableshot, (), ((2599.0, -6.4, 2.5), (2600.05, -1.5, 0.75), 42), "night")
ACTION_SIGNS.pop("cable")          # nobody in it, so no signs to follow

# ---------------------------------------------------------------- Granny's soup
def soup():
    main_street(walkers=False); facing(granny, MAIN - 0.72, -1.7, 66, (72, 72), (-8, -8), mouth="closed")
    facing(hero, MAIN + 0.62, -1.6, -58, (52, 52), (2, 2), mood="happy", mouth="open")
    g = empty((MAIN - 0.06, -1.95, 1.02)); food = mat("e8682c", 0.7)
    rod((0, 0, 0), (0, 0, 0.2), 0.16, mat("3f7fd9", 0.3), g, r2=0.29); rod((0, 0, 0.17), (0, 0, 0.19), 0.25, food, g)
    for dx, dy in ((0.08, -0.06), (-0.1, 0.03), (0.02, 0.1)): ball(0.05, mat("f2b63c", 0.6), (dx, dy, 0.2), g, sub=2)
    steam = [(ball(0.06, mat("ffffff", 0.9, emit=0.5), (0, 0, 0.3), g, sub=2), dx, k/4) for k, dx in enumerate((-0.09, 0.08, 0.0, -0.03))]
    x = g.location.x
    def go(t):
        s = 0.5 + 0.5*wave(t); g.location.x = x + 0.07*s
        for o, dx, late in steam:
            p = (t + late) % 1; o.location = (dx + 0.04*wave(2*p), 0, 0.26 + 0.42*p); o.scale = (max(0.02, min(1, 5*p, 3*(1 - p))),)*3
        move(RIGS[0], body=(5*s, 0, 0), head=(3*s, 0, 4*wave(t)), left=(3*s, 0), right=(3*s, 0)); move(RIGS[1], head=(7*s, 0, 6*wave(t)), left=(9*s, 0), right=(9*s, 0))
    start(go)
action("soup", soup, (0, 1), ((MAIN, -6.9, 1.75), (MAIN - 0.05, -1.6, 1.36), 47), "day", 0.72)
