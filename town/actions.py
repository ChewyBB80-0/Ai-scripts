"""People doing things: hugging, sleeping, shivering, knocking, giving. Loaded by render_shots.py last.

A shot builds its people, then adds one function of t (0 to 1, two seconds) to TICKS that poses them with move(). It must end
where it began. ACTION_SIGNS says whose head each sign floats over, in the order the people were made.
"""
ACTION_SIGNS = {}
wave = lambda t, turns=1, late=0.0: math.sin(TAU*(turns*t - late))
bounce = lambda t, turns=1, late=0.0: abs(math.sin(math.pi*(turns*t - late)))

def action(name, build, who, cam, mood="day", width=0.95):
    """Register a shot. who = the people with signs."""
    SHOTS[f"{name}_closed"] = (build, [(width, (cam[1][0], cam[1][1], 2.6), None) for _ in who], cam, mood); ACTION_SIGNS[name] = tuple(who)

def blanket(loc, size=(1.5, 1.3, 0.16), rot=(0, 0, 0), parent=None, across=1):
    """The blanket: red with cream stripes, the same one in every shot, so people recognise it. across = the axis the stripes run along."""
    g = empty(loc, 0, parent); g.rotation_euler = [math.radians(a) for a in rot]
    box(size, cloth("c23b3b"), (0, 0, 0), g, bevel=0.07)
    for k in (-0.3, 0.0, 0.3):
        band, at = [q + 0.014 for q in size], [0, 0, 0]; band[across] = size[across]*0.11; at[across] = k*size[across]
        box(band, cloth("f4e6c8"), at, g, bevel=0.03)
    return g

def folded(loc, parent=None):
    g = empty(loc, 0, parent)
    for k in range(3): box((0.5, 0.36, 0.09), cloth("c23b3b" if k != 1 else "f4e6c8"), (0, 0, k*0.085), g, bevel=0.035)
    return g

def facing(rig_maker, x, y, rz, reach=(0, 0), out=(0, 0), **k):
    """Somebody with both arms held forwards. reach = degrees forward for each arm."""
    return rig_maker((x, y, 0), rz, arms=out, swing=reach, **k)

# ---------------------------------------------------------------- hugs
def hug():
    main_street(); facing(hero, MAIN - 0.25, -1.62, 72, (82, 82), (-6, -6), mood="happy", mouth="closed"); facing(chad, MAIN + 0.26, -1.47, -76, (6, 6), (10, 10))
    def go(t):
        s = 0.5 + 0.5*wave(t); move(RIGS[0], body=(0, 2.2*wave(t), 0), bob=0.012*s, head=(4 + 3*s, 0, 4*wave(t)), left=(5*s, -5*s), right=(5*s, -5*s))
        move(RIGS[1], body=(0, 2.2*wave(t), 0), head=(-4*s, 0, 7*wave(t, 2)), left=(3*wave(t, 2), 3), right=(3*wave(t, 2, .3), 3))
    TICKS.append(go)
action("hug", hug, (0, 1), ((MAIN + 0.1, -6.0, 1.7), (MAIN, -1.5, 1.45), 50), width=0.72)

def hugall():
    main_street(walkers=False); facing(hero, MAIN - 0.62, -1.8, 74, (82, 82), (-6, -6), mood="happy", mouth="closed"); facing(granny, MAIN - 0.04, -1.65, -76, (80, 80), (-4, -4))
    for k in range(7): townie((MAIN + 0.62 + 0.34*k*(0.5 if k > 3 else 1), -0.7 + 0.95*k, 0), -40, 320 + k, arms=(12, 12))
    def go(t):
        s = 0.5 + 0.5*wave(t)
        for k in (0, 1): move(RIGS[k], body=(0, 3*wave(t), 0), bob=0.02*s, head=(5*s, 0, 4*wave(t)), left=(4*s, -4*s), right=(4*s, -4*s))
        for k, r_ in enumerate(RIGS[2:]): move(r_, bob=0.05*bounce(t, 2, k*.23), head=(0, 6*wave(t, 1, k*.2), 10*wave(t, 1, k*.3)), left=(10*wave(t, 2, k*.2), 0), right=(-10*wave(t, 2, k*.2), 0))
    TICKS.append(go)
action("hugall", hugall, (0,), ((MAIN + 0.1, -6.6, 2.1), (MAIN + 0.02, 0.0, 1.4), 43), width=0.9)

