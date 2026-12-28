"""The detailed look: textures, clothes, drawn faces, hair, clouds. Loaded by render_shots.py after its building
blocks, and replaces r6, house, ground and trees with richer ones that take the same arguments.
Ground textures: ambientCG (CC0). Everything else is generated here.
"""
import bmesh
LOOK = ROOT / "town" / "look"

def nodes_of(m): return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]

def grid_vector(nt, kind):
    """Flat pattern coordinates for a wall (across, up), a roof, or the ground, whichever way the object faces."""
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); com = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    if kind == "wall":
        add = nt.nodes.new("ShaderNodeMath"); nt.links.new(sep.outputs["X"], add.inputs[0]); nt.links.new(sep.outputs["Y"], add.inputs[1])
        nt.links.new(add.outputs[0], com.inputs["X"]); nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    elif kind == "roof":
        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.5; nt.links.new(sep.outputs["Z"], k.inputs[0])
        nt.links.new(sep.outputs["X"], com.inputs["X"]); nt.links.new(k.outputs[0], com.inputs["Y"])
    return com.outputs[0]

def rgb(hexc): return mat(hexc).node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
def shade(hexc, f): return "".join(f"{max(0, min(255, round(int(hexc[i:i+2], 16)*f))):02x}" for i in (0, 2, 4))

