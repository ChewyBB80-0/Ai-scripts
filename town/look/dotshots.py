"""Pictures for the first Dot story: "In this town, Dot has my worst secret in a jar"."""
def jar(loc, size=1.0, parent=None, lid=True, n=9, seed=4):
    """A jar of secrets. Returns (jar, lights, their resting places)."""
    g = empty(loc, 0, parent, size); glass = mat("cfeef8", 0.04, name="jarglass"); b = glass.node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value = 0.2; glass.surface_render_method = "BLENDED"
    rod((0, 0, -0.2), (0, 0, 0.2), 0.19, glass, g, n=40)
    if lid: rod((0, 0, 0.19), (0, 0, 0.215), 0.165, mat("e9f6fa", 0.1), g, n=40)
    else:
        for q in range(28): a, b_ = TAU*q/28, TAU*(q + 1)/28; rod((0.17*math.cos(a), 0.17*math.sin(a), 0.2), (0.17*math.cos(b_), 0.17*math.sin(b_), 0.2), 0.016, mat("e9f6fa", 0.1), g, n=10)
    if lid: rod((0, 0, 0.215), (0, 0, 0.28), 0.18, glossy("d9483b", 0.3), g, n=40)
    p = random.Random(seed); lights = []
    for k in range(n):
        a, r_ = k*2.4, 0.03 + 0.09*p.random(); o = ball(p.uniform(0.018, 0.036), mat(("ffc21a", "ff4fa8", "35c4ff")[k % 3], 0.3, emit=1.9), (r_*math.cos(a), r_*math.sin(a), -0.15 + 0.3*k/n), g, sub=3); lights.append(o)
    return g, lights, [o.location.copy() for o in lights]
def drift(lights, rest, t, big=0.022):
    for k, (o, at) in enumerate(zip(lights, rest)): o.location = at + Vector((big*wave(t, 1, k*.13), big*wave(t, 1, k*.21 + .25), big*wave(t, 1 + k % 2, k*.17)))
def scene_of(name, build, cam, mood="day"): action(name, build, (), cam, mood); OVER[name] = ()
def no_jar(g):                                       # dot() brings a simple jar: take it away, the good one goes in its place
    for o in list(g.children):
        if o.type == "MESH" and o.data.materials and (o.data.materials[0].name.startswith("jar") or o.location.y < -1.5*U): bpy.data.objects.remove(o)
def dot_with_jar(loc, rz, **k):
    g = dot(loc, rz, **k); no_jar(g); return g, *jar((0, -1.68*U, 2.72*U), 1.25, g)[1:]

for m in MOUTHS:
    def dotsays(m=m):
        main_street(walkers=False); g, L_, at = dot_with_jar((MAIN, -2.0, 0), 2, mouth=m)
        TICKS.append(lambda t: (move(RIGS[0], bob=0.006*wave(t), head=(3*wave(t), 7*wave(t, 1, .2), 8*wave(t, 1, .1))), drift(L_, at, t)))
    SHOTS[f"dotsays_{m}"] = (dotsays, [], ((MAIN + 0.28, -5.0, 1.0), (MAIN, -2.0, 0.72), 58), "day"); OVER["dotsays"] = ()

def dotjar():
    main_street(walkers=False); g, L_, at = dot_with_jar((MAIN, -2.0, 0), 2, mouth="closed")
    def go(t): move(RIGS[0], head=(2*wave(t), 0, 4*wave(t))); drift(L_, at, t, 0.035); cam.dof.focus_distance = (L_[4].matrix_world.translation - c.matrix_world.translation).length
    TICKS.append(go)
scene_of("dotjar", dotjar, ((MAIN + 0.25, -3.75, 0.78), (MAIN + 0.06, -2.3, 0.62), 62))

def dotdeal():
    main_street(walkers=False); facing(hero, MAIN - 0.62, -1.7, 62, (34, 52), (4, 4), mood="shock", mouth="open"); g, L_, at = dot_with_jar((MAIN + 0.5, -1.75, 0), -50, mouth="closed")
    def go(t):
        s = 0.5 + 0.5*wave(t); move(RIGS[0], body=(13 + 3*s, 0, 0), head=(9 + 4*s, 0, 4*wave(t)), left=(10*s, 0), right=(14*s, 0)); move(RIGS[1], head=(-7, 6*wave(t), 9*wave(t, 1, .2))); drift(L_, at, t)
    TICKS.append(go)
scene_of("dotdeal", dotdeal, ((MAIN + 0.05, -5.9, 1.3), (MAIN - 0.02, -1.7, 0.86), 54))

def cookie(loc, r_, parent=None, rx=90):
    g = empty(loc, 0, parent); g.rotation_euler.x = math.radians(rx); rod((0, 0, 0), (0, 0, r_*0.34), r_, mat("c98a46", 0.8), g, n=28); p = random.Random(8)
    for k in range(8): a, q = k*2.4, r_*(0.2 + 0.6*p.random()); ball(r_*0.13, mat("3b2114", 0.5), (q*math.cos(a), q*math.sin(a), r_*0.34), g, sub=2)
    return g
def crumbs_on(h):
    p = random.Random(5)
    for k in range(11): ball(p.uniform(0.006, 0.013), mat("b87a3a", 0.9), (p.uniform(-0.3, 0.3)*U, -0.615*U, p.uniform(-0.56, -0.2)*U), h, sub=1)
