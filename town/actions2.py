"""Bigger actions: running, falling, pushing, carrying, dancing, crying, arguing, whispering, eating.

Loaded by render_shots.py after actions.py, whose helpers it uses. Every motion is a whole number of turns, so it loops.
Each build ends with start(go): the still picture is then the first frame of the motion.
"""
NARR = {"mood": "shock", "mouth": "open"}

def start(go):
    TICKS.append(go); go(0.0)

def beat(t, turns=1, late=0.0): return math.cos(TAU*(turns*t - late))

def dust(spots, turns=4):
    """Little puffs kicked up behind feet. Returns the function that moves them."""
    puffs = [(ball(r, mat("e6dccb", 1.0), at, None, (1, 1, 0.8), 2), Vector(at), k) for k, (at, r) in enumerate(spots)]
    def go(t):
        for o, at, k in puffs:
            p = (turns*t + k*0.31) % 1; o.location = at + Vector((0, 0.1*p, 0.16*p)); o.scale = [s*(0.6 + 0.8*p) for s in (1, 1, 0.8)]
    return go

def runner(rig, t, late=0.0, lean=20, reach=75, turns=4, turn=0):
    s = beat(t, turns, late)
    move(rig, body=(lean, 0, 0), bob=0.09*(1 - abs(s)) + 0.05, head=(-lean*0.7, 0, turn), left=(-reach*s, 8), right=(reach*s, 8), legs=(48*s, -48*s))

# ---------------------------------------------------------------- running
def run():
    main_street(walkers=False); hero((MAIN, -2.0, 0), 34, arms=(4, 4), **NARR)
    puffs = dust([((MAIN - 0.45, -1.35, 0.1), 0.13), ((MAIN - 0.75, -1.05, 0.16), 0.17), ((MAIN - 0.2, -0.95, 0.12), 0.11)])
    def go(t): runner(RIGS[0], t, lean=22, reach=85); puffs(t)
    start(go)
action("run", run, (0,), ((MAIN + 0.1, -8.7, 1.1), (MAIN, -2.0, 0.92), 50), width=0.72)

def chase():
    main_street(walkers=False); hero((MAIN + 0.62, -2.7, 0), 72, arms=(4, 4), **NARR)
    pack = [(-0.65, -0.7), (-1.5, -0.45), (0.1, 0.55), (-0.75, 0.8), (-1.75, 1.0), (0.0, 2.3), (-1.2, 2.5)]
    for k, (dx, dy) in enumerate(pack):
        who = granny if k == 2 else (lambda loc, rz, n=k, **q: townie(loc, rz, 361 + n, **q))
        who((MAIN + dx, dy, 0), 72, arms=(4, 4), mouth="open")
    puffs = dust([((MAIN + 0.05, -2.6, 0.1), 0.11), ((MAIN - 1.15, -0.9, 0.12), 0.13), ((MAIN - 1.9, -0.55, 0.1), 0.12)])
    def go(t):
        runner(RIGS[0], t, lean=22, reach=80, turn=-34)
        for k, r_ in enumerate(RIGS[1:]): runner(r_, t, 0.19*(k + 1), lean=15, reach=65)
        puffs(t)
    start(go)
action("chase", chase, (0,), ((MAIN, -11.4, 3.3), (MAIN - 0.12, -1.2, 0.85), 52), width=0.72)

# ---------------------------------------------------------------- falling over
def fall():
    main_street(walkers=False); hero((MAIN + 0.5, -1.25, 0.19), -40, arms=(44, 44), swing=(156, 156), **NARR); rig = RIGS[0]
    rig["root"].rotation_euler.x = math.radians(90); rig["head"].rotation_euler.x = math.radians(-94); rig["head"].location.y += 0.17
    bpy.context.view_layer.update(); at = rig["head"].matrix_world.translation.copy()
    halo = empty((at.x, at.y, at.z + 0.13))
    for k in range(5):
        a = TAU*k/5; ball(0.055, mat("ffe23c", 0.4, emit=2.0), (0.4*math.cos(a), 0.4*math.sin(a), 0.04*math.sin(2*a)), halo, sub=1)
    puffs = dust([((MAIN + 1.15, -0.9, 0.1), 0.14), ((MAIN - 0.3, -0.75, 0.08), 0.1)], 1)
    def go(t):
        s = beat(t, 3)
        move(rig, head=(4*beat(t, 2), 9*wave(t), 12*wave(t)), left=(5*wave(t), 0), right=(-5*wave(t), 0), legs=(-20 - 18*s, -20 + 18*s))
        halo.rotation_euler.z = TAU*t; puffs(t)
    start(go)
action("fall", fall, (0,), ((MAIN + 0.1, -7.4, 2.3), (MAIN - 0.02, -1.75, 0.46), 60), width=0.72)

