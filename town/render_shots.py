"""One-time render of the shot library.  Only needed to add or change a SHOT, never per episode.

    pip install bpy        (Blender as a Python module)
    python town/render_shots.py [--force]

Writes town/shots/<name>.jpg and town/shots/shots.json (where each price tag sits on screen).
Tags are rendered blank; make.py draws the text and colour per episode.
"""
import bpy, json, math, random, sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "shots"
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
MATS = {}

def mat(hexc, rough=0.5, metal=0.0, emit=0.0, name=None):
    key = (hexc, rough, metal, emit, name)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name or hexc); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    col = tuple(lin(int(hexc[i:i+2], 16) / 255) for i in (0, 2, 4)) + (1,)
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = col
        b.inputs["Emission Strength"].default_value = emit
    MATS[key] = m
    return m

def noisy(a, b_, scale, rough, lo=0.45, hi=0.55, bump=0.0):
    m = mat(a, rough, name=f"noise{a}{b_}{scale}").copy()
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
    n.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[1].position = lo, hi
    e[0].color = b.inputs["Base Color"].default_value
    e[1].color = mat(b_).node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.03
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def link(o, parent=None):
    scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def empty(loc=(0,0,0), rz=0, parent=None, scale=1):
    o = link(bpy.data.objects.new("e", None), parent)
    o.location = loc; o.rotation_euler.z = math.radians(rz); o.scale = (scale,)*3
    return o

def mesh(verts, faces, m, parent=None, loc=(0,0,0), rot=(0,0,0), bevel=0.0, smooth=True, seg=4):
    me = bpy.data.meshes.new("m"); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(m)
    o = link(bpy.data.objects.new("o", me), parent)
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if bevel:
        mod = o.modifiers.new("b", "BEVEL"); mod.width = bevel; mod.segments = seg
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def box(size, m, loc, parent=None, bevel=0.04, rot=(0,0,0), taper=(1,1), shift=0.0):
    x, y, z = (s/2 for s in size); tx, ty = taper
    v = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
         (-x*tx+shift,-y*ty,z),(x*tx+shift,-y*ty,z),(x*tx+shift,y*ty,z),(-x*tx+shift,y*ty,z)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o = mesh(v, f, m, parent, loc, rot, bevel)
    if bevel:
        o.modifiers.new("n", "WEIGHTED_NORMAL")
    return o

def rod(a, b, r, m, parent=None, r2=None, n=24):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; r2 = r if r2 is None else r2
    v = [(r*math.cos(t), r*math.sin(t), 0) for t in (2*math.pi*i/n for i in range(n))]
    v += [(r2*math.cos(t), r2*math.sin(t), L) for t in (2*math.pi*i/n for i in range(n))]
    f = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2*n))]
    o = mesh(v, f, m, parent, a, bevel=min(r, r2)*0.25 if min(r, r2) > 0.02 else 0, smooth=True)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o

def wheel(g, x, y, r=0.36):
    s = 1 if y > 0 else -1
    rod((x, y-s*0.13, r), (x, y+s*0.11, r), r, mat("101113", 0.85), g)
    rod((x, y+s*0.1, r), (x, y+s*0.125, r), r*0.62, mat("9a9ea6", 0.35, 0.9), g)
    rod((x, y+s*0.12, r), (x, y+s*0.145, r), r*0.17, mat("33363b", 0.4, 0.8), g)
    for k in range(6):
        a = k*math.pi/3
        rod((x+math.cos(a)*r*0.3, y+s*0.127, r+math.sin(a)*r*0.3),
            (x+math.cos(a)*r*0.42, y+s*0.127, r+math.sin(a)*r*0.42), r*0.07, mat("26282c", 0.5), g)