def pattern(hexc, kind="brick", rough=0.85):
    """brick, siding (boards) or tiles, in any colour."""
    key = ("pattern", hexc, kind)
    if key in MATS: return MATS[key]
    m = mat(hexc, rough, name=f"{kind}{hexc}").copy(); nt = m.node_tree; N, L, b = nodes_of(m)
    t = N.new("ShaderNodeTexBrick"); L.new(grid_vector(nt, "roof" if kind == "tiles" else "wall"), t.inputs["Vector"])
    w, h, gap = {"brick": (0.34, 0.12, 0.012), "siding": (60, 0.17, 0.012), "tiles": (0.3, 0.24, 0.014)}[kind]
    t.inputs["Scale"].default_value = 1; t.inputs["Brick Width"].default_value = w; t.inputs["Row Height"].default_value = h; t.inputs["Mortar Size"].default_value = gap
    t.inputs["Color1"].default_value = rgb(shade(hexc, 1.1)); t.inputs["Color2"].default_value = rgb(shade(hexc, 0.82))
    t.inputs["Mortar"].default_value = rgb("d9d2c4" if kind == "brick" else shade(hexc, 0.5))
    L.new(t.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.02; bp.invert = True
    L.new(t.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    MATS[key] = m; return m

def photo(name, size, tint="ffffff", rough=0.9):
    """A CC0 photo texture, repeated every `size` metres."""
    key = ("photo", name, size, tint)
    if key in MATS: return MATS[key]
    m = mat("ffffff", rough, name=f"{name}{tint}").copy(); N, L, b = nodes_of(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1/size,)*3; L.new(tc.outputs["Object"], mp.inputs["Vector"])
    def tex(kind, data):
        i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(LOOK / f"{name}_{kind}.jpg"), check_existing=True); i.projection = "BOX"; i.projection_blend = 0.2
        if data: i.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs["Vector"], i.inputs["Vector"]); return i
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1; mix.inputs[7].default_value = rgb(tint)
    L.new(tex("col", False).outputs["Color"], mix.inputs[6]); L.new(mix.outputs[2], b.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.7; L.new(tex("nrm", True).outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    MATS[key] = m; return m

def cloth(hexc, denim=False):
    """Fabric: a fine weave plus soft folds, so big flat blocks read as clothes."""
    key = ("cloth", hexc, denim)
    if key in MATS: return MATS[key]
    m = mat(hexc, 0.92, name=f"cloth{hexc}{denim}").copy(); N, L, b = nodes_of(m)
    tc = N.new("ShaderNodeTexCoord"); fold = N.new("ShaderNodeTexNoise"); fold.inputs["Scale"].default_value = 3.4; fold.inputs["Detail"].default_value = 1.5; fold.inputs["Distortion"].default_value = 0.5
    weave = N.new("ShaderNodeTexNoise"); weave.inputs["Scale"].default_value = 150 if denim else 95; weave.inputs["Detail"].default_value = 2
    ramp = N.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements; e[0].position, e[1].position = 0.32, 0.7
    e[0].color, e[1].color = rgb(shade(hexc, 0.84 if denim else 0.9)), rgb(shade(hexc, 1.16 if denim else 1.05))
    for t in (fold, weave): L.new(tc.outputs["Object"], t.inputs["Vector"])
    add = N.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = 0.35 if denim else 0.2
    L.new(weave.outputs["Fac"], add.inputs[0]); L.new(fold.outputs["Fac"], add.inputs[2]); sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 0.17 if denim else 0.1
    L.new(add.outputs[0], sub.inputs[0]); L.new(sub.outputs[0], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.05; L.new(fold.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    MATS[key] = m; return m

def decal(path):
    key = ("decal", path)
    if key in MATS: return MATS[key]
    m = mat("ffffff", 0.6, name=path).copy(); N, L, b = nodes_of(m)
    i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(LOOK / path), check_existing=True); uv = N.new("ShaderNodeUVMap"); L.new(uv.outputs["UV"], i.inputs["Vector"])
    L.new(i.outputs["Color"], b.inputs["Base Color"]); L.new(i.outputs["Alpha"], b.inputs["Alpha"]); MATS[key] = m; return m

def ball(r_, m, loc, parent=None, squash=(1, 1, 1), sub=2, rough=0.0, seed=0, smooth=True):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r_); p = random.Random(seed)
    for v in bm.verts: v.co = Vector((v.co.x*squash[0], v.co.y*squash[1], v.co.z*squash[2]))*(1 + p.uniform(-rough, rough))
    me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    if smooth:
        for q in me.polygons: q.use_smooth = True
    o = link(bpy.data.objects.new("o", me), parent); o.location = loc; return o

# ---------------------------------------------------------------- people
TONES = {"f2c14e": "e9b48c", "c98b52": "b97c4f", "8a5a35": "7a4d31", "f0c9a0": "f2cba6"}
OUTFIT = {"7d8288": "hoodie", "1b1c22": "jacket", "ece8de": "polo", "2f7de1": "sport", "d67bb0": "cardigan", "15161c": "suit", "5b7f4a": "polo", "f4efe2": "apron", "f08a24": "jumpsuit"}

FACES = {"shock": "worried", "sleep": "sleep", "happy": "happy", "sad": "sad"}

def lock(h, m, x, y, z, w, l, t, rx=0, ry=0, rz=0, tip=0.12):       # one chunk of hair, thick at the root and pointed at the tip
    box((w*U, t*U, l*U), m, (x*U, y*U, z*U), h, 0.022, (rx, ry, rz), taper=(tip, tip*1.6))

def hair_for(h, hexc, style, up):
    m = cloth(hexc); m = m.copy() if False else m; p = random.Random(int(hexc, 16) % 997)
    if style == "none": return
    if style == "curls":
        for k in range(26):
            a = k*2.4; z = 0.52 + 0.55*(k/26); r_ = 0.66*math.sqrt(max(0.05, 1 - ((z - 0.42)/0.75)**2))
            ball(0.24*U, m, (r_*math.cos(a)*U, (r_*math.sin(a)*0.95 + 0.1)*U, z*U), h, sub=2)
        ball(0.42*U, m, (0, 0.25*U, 1.3*U), h); return
    block((1.33*U, 1.16*U, 0.42*U), m, (0, 0.1*U, 0.6*U), h, bevel=0.07); block((1.33*U, 0.34*U, 0.98*U), m, (0, 0.52*U, 0.2*U), h, bevel=0.06)
    for s in (-1, 1): block((0.13*U, 0.6*U, 0.5*U), m, (s*0.63*U, 0.18*U, 0.28*U), h, bevel=0.03)
    if style == "slick":
        for k in range(6): lock(h, m, -0.5 + k*0.2, -0.12, 0.93, 0.27, 1.25, 0.3, rx=-68, rz=(k - 2.5)*3, tip=0.35)
    elif style == "bob":
        for k in range(7): lock(h, m, -0.54 + k*0.18, -0.6, 0.52, 0.24, 0.52, 0.16, rx=182, ry=(k - 3)*4, tip=0.5)
        for s in (-1, 1): block((0.22*U, 0.8*U, 1.15*U), m, (s*0.68*U, 0.16*U, -0.05*U), h, bevel=0.05)
    else:                                                               # messy: spikes on top, a fringe in front
        for k in range(15):
            x, y = -0.5 + 0.25*(k % 5) + p.uniform(-.05, .05), -0.36 + 0.4*(k//5)
            l = p.uniform(0.5, 0.78)*up; lock(h, m, x, y, 0.72 + l*0.42, 0.34, l, 0.34, rx=(k//5 - 1)*-22 + p.uniform(-10, 10), ry=x*46 + p.uniform(-10, 10))
        for k in range(5): lock(h, m, -0.46 + k*0.23, -0.63, 0.5, 0.28, p.uniform(0.34, 0.52), 0.15, rx=180, ry=p.uniform(-16, 16), tip=0.3)

def r6(loc, rz, shirt, pants, hair, mood="shock", arms=(0, 0), look=0, shades=False, mouth=None, fry=False,
       legs=(0, 0), swing=(0, 0), splay=0, hair_up=1.0, wheels=None, puff=1.0, head=1.0, skin=None):
    g = empty(loc, rz); rig = {"root": g, "arms": [], "legs": [], "held": None}; RIGS.append(rig)
    n = random.Random(shirt + pants + hair).random(); kind = OUTFIT.get(shirt) or ("hoodie", "tee", "polo", "sport", "stripe")[int(n*5)]
    skin = mat(TONES.get(skin or "f2c14e", skin or "e9b48c") if OUTFIT.get(shirt) else ("e9b48c", "f2cba6", "b97c4f", "7a4d31", "d79f72")[int(n*50) % 5], 0.65)
    sh, pn, dark, light_ = cloth(shirt), cloth(pants, True), cloth(shade(shirt, 0.62)), cloth("f1ece0"); long_ = kind in ("hoodie", "jacket", "cardigan", "suit", "jumpsuit")
    sole, shoe = mat("f4f1ea", 0.6), cloth({"suit": "111216", "jacket": "e9e6df"}.get(kind, ("d3453d", "2f4a8a", "2b2d33", "e9e6df")[int(n*400) % 4]))
    for s, a, sw, lg in zip((-1, 1), arms, swing, legs):
        hip = empty((s*U/2, 0, 2*U), 0, g); hip.rotation_euler = (math.radians(-lg), math.radians(-s*splay), 0); rig["legs"].append(hip)
        if wheels is None:
            block((0.98*U, 1.0*U, 1.72*U), pn, (0, 0, -0.86*U), hip, bevel=0.022); block((1.02*U, 1.04*U, 0.1*U), cloth(shade(pants, 0.7), True), (0, 0, -1.66*U), hip, bevel=0.01)
            block((0.98*U, 1.22*U, 0.3*U), shoe, (0, -0.1*U, -1.8*U), hip, bevel=0.03); block((1.02*U, 1.28*U, 0.11*U), sole, (0, -0.1*U, -1.945*U), hip, bevel=0.012)
            for k in range(2): block((0.5*U, 0.05*U, 0.05*U), sole, (0, (-0.62 + k*0.17)*U, -1.645*U - 0.001), hip, bevel=0)
        else:
            block((U*0.84, U*0.84, 1.1*U), pn, (0, 0, -0.55*U), hip, bevel=0.03); axle = empty((0, 0, -1.4*U), 0, hip); axle.rotation_euler.x = math.radians(wheels)
            rod((-0.42*U, 0, 0), (0.42*U, 0, 0), 0.82*U, mat("16171a", 0.8), axle)
            for side in (-1, 1):
                rod((side*0.4*U, 0, 0), (side*0.47*U, 0, 0), 0.55*U, mat("ffcf33", 0.5), axle); block((0.04*U, 1.0*U, 0.2*U), mat("d3142d", 0.5), (side*0.49*U, 0, 0), axle, bevel=0)
        pivot = empty((s*1.5*U, 0, 3.75*U), 0, g); pivot.rotation_euler = (math.radians(-sw), math.radians(-s*a), 0); rig["arms"].append(pivot)
        if long_:
            block((1.04*U, 1.06*U, 1.62*U), sh, (0, 0, -0.56*U), pivot, bevel=0.045); block((0.98*U, 1.0*U, 0.2*U), dark, (0, 0, -1.4*U), pivot, bevel=0.03)
        else:
            block((U*0.96, U*0.96, 1.6*U), skin, (0, 0, -0.65*U), pivot, bevel=0.04); block((1.07*U, 1.09*U, 0.98*U), sh, (0, 0, -0.24*U), pivot, bevel=0.035); block((1.09*U, 1.11*U, 0.08*U), dark if kind != "tee" else light_, (0, 0, -0.7*U), pivot, bevel=0.01)
        block((0.88*U, 0.88*U, 0.42*U), skin, (0, 0, -1.66*U), pivot, bevel=0.05)
    f = -0.5*U*(2.2*puff - 1.2)
    block((2*U*puff, U*(2.2*puff - 1.2), 2*U*(0.6 + 0.4*puff)), sh, (0, 0, 3*U), g, bevel=0.04 if puff == 1 else 0.16)
    def on(x, z, w, h_, m, out=0.03, bevel=0.012): return block((w*U, 0.06, h_*U), m, (x*U, f - out + 0.022, (3 + z)*U), g, bevel=bevel)
    if puff == 1:
        block((2.03*U, 1.05*U, 0.16*U), dark if kind in ("hoodie", "jacket", "cardigan") else cloth(shade(pants, 0.55)), (0, 0, 2.09*U), g, bevel=0.015)
        if kind == "hoodie":
            on(0, -0.42, 1.15, 0.56, cloth(shade(shirt, 0.88)), 0.035, 0.02); block((1.5*U, 0.62*U, 0.46*U), sh, (0, 0.42*U, 3.98*U), g, bevel=0.07); block((1.36*U, 0.4*U, 0.2*U), dark, (0, -0.32*U, 4.0*U), g, bevel=0.04)
            for s in (-1, 1): rod((s*0.24*U, f - 0.02, 3.86*U), (s*0.27*U, f - 0.024, 3.28*U), 0.011, light_, g)
        elif kind == "jacket":
            on(0, 0.05, 0.72, 1.86, light_, 0.022); [on(s*0.42, 0.05, 0.12, 1.86, dark, 0.045) for s in (-1, 1)]
            for s in (-1, 1): block((0.56*U, 0.3*U, 0.36*U), dark, (s*0.5*U, -0.38*U, 3.92*U), g, bevel=0.03)
            for k in range(7): ball(0.03, mat("f3c33c", 0.25, 0.9), ((-0.3 + 0.1*k)*U, f - 0.035, (3.62 - 0.2*math.sin(math.pi*k/6))*U), g, sub=1)
        elif kind == "suit": on(0, 0.35, 0.8, 1.25, light_, 0.022); [box((0.42*U, 0.06, 1.35*U), dark, (s*0.4*U, f - 0.02, 3.3*U), g, 0.01, (0, s*14, 0)) for s in (-1, 1)]
        elif kind == "cardigan":
            on(0, 0.05, 0.6, 1.86, light_, 0.022)
            for k in range(3): ball(0.026, mat("f3c33c", 0.3, 0.6), (0.4*U, f - 0.03, (2.5 + 0.45*k)*U), g, sub=1)
            for k in range(9): ball(0.03, mat("fbf7ef", 0.25), ((-0.44 + 0.11*k)*U, f - 0.04, (3.86 - 0.24*math.sin(math.pi*k/8))*U), g, sub=2)
        elif kind == "polo": [box((0.5*U, 0.07, 0.24*U), dark, (s*0.26*U, f - 0.012, 3.88*U), g, 0.012, (0, s*24, 0)) for s in (-1, 1)]; on(0, 0.5, 0.16, 0.6, dark)
        elif kind == "sport": on(0, 0.25, 2.0, 0.3, light_, 0.026, 0.004); on(0, -0.1, 2.0, 0.1, light_, 0.026, 0.004)
        elif kind == "stripe": [on(0, z, 2.0, 0.2, light_, 0.026, 0.004) for z in (-0.55, -0.05, 0.45)]
        elif kind == "apron": on(0, -0.2, 1.4, 1.6, cloth("3f8f63"), 0.04)
        elif kind == "jumpsuit": on(0, 0.0, 0.07, 1.9, mat("dddddd", 0.3, 0.8)); on(0.5, 0.45, 0.62, 0.3, light_)
        else: block((1.0*U, 0.5*U, 0.12*U), dark, (0, -0.28*U, 4.0*U), g, bevel=0.02)
    if fry:
        a = math.radians(arms[1]); hx, hz = 1.5*U + 1.75*U*math.sin(a), 3.75*U - 1.75*U*math.cos(a)
        rig["held"] = block((0.36*U, 0.36*U, 1.9*U), mat("ffc531", 0.45), (hx, -0.65*U, hz + 0.5*U), g, rot=(0, math.radians(12), 0), bevel=0.035)
    h = empty((0, 0, (4.0 + 0.65*head)*U), look, g, scale=head); rig["head"] = h
    block((1.22*U, 1.2*U, 1.25*U), skin, (0, 0, 0), h, bevel=0.105)
    o = mesh([(-0.6*U, 0, -0.6*U), (0.6*U, 0, -0.6*U), (0.6*U, 0, 0.6*U), (-0.6*U, 0, 0.6*U)], [(0, 1, 2, 3)], decal(f"face_{'shades' if shades else FACES.get(mood, 'smug')}_{mouth or ('open' if mood == 'shock' else 'closed')}.png"), h, (0, -0.605*U, 0), smooth=False)
    uv = o.data.uv_layers.new(name="UVMap")
    for i, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c_
    if shades:
        for s in (-1, 1): block((0.5*U, 0.1*U, 0.32*U), mat("0b0c10", 0.08, 0.3), (s*0.29*U, -0.64*U, 0.13*U), h, bevel=0.025); block((0.05*U, 0.75*U, 0.07*U), mat("0b0c10", 0.3), (s*0.62*U, -0.28*U, 0.2*U), h, bevel=0)
        block((0.2*U, 0.08*U, 0.07*U), mat("0b0c10", 0.2), (0, -0.64*U, 0.2*U), h, bevel=0.005)
    if hair == "e4e4ea":                                                # granny's glasses
        for s in (-1, 1):
            for q in range(14):
                a, b_ = 2*math.pi*q/14, 2*math.pi*(q + 1)/14; rod(((s*0.22 + 0.17*math.cos(a))*U, -0.65*U, (0.06 + 0.17*math.sin(a))*U), ((s*0.22 + 0.17*math.cos(b_))*U, -0.65*U, (0.06 + 0.17*math.sin(b_))*U), 0.008, mat("b23a6b", 0.3), h, n=6)
    hair_for(h, hair, {"e4e4ea": "curls", "151112": "slick", "d9d9de": "slick"}.get(hair) or ("messy" if OUTFIT.get(shirt) else ("messy", "bob", "slick", "messy")[int(n*90) % 4]), hair_up)
    return g

# ---------------------------------------------------------------- town
def house(x, y, wall, roof):
    k = random.Random(wall + roof); style = k.choice(("brick", "siding", "brick")); body = pattern({"e8d6b3": "c65b43", "e9c2a0": "b9523c", "d9d4c8": "9c4a3a"}.get(wall, wall) if style == "brick" else wall, style)
    g = empty((x, y, 0)); trim = mat("f6f1e6", 0.6)
    box((3.6, 3, 3.6), body, (0, 0, 1.8), g, 0.02); box((3.72, 3.12, 0.4), photo("concrete", 1.5, "c9c4ba"), (0, 0, 0.2), g, 0.02)
    v = [(-2.05,-1.8,3.55),(2.05,-1.8,3.55),(2.05,1.8,3.55),(-2.05,1.8,3.55),(-2.05,0,5.15),(2.05,0,5.15)]
    mesh(v, [(0,1,5,4),(2,3,4,5),(1,2,5),(3,0,4),(0,3,2,1)], pattern(roof, "tiles"), g, smooth=False); box((4.2, 0.1, 0.16), trim, (0, -1.8, 3.56), g, 0.01); box((0.6, 0.6, 1.3), pattern("9c4a3a", "brick"), (1.1, 0.7, 4.9), g, 0.02)
    for wx in (-1.12, 0, 1.12):
        for wz in (1.15, 2.7):
            if wx == 0 and wz < 2: continue
            box((0.8, 0.08, 0.96), trim, (wx, -1.52, wz), g, 0.015); box((0.64, 0.1, 0.8), mat("8fc6ea", 0.05, 0.3), (wx, -1.53, wz), g, 0.005); box((0.05, 0.12, 0.8), trim, (wx, -1.54, wz), g, 0); box((0.64, 0.12, 0.05), trim, (wx, -1.54, wz), g, 0); box((0.94, 0.2, 0.09), trim, (wx, -1.58, wz - 0.52), g, 0.01)
            if wz < 2:
                box((0.78, 0.2, 0.18), mat("7a4a2a", 0.8), (wx, -1.64, wz - 0.64), g, 0.01)
                for q in range(5): ball(0.075, mat(("e8455a", "ffd23c", "f7f2ff")[q % 3], 0.7), (wx - 0.3 + q*0.15, -1.66, wz - 0.5), g, sub=1)
    box((0.86, 0.1, 1.72), trim, (0, -1.52, 1.1), g, 0.015); box((0.7, 0.12, 1.6), mat(k.choice(("b2322f", "2f6b57", "2c5a8c")), 0.45), (0, -1.54, 1.05), g, 0.02); ball(0.04, mat("e9c04a", 0.2, 0.9), (0.24, -1.62, 1.05), g, sub=2)
    for q in range(6): box((0.2, 0.62, 0.04), mat("d3453d" if q % 2 else "f6f1e6", 0.8), (-0.5 + q*0.2, -1.82, 2.12), g, 0.005, (24, 0, 0))
    return g

def voxel_tree(x, y):
    rod((x, y, 0), (x, y, 1.7), 0.17, noisy("6b4a2b", "4f3520", 9, 0.95, bump=0.6), r2=0.11, n=9); p = random.Random(round(x*31 + y*17))
    for dx, dy, dz, s in ((0, 0, 2.35, 0.95), (-0.55, -0.1, 1.95, 0.62), (0.58, 0.1, 2.05, 0.66), (0.08, 0.1, 3.05, 0.62), (0.1, -0.45, 2.1, 0.58)):
        ball(s, noisy("4a9a35", "78bd4c", 5, 0.9, 0.35, 0.65, 0.5), (x + dx, y + dy, dz), None, (1, 1, 0.88), 2, 0.06, p.random(), smooth=False)

def ground():
    box((60, 60, 0.2), photo("asphalt", 3.2, "8e8f96"), (0, 5, -0.1), bevel=0)
    for x in range(-24, 25, 3): box((1.5, 0.14, 0.012), mat("ffc91f", 0.7), (x, 5.2, 0.006), bevel=0)
    box((60, 1.9, 0.18), photo("concrete", 2.4, "e6e0d6"), (0, 9.1, 0.09), bevel=0.02); box((60, 0.16, 0.2), photo("concrete", 1.2, "f4efe6"), (0, 8.1, 0.1), bevel=0.02)
    for x in range(-28, 29, 2): box((0.03, 1.9, 0.012), mat("8d877d", 0.9), (x, 9.1, 0.184), bevel=0)
    box((60, 30, 0.2), photo("grass", 2.6, "c9f09a"), (0, 25, -0.02), bevel=0)

def cloudy(bg):
    """Clouds drawn on the sky behind everything. The light the sky gives stays the plain colour, so nothing flickers."""
    nt = scene.world.node_tree; N, L = nt.nodes, nt.links; out = N["World Output"]
    sky = N.new("ShaderNodeBackground"); tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    grad = N.new("ShaderNodeValToRGB"); e = grad.color_ramp.elements; e[0].position, e[1].position = 0.0, 0.55; L.new(sep.outputs["Z"], grad.inputs["Fac"])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 2.2, 6.5); L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    puff = N.new("ShaderNodeTexNoise"); puff.inputs["Scale"].default_value = 1.7; puff.inputs["Detail"].default_value = 9; puff.inputs["Roughness"].default_value = 0.56; L.new(mp.outputs["Vector"], puff.inputs["Vector"])
    edge = N.new("ShaderNodeValToRGB"); q = edge.color_ramp.elements; q[0].position, q[1].position = 0.52, 0.68; L.new(puff.outputs["Fac"], edge.inputs["Fac"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(edge.outputs["Color"], mix.inputs[0]); L.new(grad.outputs["Color"], mix.inputs[6]); L.new(mix.outputs[2], sky.inputs["Color"])
    path = N.new("ShaderNodeLightPath"); sw = N.new("ShaderNodeMixShader"); L.new(path.outputs["Is Camera Ray"], sw.inputs[0]); L.new(bg.outputs[0], sw.inputs[1]); L.new(sky.outputs[0], sw.inputs[2]); L.new(sw.outputs[0], out.inputs["Surface"])
    return e, mix

# mood -> (horizon, top of the sky, cloud colour)
SKIES = {"day": ("9fd8ff", "1f7fe8", "ffffff"), "indoor": ("9fd8ff", "2f8be8", "ffffff"), "sunset": ("ffc27a", "e0668a", "ffe3c4"), "night": ("22356e", "0b1236", "33457f"),
         "blackout": ("26366e", "101a44", "33406f"), "overload": ("8a3ac0", "2a0f5e", "b06be0")}

# ---------------------------------------------------------------- floors and walls for places.py
def tiles_floor(hexc, w, h, gap, line, rough=0.7, bump=0.4):
    key = ("floor", hexc, w, h)
    if key in MATS: return MATS[key]
    m = mat(hexc, rough, name=f"floor{hexc}{w}").copy(); N, L, b = nodes_of(m); tc = N.new("ShaderNodeTexCoord"); t = N.new("ShaderNodeTexBrick"); L.new(tc.outputs["Object"], t.inputs["Vector"])
    t.inputs["Scale"].default_value = 1; t.inputs["Brick Width"].default_value = w; t.inputs["Row Height"].default_value = h; t.inputs["Mortar Size"].default_value = gap
    t.inputs["Color1"].default_value = rgb(shade(hexc, 1.07)); t.inputs["Color2"].default_value = rgb(shade(hexc, 0.86)); t.inputs["Mortar"].default_value = rgb(shade(hexc, line)); L.new(t.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.015; bp.invert = True; L.new(t.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    MATS[key] = m; return m

FLOORS = {"8a6242": "planks", "b98a5a": "planks", "2a2230": "planks", "d9cdb8": "checks", "6d7278": "pavers", "cfc4b0": "pavers", "6cae45": "grass", "56575c": "road"}
def floor_of(m):
    c = m.name.split(".")[0]; kind = FLOORS.get(c)
    if kind == "planks": return tiles_floor(c, 1.9, 0.22, 0.008, 0.45, 0.5)
    if kind == "checks": return tiles_floor("e9e2d2", 0.62, 0.62, 0.012, 0.6, 0.25)
    if kind == "pavers": return tiles_floor(c, 0.8, 0.5, 0.018, 0.62, 0.85)
    if kind == "grass": return photo("grass", 2.6, "c9f09a")
    if kind == "road": return photo("asphalt", 3.2, "8e8f96")
    return m
def stone_of(c): return photo("concrete", 2.6, "fff6e2", 0.8)
def roof_of(c): return pattern(c, "tiles")
def wall_of(c): return pattern(c, "siding")
def wood_of(c): return pattern(c, "siding", 0.55)

def detailed_pigeon(loc, rz=-25, scale=1):
    g = empty(loc, rz, scale=scale); PIGEONS[g] = (g.location.copy(), g.rotation_euler.copy(), scale)
    grey, dark, pale, beak = cloth("9aa3b2"), cloth("5d6675"), cloth("c3cad6"), mat("f0a030", 0.5)
    block((0.15, 0.23, 0.13), grey, (0, 0.005, 0.105), g, bevel=0.028); block((0.11, 0.06, 0.09), pale, (0, -0.1, 0.1), g, bevel=0.018)
    for s in (-1, 1):
        block((0.022, 0.19, 0.085), cloth("7c8696"), (s*0.082, 0.02, 0.115), g, (0, s*6, 0), 0.01); block((0.026, 0.05, 0.075), dark, (s*0.083, 0.075, 0.108), g, (0, s*6, 0), 0.008); block((0.026, 0.03, 0.07), dark, (s*0.083, 0.02, 0.108), g, (0, s*6, 0), 0.008)
        rod((s*0.036, -0.01, 0.045), (s*0.036, -0.02, 0.006), 0.009, beak, g, n=8); block((0.03, 0.055, 0.01), beak, (s*0.036, -0.035, 0.005), g, bevel=0.003)
    block((0.1, 0.12, 0.03), dark, (0, 0.165, 0.115), g, (14, 0, 0), 0.008)
    block((0.092, 0.086, 0.045), mat("2f9a7c", 0.25, 0.55), (0, -0.095, 0.178), g, bevel=0.014); block((0.096, 0.09, 0.022), mat("8a55b5", 0.25, 0.55), (0, -0.092, 0.16), g, bevel=0.008)
    block((0.1, 0.1, 0.1), cloth("71849a"), (0, -0.12, 0.232), g, bevel=0.022)
    block((0.034, 0.055, 0.022), beak, (0, -0.186, 0.226), g, bevel=0.006); block((0.03, 0.04, 0.012), mat("c97f1c", 0.5), (0, -0.18, 0.211), g, bevel=0.004)
    for s in (-1, 1):
        ball(0.017, mat("ffffff", 0.3), (s*0.03, -0.166, 0.252), g, (1, 0.35, 1.15), 2); ball(0.0095, mat("141414", 0.2), (s*0.029, -0.172, 0.251), g, (1, 0.4, 1.1), 2)
        block((0.036, 0.008, 0.008), cloth("4b586a"), (s*0.031, -0.171, 0.27), g, (0, s*10, 0), 0.002)