# ---------------------------------------------------------------- pushing the car
def push():
    main_street(walkers=False); a = math.radians(16); ahead = Vector((math.cos(a), math.sin(a), 0))
    at = Vector((MAIN - 1.05, -2.0, 0)); hero(at, 106, arms=(-4, -4), **NARR); car = at + ahead*2.68
    g = beater(car, 16); home = g.location.copy()
    puffs = dust([(tuple(at - ahead*0.5 + Vector((0, -0.15, 0.08))), 0.11), (tuple(at - ahead*0.75 + Vector((0, 0.05, 0.12))), 0.15)])
    def go(t):
        s = beat(t, 4); heave = 0.5 + 0.5*beat(t, 1)
        g.location = home + ahead*0.07*heave
        move(RIGS[0], body=(31 + 4*heave, 0, 0), bob=0.012*wave(t, 12), head=(-24, 3*wave(t, 8), -68), left=(116, -6), right=(116, -6), legs=(16 + 30*s, 16 - 30*s))
        puffs(t)
    start(go)
action("push", push, (0,), ((MAIN - 0.35, -8.9, 2.1), (MAIN - 0.18, -1.7, 0.86), 58), width=0.72)

# ---------------------------------------------------------------- carrying Granny
def carry():
    main_street(walkers=False); me = hero((MAIN - 0.1, -1.9, 0), 0, arms=(6, 6), swing=(72, 72), legs=(4, -4), splay=9, **NARR)
    g = granny((-0.66, -0.42, 0.42), 0, arms=(0, 0), swing=(8, 8), legs=(20, 38), mouth="open"); g.parent = me; g.rotation_euler.y = math.radians(78); g.scale = (0.88,)*3
    RIGS[1]["head"].rotation_euler.y = math.radians(-52)
    def go(t):
        s = wave(t, 2)
        move(RIGS[0], body=(-6, 9*s, 0), bob=0.02*bounce(t, 4), head=(4, -5*s, 8*s), left=(3*s, 0), right=(-3*s, 0), legs=(12*wave(t, 4), -12*wave(t, 4)))
        move(RIGS[1], head=(0, 8*wave(t, 2, 0.2), 0), left=(8*wave(t, 4), 0), legs=(12*wave(t, 4, 0.25), -12*wave(t, 4, 0.25)))
    start(go)
action("carry", carry, (0, 1), ((MAIN, -7.9, 1.6), (MAIN - 0.06, -2.0, 0.93), 54), width=0.66)

# ---------------------------------------------------------------- dancing
def dance():
    main_street(walkers=False); hero((MAIN, -1.9, 0), 0, mood="happy", mouth="open")
    chad((MAIN - 1.08, -1.75, 0), 8, mouth="open"); granny((MAIN + 1.08, -1.75, 0), -8, mouth="open")
    def go(t):
        s = beat(t, 2); hop = bounce(t, 4, 0.5)
        for k in range(3):
            move(RIGS[k], body=(0, 11*s, 14*s), bob=0.11*hop, head=(0, 8*s, -12*s), left=(10, 74 + 70*s), right=(10, 74 - 70*s),
                 legs=(26*max(0.0, s), 26*max(0.0, -s)))
    start(go)
action("dance", dance, (0, 1, 2), ((MAIN, -11.5, 2.3), (MAIN, -1.8, 0.98), 58), width=0.6)

# ---------------------------------------------------------------- crying on the kerb
def cry():
    main_street(walkers=False)
    box((5.2, 0.55, 0.32), mat("d9d3c7", 0.9), (MAIN, -1.55, 0.16), bevel=0.05); box((5.2, 1.3, 0.3), mat("b9b2a6", 0.9), (MAIN, -0.65, 0.15), bevel=0.02)
    hero((MAIN - 0.46, -1.75, -0.24), 28, arms=(-6, -6), swing=(48, 48), legs=(70, 70), splay=7, mood="sad", mouth="open")
    chad((MAIN + 0.36, -0.85, 0.3), 0, arms=(2, 8), swing=(80, 8), mouth="closed")
    drops = []
    for k in range(4):
        side = -1 if k % 2 else 1
        o = ball(0.026, mat("58b8ff", 0.1, emit=0.9), (0, 0, 0), RIGS[0]["head"], (1, 1, 1.7), 2); drops.append((o, side, k/4))
    def go(t):
        sob = bounce(t, 6)
        move(RIGS[0], body=(9 + 4*sob, 0, 0), bob=0.035*sob, head=(9 + 6*sob, 0, 3*wave(t)), left=(9*sob, -4*sob), right=(9*sob, -4*sob))
        move(RIGS[1], body=(30, 0, 0), head=(-6, -8, -22 + 4*wave(t)), left=(10*bounce(t, 4) - 4, 0))
        for o, side, late in drops:
            p = (3*t + late) % 1; o.location = (side*(0.1 + 0.07*p), -0.21 - 0.03*p, 0.0 - 0.3*p*p)
    start(go)
