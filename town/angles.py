"""More cameras: from behind, from above, from the side, faces, feet. Loaded by render_shots.py after places.py.

Most of these reuse a place that already exists and only turn people round or move the camera. The one new set is the
main street, with houses on both sides and the town hall at the end, because the story keeps coming back to it.
"""
MAIN = 1500.0

def turned(rig, by=180, x=0.0, y=0.0, lift=0.0):
    """Turn a finished person round, and shift them."""
    g = rig["root"]; g.rotation_euler.z += math.radians(by); g.location += Vector((x, y, lift))

def main_street(X=MAIN, walkers=True):
    slab(70, 150, mat("6cae45", 0.95), X, 45, -0.03); slab(5.2, 150, mat("56575c", 0.9), X, 45, 0.0)
    for y in range(-24, 60, 3): box((0.16, 1.5, 0.012), mat("ffc91f", 0.7), (X, y, 0.008), bevel=0)
    walls = ("e8d6b3", "b9c8cf", "e9c2a0", "c9d3b4", "d7b0a8", "e6cf9e"); roofs = ("8a4b36", "4d5560", "6f4337", "3f5f7a", "7d4a3a")
    for s in (-1, 1):
        box((1.8, 150, 0.18), photo("concrete", 2.4, "e6e0d6"), (X + s*3.5, 45, 0.09), bevel=0.02); box((0.16, 150, 0.2), photo("concrete", 1.2, "f4efe6"), (X + s*2.62, 45, 0.1), bevel=0.02)
        for k in range(9):
            y = -7 + k*5.2
            g = house(X + s*6.1, y, walls[(k*2 + (s > 0)) % 6], roofs[(k + (s > 0)*2) % 5]); g.rotation_euler.z = math.radians(90 if s > 0 else -90)*-1
            if k % 4 == 1: voxel_tree(X + s*4.6, y + 2.6)
            if k % 2 == 0:
                rod((X + s*2.95, y + 2.6, 0), (X + s*2.95, y + 2.6, 3.1), 0.06, mat("2b2d33", 0.5)); block((0.34, 0.34, 0.42), mat("fff2c0", 0.4, emit=1.6), (X + s*2.95, y + 2.6, 3.25), None)
                box((0.05, 0.66, 1.15), mat(("d3142d", "2f6fd6", "f0a72c")[(k//2 + (s > 0)) % 3], 0.7), (X + s*2.95, y + 2.98, 2.35), bevel=0.01)
    hall(X, 44, 1.7)
    if walkers:
        p = random.Random(21)
        for k in range(9):
            s = p.choice((-1, 1)); townie((X + s*p.uniform(3.1, 3.9), 3.5 + k*2.9, 0.18), p.choice((0, 180)), 140 + k, arms=(8, 8), **stride(k*0.13, 1, 26))

def looking(people, turn=(), shift=0.0):
    """The same place with some of its people turned round. turn: which ones, in the order they were made."""
    def build():
        people()
        for k in turn: turned(RIGS[k], y=shift)
    return build

for m in MOUTHS:
    # the street
    SHOTS[f"longstreet_{m}"] = ((lambda m=m: (hero((MAIN - 0.15, -1.6, 0), 5, arms=(16, 16), mouth=m), main_street())), [(1.0, (MAIN - 0.15, -1.2, 2.5), 0.2)],
                                ((MAIN + 0.75, -5.6, 0.75), (MAIN + 0.05, 4.0, 2.05), 34), "day")
    SHOTS[f"heroface_{m}"] = ((lambda m=m: (hero((MAIN, -2.0, 0), 7, arms=(12, 12), mouth=m), main_street(walkers=False))), [], ((MAIN + 0.3, -4.1, 1.62), (MAIN + 0.02, -2.0, 1.57), 52), "day")
    SHOTS[f"chadface_{m}"] = ((lambda m=m: (chad((MAIN, -2.0, 0), -9, arms=(12, 12), mouth=m), main_street(walkers=False))), [], ((MAIN - 0.34, -4.1, 1.5), (MAIN, -2.0, 1.57), 52), "day")
    # places seen another way
    def mayorlow(m=m): SHOTS[f"cityhall_{m}"][0]()
    SHOTS[f"mayorlow_{m}"] = (mayorlow, [], ((801.75, -0.9, 1.5), (799.95, 2.6, 2.35), 40), "day")
SHOTS["behind_closed"] = ((lambda: (hero((MAIN - 0.35, -2.2, 0), 176, arms=(14, 14), mouth="closed"), main_street())), [], ((MAIN + 0.5, -5.3, 2.35), (MAIN - 0.05, 6.0, 1.9), 34), "day")
SHOTS["duo_closed"] = ((lambda: (hero((MAIN - 0.62, -2.0, 0), 184, arms=(10, 10), mouth="closed"), chad((MAIN + 0.68, -1.9, 0), 176, arms=(10, 10)), main_street())), [],
                       ((MAIN + 0.05, -6.0, 1.5), (MAIN, 6.0, 2.2), 36), "day")
SHOTS["topdown_closed"] = ((lambda: (hero((MAIN + 0.05, 0.4, 0), 172, arms=(26, 26), mouth="closed"), main_street())), [], ((MAIN + 0.1, -0.9, 7.6), (MAIN, 0.55, 0), 38), "day")
SHOTS["feet_closed"] = ((lambda: (hero((MAIN, -2.0, 0), 14, arms=(10, 10), mouth="closed"), main_street())), [], ((MAIN + 1.25, -4.5, 0.13), (MAIN - 0.02, -1.6, 0.44), 62), "day")
SHOTS["schoolback_closed"] = (looking(SHOTS["school_closed"][0], (1, 2, 3, 4), -0.95), [(2.7, (600.0 - 0.7, 2.7, 2.5), 0.01)], ((600.9, -6.6, 2.5), (599.75, 1.6, 1.75), 38), "indoor")
SHOTS["roofback_closed"] = (looking(SHOTS["roof_closed"][0], (0,)), [], ((1101.0, -5.6, 3.0), (1099.9, 6.0, 1.1), 34), "sunset")
SHOTS["forestback_closed"] = (looking(SHOTS["forest_closed"][0], (0,)), [], ((1000.55, -4.6, 2.05), (999.95, 2.0, 1.6), 38), "night")
SHOTS["crowdtop_closed"] = (party, [], ((1300.0, -5.0, 11.5), (1300.0, 1.6, 0.6), 40), "day")

def jailback():
    REACH[0] = 0.02; SHOTS["jail_closed"][0](); REACH[0] = 3.6; turned(RIGS[0], 172); slab(40, 30, mat("cfc4b0", 0.9), 1200.0, -17.7, -0.01); hero((1200.62, -2.7, 0), 184, arms=(12, 120), mouth="closed")
    for s in (-1, 0, 1): small_house(1200.0 + s*5.2, -15.0, 31 + s)
SHOTS["jailback_closed"] = (jailback, [], ((1200.75, 2.35, 2.15), (1199.85, -3.0, 1.45), 30), "day")

def awake():
    X = 500.0; ROOF[0] = False; SHOTS["bedroom_closed"][0](); ROOF[0] = True; g = RIGS[0]["root"]; g.location = Vector((X - 1.5, -0.28, 0.86)); g.rotation_euler = (math.radians(-90), 0, 0)
    bird = list(PIGEONS)[-1]; bird.location = Vector((X - 1.42, -0.12, 1.1)); bird.rotation_euler.z = math.radians(172)       # on the blanket, staring
    PIGEONS[bird] = (bird.location.copy(), bird.rotation_euler.copy(), PIGEONS[bird][2])
    box((1.5, 1.35, 0.2), cloth("3f7fd9"), (X - 1.5, 0.3, 1.0), bevel=0.07); lamp((X - 1.2, 0.8, 3.0), 45, (0.75, 0.82, 1), 0.6)
SHOTS["awake_closed"] = (awake, [], ((498.72, 0.35, 4.9), (498.55, 0.95, 0.8), 42), "night")