def grouphug():
    main_street(walkers=False); hero((MAIN, -1.7, 0), 0, arms=(26, 26), mood="happy", mouth="closed")
    ring = [(-0.95, -1.35, 58), (0.95, -1.35, -58), (-0.62, -0.75, 24), (0.62, -0.75, -24), (0.0, -0.45, 0), (-1.55, -0.6, 48), (1.55, -0.6, -48), (-1.0, 0.1, 18), (1.0, 0.1, -18), (0.0, 0.6, 0)]
    for k, (dx, dy, rz) in enumerate(ring): facing(granny if k == 0 else (lambda loc, a, n=k, **q: townie(loc, a, 340 + n, **q)), MAIN + dx, dy, rz, (74, 74), (4, 4))
    def go(t):
        s = 0.5 + 0.5*wave(t); move(RIGS[0], bob=0.02*s, head=(6*s, 7*wave(t), 0), left=(0, 4*s), right=(0, 4*s))
        for k, r_ in enumerate(RIGS[1:]): move(r_, body=(4*s, 2*wave(t, 1, k*.1), 0), bob=0.03*bounce(t, 2, k*.17), left=(5*s, -4*s), right=(5*s, -4*s))
    TICKS.append(go)
action("grouphug", grouphug, (0,), ((MAIN, -6.6, 2.7), (MAIN, -0.8, 1.35), 47), width=0.95)

# ---------------------------------------------------------------- sleeping in the car
CAR = 3000.0
def back_seat(X=CAR):
    """Inside the rusty car: the back bench, a window with the night behind it."""
    slab(12, 12, mat("56575c", 0.9), X, 4, -0.6)
    seat, trim = cloth("7a4b2e"), mat("9aa0a8", 0.5)
    box((3.5, 1.0, 0.5), seat, (X, 0.2, 0.35), bevel=0.12); box((3.5, 0.34, 1.05), seat, (X, 0.75, 1.0), bevel=0.12)
    for k in range(-3, 4): box((0.03, 0.02, 0.9), cloth("5c3720"), (X + k*0.46, 0.57, 1.0), bevel=0)
    box((3.9, 0.14, 0.5), noisy("8d99a6", "a4552b", 3.2, 0.8, 0.5, 0.62), (X, 1.0, 1.45), bevel=0.05); box((3.9, 1.6, 0.14), cloth("6b6257"), (X, 0.3, 2.62), bevel=0.05)
    for s in (-1, 1): box((0.2, 1.7, 2.9), noisy("8d99a6", "a4552b", 3.2, 0.8, 0.5, 0.62), (X + s*1.95, 0.3, 1.2), bevel=0.05); box((0.14, 0.1, 1.0), trim, (X + s*1.72, 0.98, 2.1), bevel=0.02)
    for k in range(5): small_house(X - 9 + k*4.4, 12, 410 + k)
    rod((X + 1.05, 14, 3.55), (X + 1.05, 13.9, 3.55), 0.5, mat("fdf6d0", 0.5, emit=3))
    lamp((X - 0.7, -2.3, 2.2), 190, (0.8, 0.87, 1), 0.8); lamp((X + 1.2, -1.0, 2.3), 70, (1, 0.8, 0.58), 0.35)

def cape(rig, height=2.15, top=3.98):
    """The blanket worn round somebody's shoulders, moving with them."""
    return blanket((0, -0.02, (top - height/2)*U), (3.5*U, 1.62*U, height*U), parent=rig["root"], across=2)

def asleep(who, x, tilt=20, **k):
    """Slumped on the back seat, facing the camera, the blanket pulled up to the chin."""
    who((x, 0.02, 0.6 - 1.75*U), 0, arms=(4, 4), swing=(20, 20), legs=(84, 84), splay=4, **k); rig = RIGS[-1]
    rig["head"].rotation_euler = (math.radians(7), math.radians(tilt), 0); cape(rig, 2.0, 3.9)
    lap = blanket((x, -0.36, 0.73), (3.5*U, 0.86, 0.2), (3, 0, 0)); blanket((x, -0.77, 0.42), (3.5*U, 0.2, 0.8), across=2); return rig, lap

def snooze(rig, lap):
    z = lap.location.z
    def go(t):
        s = 0.5 + 0.5*wave(t); move(rig, bob=0.022*s, head=(3*s, 3*wave(t), 0)); lap.location.z = z + 0.012*s
    return go