def beater(loc, rz):
    """Rusty hatchback; nose points to local +x."""
    g = empty(loc, rz)
    rust = noisy("8b9297", "6e3416", 3.4, 0.62, 0.52, 0.56, 0.4)
    dark = mat("191a1d", 0.7)
    box((3.1, 1.52, 0.52), rust, (0, 0, 0.66), g, 0.13)
    box((1.0, 1.44, 0.14), rust, (0.98, 0, 0.94), g, 0.06, rot=(0, 4, 0))
    box((1.85, 1.44, 0.66), rust, (-0.54, 0, 1.22), g, 0.1, taper=(0.76, 0.86), shift=-0.04)
    glass = mat("41545c", 0.06, 0.6)
    for s in (-1, 1):
        box((0.62, 0.03, 0.36), glass, (-0.19, s*0.678, 1.27), g, 0.03, rot=(s*8.5, 0, 0), taper=(0.78, 1), shift=-0.04)
        box((0.6, 0.03, 0.36), glass, (-0.93, s*0.678, 1.27), g, 0.03, rot=(s*8.5, 0, 0), taper=(0.82, 1), shift=0.03)
        for x in (0.98, -1.02):
            rod((x, s*0.66, 0.42), (x, s*0.775, 0.42), 0.45, dark, g)
            wheel(g, x, s*0.7)
        box((0.14, 0.1, 0.14), dark, (0.42, s*0.82, 1.05), g, 0.03)
        box((0.012, 0.005, 0.46), dark, (-0.56, s*0.762, 0.66), g, 0)
        box((0.16, 0.025, 0.04), dark, (-0.38, s*0.768, 0.8), g, 0.008)
        box((0.07, 0.27, 0.19), mat("c9c4a8", 0.15, 0.5), (1.565, s*0.52, 0.72), g, 0.04)
        box((0.06, 0.27, 0.06), mat("d1781f", 0.3), (1.57, s*0.52, 0.575), g, 0.015)
    # windscreen, sloped with the cabin front
    box((0.035, 1.14, 0.5), glass, (0.265, 0, 1.25), g, 0.02, rot=(0, -23, 0))
    rod((0.36, -0.45, 1.08), (0.26, 0.15, 1.34), 0.012, dark, g)
    box((0.06, 0.62, 0.17), dark, (1.56, 0, 0.71), g, 0.02)
    for k in range(3):
        box((0.02, 0.58, 0.018), mat("5b5e63", 0.4, 0.8), (1.595, 0, 0.66+k*0.05), g, 0)
    for x in (1.57, -1.57):
        box((0.16, 1.6, 0.2), mat("26272a", 0.75), (x, 0, 0.45), g, 0.06)
    return g

def sports(loc, rz, colour):
    g = empty(loc, rz)
    paint = mat(colour, 0.16, 0.25)
    box((3.5, 1.7, 0.42), paint, (0, 0, 0.55), g, 0.18, taper=(0.96, 0.9))
    box((1.9, 1.45, 0.45), paint, (-0.35, 0, 0.96), g, 0.14, taper=(0.45, 0.78), shift=-0.12)
    box((1.55, 1.36, 0.33), mat("14222b", 0.04, 0.7), (-0.3, 0, 1.0), g, 0.08, taper=(0.56, 0.9), shift=-0.1)
    for s in (-1, 1):
        for x in (1.15, -1.1): wheel(g, x, s*0.82, 0.38)
        box((0.07, 0.4, 0.07), mat("eaf4ff", 0.2, emit=4), (1.74, s*0.52, 0.66), g, 0.02)
    box((0.1, 1.0, 0.16), mat("0c0d0f", 0.6), (1.74, 0, 0.46), g, 0.03)
    return g

def ground():
    box((60, 60, 0.2), noisy("55565a", "6a6a6d", 38, 0.93, bump=0.4), (0, 5, -0.1), bevel=0)
    for x in range(-24, 25, 3):
        box((1.5, 0.14, 0.01), mat("e8b93c", 0.8), (x, 5.2, 0.006), bevel=0)
    for y in range(-1, 0):
        pass
    box((60, 1.5, 0.16), noisy("b9b4ab", "a8a39a", 9, 0.9), (0, 9.3, 0.08), bevel=0.04)
    box((60, 30, 0.2), noisy("5d9a3c", "79b84a", 6, 0.95, bump=0.8), (0, 25, -0.02), bevel=0)