def crumbs():
    main_street(walkers=False); facing(hero, MAIN, -2.0, 3, (60, 60), (-12, -12), mood="shock", mouth="closed"); rig = RIGS[0]; g = rig["root"]; crumbs_on(rig["head"]); pink, lid = mat("f29bb0", 0.6), mat("fbf3ea", 0.7)
    t_ = empty((0, -1.75*U, 2.75*U), 0, g); t_.rotation_euler.x = math.radians(24); box((2.1*U, 1.3*U, 0.06*U), pink, (0, 0, 0), t_, 0.004)
    for s in (-1, 1): box((0.06*U, 1.3*U, 0.5*U), pink, (s*1.05*U, 0, 0.25*U), t_, 0.004); box((2.1*U, 0.06*U, 0.5*U), pink, (0, s*0.65*U, 0.25*U), t_, 0.004)
    for k, (x, y) in enumerate(((-0.5, 0.1), (0.3, -0.2), (0.6, 0.3), (-0.1, 0.35))): ball(0.05*U, mat("b87a3a", 0.9), (x*U, y*U, 0.07*U), t_, sub=1)
    TICKS.append(lambda t: move(rig, bob=0.004*wave(t, 2), head=(5 + 5*wave(t), 3*wave(t), 7*wave(t, 1, .2)), left=(4*wave(t), 0), right=(4*wave(t), 0)))
scene_of("crumbs", crumbs, ((MAIN + 0.3, -5.0, 1.72), (MAIN, -2.0, 1.16), 52))

def jarrun():
    run(); rig = RIGS[0]; g, L_, at = jar((0, -1.15*U, 3.05*U), 1.35, rig["root"])
    def go(t):
        drift(L_, at, t, 0.03)
        for s, a in zip((-1, 1), rig["arms"]): a.rotation_euler = (math.radians(-66), math.radians(s*14), math.radians(s*-10))
    TICKS.append(go)
scene_of("jarrun", jarrun, ((MAIN + 0.1, -8.7, 1.1), (MAIN, -2.0, 0.92), 50))

def jaropen():
    main_street(walkers=False); g, L_, at = jar((MAIN - 0.18, -2.2, 0.24), 1.25, None, lid=False, n=4); g.rotation_euler = (math.radians(8), math.radians(82), math.radians(-28)); rod((MAIN + 0.5, -2.75, 0.0), (MAIN + 0.5, -2.75, 0.07), 0.22, glossy("d9483b", 0.3), n=40)
    p = random.Random(2); fly = [(ball(p.uniform(0.035, 0.06), mat(("ffc21a", "ff4fa8", "35c4ff")[k % 3], 0.3, emit=1.9), (0, 0, 0), sub=3), p.uniform(-0.5, 0.75), p.uniform(-0.3, 0.3), p.uniform(1.0, 1.9)) for k in range(13)]
    def go(t):
        drift(L_, at, t)
        for k, (o, dx, dy, up_) in enumerate(fly):
            q = (t + k/13) % 1; o.location = (MAIN + 0.02 + dx*q + 0.06*math.sin(9*q + k), -2.3 + dy*q, 0.25 + up_*q); o.scale = (max(0.01, math.sin(math.pi*q)**0.6),)*3
    TICKS.append(go)
scene_of("jaropen", jaropen, ((MAIN + 0.35, -6.2, 1.15), (MAIN + 0.1, -2.2, 0.72), 50))

def herolight():
    main_street(walkers=False); hero((MAIN, -2.0, 0), 7, arms=(12, 12), mouth="closed"); o = ball(0.05, mat("ffc21a", 0.3, emit=2.2), (0, 0, 0), sub=3)
    def go(t): o.location = (MAIN + 0.36 + 0.03*wave(t), -2.42, 1.52 + 0.05*wave(t, 1, .25)); move(RIGS[0], head=(2*wave(t, 2), 0, 10 + 5*wave(t)))
    TICKS.append(go)
scene_of("herolight", herolight, ((MAIN + 0.3, -4.1, 1.62), (MAIN + 0.02, -2.0, 1.57), 52))

def stare():
    main_street(walkers=False); rows = [(-0.56, -1.3, 0), (0.6, -1.2, 1), (0.02, 0.2, 2), (-1.05, 0.3, 3), (1.1, 0.3, 4), (-0.5, 1.7, 5), (0.55, 1.7, 6), (-1.5, 1.8, 7), (1.5, 1.8, 8), (0.02, 3.3, 9), (-1.0, 3.4, 10), (1.05, 3.4, 11)]
    for x, y, n in rows:
        k = {"arms": (8, 8), "mood": "shock", "mouth": "closed"}; (granny if n == 0 else chad if n == 1 else (lambda loc, a, n=n, **q: townie(loc, a, 420 + n, **q)))((MAIN + x, y, 0), -x*9, **({"arms": (8, 8), "mouth": "closed"} if n < 2 else k))
    TICKS.append(lambda t: [move(r_, head=(6*(0.5 + 0.5*wave(t)), 0, 1.5*wave(t, 1, q*.1))) for q, r_ in enumerate(RIGS)])
scene_of("stare", stare, ((MAIN, -6.6, 3.5), (MAIN, 0.0, 0.98), 48))

def cookiemouth():
    main_street(walkers=False); hero((MAIN, -2.0, 0), 7, arms=(12, 12), mouth="closed"); h = RIGS[0]["head"]; cookie((0, -0.6*U, -0.42*U), 0.3*U, h); crumbs_on(h)
    TICKS.append(lambda t: move(RIGS[0], head=(3*wave(t, 2), 0, 9*wave(t))))
scene_of("cookiemouth", cookiemouth, ((MAIN + 0.3, -4.1, 1.62), (MAIN + 0.02, -2.0, 1.57), 52))