action("cry", cry, (0, 1), ((MAIN + 0.1, -8.2, 1.9), (MAIN + 0.09, -1.75, 0.6), 58), width=0.66)

# ---------------------------------------------------------------- arguing
def argue():
    main_street(walkers=False); hero((MAIN - 0.58, -1.9, 0), 76, arms=(8, 8), **NARR); chad((MAIN + 0.6, -1.9, 0), -76, arms=(8, 8), mouth="open")
    def go(t):
        mine = min(1.0, max(0.0, 0.5 + 1.4*beat(t, 2))); his = 1.0 - mine
        move(RIGS[0], body=(13*mine - 3*his, 0, 0), bob=0.025*mine*bounce(t, 8), head=(9*mine*wave(t, 6), 0, -34), left=(102*mine, -4*mine), right=(-20*mine, 14))
        move(RIGS[1], body=(13*his - 3*mine, 0, 0), bob=0.025*his*bounce(t, 8), head=(9*his*wave(t, 6), 0, 34), right=(102*his, -4*his), left=(-20*his, 14))
    start(go)
action("argue", argue, (0, 1), ((MAIN, -7.7, 1.8), (MAIN, -1.9, 1.0), 54), width=0.66)

# ---------------------------------------------------------------- the pigeon's secret
def whisper():
    main_street(walkers=False); x, y = MAIN - 0.38, -2.0
    box((1.15, 0.44, 0.9), pattern("c65b43", "brick"), (x + 1.24, y, 0.45), bevel=0.02); box((1.27, 0.54, 0.1), mat("e8e2d4", 0.8), (x + 1.24, y, 0.95), bevel=0.02)
    hero((x, y, 0), 12, arms=(8, 8), mood="shock", mouth="open"); pal((x + 0.88, y - 0.03, 0.99), -80, 1.7)
    def go(t):
        s = 0.5 + 0.5*beat(t, 2)
        move(RIGS[0], body=(0, 13 + 4*s, 0), head=(0, 5*s, -20 + 3*wave(t, 4)), left=(12, 0 + 4*s), right=(-8, 4))
    start(go)
action("whisper", whisper, (0, "bird"), ((MAIN - 0.03, -7.8, 1.85), (MAIN - 0.01, -2.0, 0.93), 58), width=0.6)

# ---------------------------------------------------------------- eating
KITCHEN = 4100.0
def eat():
    X = KITCHEN; room(X, 0, "f0c96e", "a9713f"); window(X - 1.15, 2.22, 1.75); window(X + 1.15, 2.22, 1.75)
    lamp((X - 1.2, -2.4, 2.5), 90, (1, 0.93, 0.82), 0.8); lamp((X + 1.3, -1.2, 2.2), 40, (1, 0.85, 0.65))
    wood = wood_of("a5642f")
    box((1.7, 0.75, 0.08), wood, (X, -0.5, 0.64), bevel=0.02)
    for sx in (-1, 1): box((0.1, 0.5, 0.6), wood, (X + sx*0.73, -0.5, 0.3), bevel=0.01)
    hero((X, 0.1, -0.14), 0, arms=(0, 0), legs=(84, 84), mood="happy", mouth="open")
    rod((X, -0.56, 0.68), (X, -0.56, 0.9), 0.2, mat("3f7fd9", 0.3), r2=0.34); food = mat("e8682c", 0.7)
    for k, (dx, dy, r_) in enumerate(((0, 0, 0.17), (-0.15, 0.02, 0.11), (0.15, -0.02, 0.12), (0.02, -0.14, 0.09), (-0.05, 0.13, 0.1))):
        ball(r_, food, (X + dx, -0.56 + dy, 0.9), None, (1, 1, 0.75), 2)
    for arm in RIGS[0]["arms"]:
        rod((0, -0.02, -0.52), (0, -0.2, -0.66), 0.022, mat("d9dde3", 0.2, 0.9), arm); ball(0.07, food, (0, -0.21, -0.67), arm, sub=2)
    bits = [(ball(0.035, food, (X, -0.4, 0.95), None, sub=1), -1 if k % 2 else 1, k/8) for k in range(8)]
    def go(t):
        s = beat(t, 6); a, b = 0.5 + 0.5*s, 0.5 - 0.5*s
        move(RIGS[0], body=(9, 0, 0), bob=0.012*bounce(t, 12), head=(8 + 7*beat(t, 12), 0, 5*s),
             left=(48 + 80*a, -20 + 48*a), right=(48 + 80*b, -20 + 48*b))
        for o, side, late in bits:
            p = (4*t + late) % 1; o.location = (X + side*(0.22 + 0.5*p), -0.55 - 0.1*late, 1.0 + 0.55*p - 0.75*p*p)
    start(go)
action("eat", eat, (0,), ((KITCHEN + 0.15, -5.4, 1.85), (KITCHEN, -0.3, 0.93), 58), "indoor", 0.66)