def house(x, y, wall, roof):
    g = empty((x, y, 0))
    box((3.6, 3, 3.6), mat(wall, 0.85), (0, 0, 1.8), g, 0.03)
    v = [(-2,-1.7,3.6),(2,-1.7,3.6),(2,1.7,3.6),(-2,1.7,3.6),(-2,0,5.1),(2,0,5.1)]
    mesh(v, [(0,1,5,4),(2,3,4,5),(1,2,5),(3,0,4),(0,3,2,1)], mat(roof, 0.8), g, smooth=False)
    for wx in (-1.05, 0, 1.05):
        for wz in (1.0, 2.55):
            box((0.72, 0.08, 0.86), mat("f4efe2", 0.6), (wx, -1.52, wz), g, 0.02)
            box((0.6, 0.1, 0.74), mat("40566b", 0.08, 0.5), (wx, -1.53, wz), g, 0.01)

U = 0.3  # one stud

def block(size, m, loc, parent, rot=(0,0,0), bevel=0.012):
    return box(size, m, loc, parent, bevel, rot)

def r6(loc, rz, shirt, pants, hair, mood="shock", arms=(0, 0), look=0, shades=False, mouth=None, fry=False):
    """R6 proportions: head 1.25, torso 2x2x1, limbs 1x2x1 studs. arms = raise angle per side."""
    g = empty(loc, rz)
    skin, sh, pn = mat("f2c14e", 0.75), mat(shirt, 0.8), mat(pants, 0.8)
    ink, white, hm = mat("141414", 0.5), mat("ffffff", 0.5), mat(hair, 0.8)
    for s, a in zip((-1, 1), arms):
        block((U, U, 2*U), pn, (s*U/2, 0, U), g)
        pivot = empty((s*1.5*U, 0, 3.75*U), 0, g); pivot.rotation_euler.y = math.radians(-s*a)
        block((U, U, 2*U), sh, (0, 0, -0.75*U), pivot)
        block((U*1.01, U*1.01, U*0.5), skin, (0, 0, -1.55*U), pivot)
    block((2*U, U, 2*U), sh, (0, 0, 3*U), g)
    if fry:  # held in the raised right hand, kept upright
        a = math.radians(arms[1]); hx, hz = 1.5*U + 1.75*U*math.sin(a), 3.75*U - 1.75*U*math.cos(a)
        block((0.34*U, 0.34*U, 1.9*U), mat("ffc531", 0.6), (hx, -0.65*U, hz + 0.5*U), g, rot=(0, math.radians(12), 0), bevel=0.02)
    h = empty((0, 0, 4.65*U), look, g)
    block((1.25*U,)*3, skin, (0, 0, 0), h, bevel=0.07)
    f = -0.625*U - 0.004
    def px(x, z, w, hgt, m=ink): block((w*U, 0.008, hgt*U), m, (x*U, f, z*U), h, bevel=0)
    for s in (-1, 1):
        if shades:
            px(s*0.27, 0.12, 0.44, 0.2)
        else:
            px(s*0.25, 0.1, 0.17, 0.3 if mood == "shock" else 0.24)
            block((0.05*U, 0.006, 0.09*U), white, (s*0.25*U + 0.01, f - 0.006, 0.17*U), h, bevel=0)
        for k in range(3):  # brows, stepped like pixels
            tilt = (1 - k) * (0.045 if mood == "shock" else -0.035)
            px(s*(0.13 + k*0.12), 0.38 + tilt, 0.13, 0.07)
    if shades: px(0, 0.14, 0.12, 0.05)
    mouth = mouth or ("open" if mood == "shock" else "closed")
    if mouth == "open":
        px(0, -0.3, 0.34, 0.3); block((0.24*U, 0.006, 0.09*U), mat("d9555c", 0.6), (0, f-0.006, -0.39*U), h, bevel=0)
    else:
        px(0, -0.32, 0.4, 0.08)
        if mood != "shock": px(-0.24, -0.25, 0.09, 0.08); px(0.24, -0.25, 0.09, 0.08)
    block((1.34*U, 1.34*U, 0.32*U), hm, (0, 0, 0.7*U), h)
    block((1.34*U, 0.3*U, 0.95*U), hm, (0, 0.54*U, 0.22*U), h)
    for i in range(5):
        x = -0.52 + i*0.26
        block((0.25*U, 0.3*U, random.uniform(0.2, 0.42)*U), hm, (x*U, -0.55*U, 0.66*U), h)
        block((0.25*U, 0.5*U, random.uniform(0.3, 0.55)*U), hm, (x*U, 0.05*U, 0.92*U), h)
    return g