def carsleep():
    back_seat(); TICKS.append(snooze(*asleep(hero, CAR, mood="sleep", mouth="closed")))
action("carsleep", carsleep, (0,), ((CAR + 0.25, -4.5, 1.75), (CAR, 0.2, 1.22), 46), "night", 0.95)

def tuckin():
    back_seat(); sleep = snooze(*asleep(chad, CAR - 0.42, 16)); hero((CAR + 0.72, -0.62, 0.02), 128, arms=(6, 6), swing=(62, 74), mood="happy", mouth="closed")
    def go(t):
        sleep(t); s = 0.5 + 0.5*wave(t); move(RIGS[1], body=(6*s, 0, 0), head=(7*s, 0, 7*wave(t)), left=(8*s, 0), right=(8*s, 0))
    TICKS.append(go)
action("tuckin", tuckin, (0, 1), ((CAR - 0.1, -4.9, 1.95), (CAR + 0.08, 0.1, 1.2), 44), "night", 0.72)

# ---------------------------------------------------------------- cold, locked out, giving
def shiver(who, **k):
    def build():
        main_street(walkers=False); facing(who, MAIN, -2.0, 4, (46, 46), (-20, -20), **k)
        def go(t): move(RIGS[0], bob=0.004*wave(t, 20), body=(0, 1.3*wave(t, 16), 1.2*wave(t, 14)), head=(2*wave(t, 18), 2.5*wave(t, 16), 3*wave(t, 1)), left=(4*wave(t, 18), 0), right=(-4*wave(t, 18), 0))
        TICKS.append(go)
    return build
for name, who, k in (("chadshiver", chad, {}), ("heroshiver", hero, {"mood": "shock", "mouth": "closed"})):
    action(name, shiver(who, **k), (0,), ((MAIN + 0.25, -5.5, 1.6), (MAIN, -2.0, 1.5), 48), "blackout", 0.8)

def lockedout():
    door(); hero((2600.35, -0.95, 0), 196, arms=(6, 6), swing=(0, 82), mood="sad", mouth="closed")
    def go(t):
        k = bounce(t, 6) if t < 0.5 else 0.0; move(RIGS[0], body=(3*k, 0, 0), head=(0, 0, 10*wave(t)), right=(16*k, 0), left=(5*wave(t), 0))
    TICKS.append(go)
action("lockedout", lockedout, (0,), ((2598.7, -5.6, 1.9), (2600.12, 0.0, 1.55), 45), "night", 0.95)

def grannyblanket():
    main_street(walkers=False); granny((MAIN + 0.4, -1.7, 0), -16, arms=(2, 2)); cape(RIGS[0])
    facing(hero, MAIN - 0.62, -1.75, 52, (58, 70), (0, 0), mood="happy", mouth="closed")
    def go(t):
        s = 0.5 + 0.5*wave(t); move(RIGS[0], bob=0.01*s, head=(4*s, 5*wave(t), 6*wave(t))); move(RIGS[1], body=(3*s, 0, 0), head=(5*s, 0, 5*wave(t)), left=(7*s, 0), right=(7*s, 0))
    TICKS.append(go)
action("grannyblanket", grannyblanket, (0, 1), ((MAIN + 0.05, -6.0, 1.75), (MAIN - 0.06, -1.6, 1.4), 48), "blackout", 0.72)

def giveblanket():
    main_street(walkers=False); facing(hero, MAIN - 0.72, -1.7, 66, (72, 72), (-8, -8), mood="happy", mouth="closed"); chad((MAIN + 0.62, -1.6, 0), -58, arms=(6, 6), swing=(34, 34))
    gift = folded((MAIN - 0.1, -1.93, 1.0)); x = gift.location.x
    def go(t):
        s = 0.5 + 0.5*wave(t); gift.location.x = x + 0.09*s; gift.location.z = 1.0 + 0.02*s; move(RIGS[0], body=(5*s, 0, 0), head=(3*s, 0, 4*wave(t)), left=(3*s, 0), right=(3*s, 0)); move(RIGS[1], head=(6*s, 0, 6*wave(t)), left=(12*s, 0), right=(12*s, 0))
    TICKS.append(go)
action("giveblanket", giveblanket, (0, 1), ((MAIN, -6.0, 1.7), (MAIN - 0.05, -1.6, 1.42), 49), "day", 0.72)