def voxel_tree(x, y):
    block((0.3, 0.3, 1.6), mat("6b4a2b", 0.9), (x, y, 0.8), None)
    for dx, dz, s in [(0,2.0,1.3), (-0.5,1.7,0.8), (0.55,1.85,0.85), (0.05,2.85,0.8)]:
        block((s, s, s*0.8), mat("4f9a35" if s > 1 else "63b043", 0.9), (x+dx, y, dz), None, bevel=0.03)

# ---------------------------------------------------------------- set
ground()
for i, (w, r) in enumerate([("e8d6b3","8a4b36"),("b9c8cf","4d5560"),("e9c2a0","6f4337"),
                            ("d9d4c8","55453c"),("c9d3b4","7d4a3a"),("e6cf9e","4a515c")]):
    house(-11 + i*4.4, 15 + (i % 2), w, r)
for x, y in [(-6.5,11),(-2.2,12),(2.4,12.5),(6.8,11)]:
    voxel_tree(x, y)
for x in (-3.4, 3.6):
    block((0.14, 0.14, 3.2), mat("33363b", 0.5), (x, 9.0, 1.6), None)
    block((0.55, 0.25, 0.2), mat("fff2c0", 0.4, emit=1.5), (x, 8.9, 3.25), None)

beater((-0.5, 1.0, 0), -38)
sports((2.3, 3.4, 0), -122, "d3142d"); sports((4.6, 6.6, 0), -118, "46c42a")

def sky_and_lights():
    w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.24, 0.5, 0.9, 1); bg.inputs["Strength"].default_value = 0.9
    l = bpy.data.lights.new("s", "SUN"); l.energy = 3.4; l.color = (1, 0.93, 0.8); l.angle = 0.03
    o = link(bpy.data.objects.new("s", l)); o.rotation_euler = (math.radians(46), math.radians(34), 0)
sky_and_lights()
cam = bpy.data.cameras.new("c"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
c = link(bpy.data.objects.new("c", cam)); scene.camera = c
r = scene.render
r.engine = "CYCLES"; r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 100
scene.cycles.samples = 10; scene.cycles.use_denoising = True; scene.cycles.max_bounces = 3
scene.view_settings.view_transform = "Standard"; scene.view_settings.exposure = -0.1
r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92

def aim(pos, target, lens):
    c.location = pos; cam.lens = lens
    c.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- tags (blank) and shots
def tag(width, loc, post):
    """A blank floating sign. Returns its corner points for projection."""
    g = empty(loc)
    box((width, 0.12, width*0.46), mat("17181d", 0.4), (0, 0, 0), g, 0.07)
    rod((0, 0, -width*0.23), (0, 0, -width*0.23-post), width*0.022, mat("33363b", 0.35, 0.8), g)
    return [Vector(loc) + Vector((sx*width/2, -0.06, sz*width*0.23)) for sx in (-1, 1) for sz in (-1, 1)]

def hero(loc, rz=0, mood="shock", arms=(20, 20), **k):
    return r6(loc, rz, "7d8288", "2b2f38", "5a331b", mood=mood, arms=arms, **k)
def chad(loc, rz=0, **k):
    return r6(loc, rz, "1b1c22", "26272d", "151112", mood="smug", shades=True, **k)
def brad(loc, rz=0, **k):
    return r6(loc, rz, "ece8de", "8a8f99", "e7b842", mood="smug", shades=True, **k)

MOUTHS = ("open", "closed")
# name -> (people, tags [(width, position, post)], camera (position, target, lens))
SHOTS = {}
for m in MOUTHS:
    SHOTS[f"wide_{m}"] = (lambda m=m: [hero((-0.75,-1.0,0), 8, arms=(25,95), mouth=m), chad((1.0,-0.7,0), -12, arms=(10,10)), brad((1.6,0.1,0), -16, arms=(10,150))],
        [(1.3, (-0.7,1.0,2.65), 0.9), (1.3, (1.75,3.4,2.45), 0.8), (1.3, (1.9,4.5,3.3), 1.6)], ((0.1,-7.4,2.6), (0.1,0.6,1.35), 46))
    SHOTS[f"shock_{m}"] = (lambda m=m: [hero((-0.3,-2.2,0), 6, arms=(35,120), mouth=m)],
        [(1.0, (0.05,-0.4,2.35), 0.8)], ((0.0,-4.7,1.75), (-0.08,-2.0,1.62), 52))
    SHOTS[f"fry_{m}"] = (lambda m=m: [hero((-0.45,-2.2,0), 6, mood="smug", arms=(15,125), mouth=m, fry=True)],
        [(1.0, (-0.4,-0.4,2.55), 0.9)], ((0.0,-5.3,1.7), (-0.1,-2.0,1.55), 50))
    SHOTS[f"calm_{m}"] = (lambda m=m: [hero((0.35,-1.3,0), -6, arms=(30,30), mouth=m)],
        [(1.35, (-0.3,0.9,2.7), 0.9)], ((0.3,-6.0,2.0), (-0.05,0.0,1.45), 50))
    SHOTS[f"win_{m}"] = (lambda m=m: [hero((0.35,-1.3,0), -6, mood="smug", arms=(165,165), mouth=m)],
        [(1.35, (-0.3,0.9,2.7), 0.9)], ((0.3,-6.0,2.0), (-0.05,0.0,1.45), 50))
for k, a in (("a", (12,100)), ("b", (12,125))):
    SHOTS[f"rivals_{k}"] = (lambda k=k, a=a: [chad((1.95,1.0,0), -4, arms=a, look=-4), brad((2.8,1.5,0), -14, arms=(140 if k == "a" else 160, 12))],
        [(1.3, (2.3,1.7,2.45), 1.0)], ((2.55,-3.9,1.05), (2.32,1.2,1.55), 46))

def family(o):
    for ch in o.children: yield from family(ch)
    yield o

OUT.mkdir(exist_ok=True)
meta = {}
for name, (people, tags, camera) in SHOTS.items():
    before = set(scene.collection.objects)
    random.seed(7)     # same hair in every pose, so only the intended thing changes
    people()
    corners = [tag(*t) for t in tags]
    aim(*camera)
    bpy.context.view_layer.update()
    meta[name] = []
    for pts in corners:
        uv = [world_to_camera_view(scene, c, p) for p in pts]
        xs, ys = [u.x*1080 for u in uv], [(1-u.y)*1920 for u in uv]
        meta[name].append([round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))])
    r.filepath = str(OUT / f"{name}.jpg")
    if "--force" in sys.argv or not Path(r.filepath).exists():
        bpy.ops.render.render(write_still=True)
    for o in [o for o in scene.collection.objects if o not in before and o.parent is None]:
        for x in list(family(o)): bpy.data.objects.remove(x)
(OUT / "shots.json").write_text(json.dumps(meta, indent=1))
print("DONE", len(meta))
