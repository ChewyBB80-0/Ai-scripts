"""One-time render of the shot library.  Only needed to add or change a SHOT, never per episode.

    pip install bpy        (Blender as a Python module)
    python town/render_shots.py [--force] [--only crowd,plugged]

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

def r6(loc, rz, shirt, pants, hair, mood="shock", arms=(0, 0), look=0, shades=False, mouth=None, fry=False,
       legs=(0, 0), swing=(0, 0), splay=0, hair_up=1.0):
    """R6 proportions: head 1.25, torso 2x2x1, limbs 1x2x1 studs. arms = raise angle per side,
    swing / legs = forward angle per arm / leg, splay = legs apart, hair_up stretches the hair."""
    g = empty(loc, rz)
    skin, sh, pn = mat("f2c14e", 0.75), mat(shirt, 0.8), mat(pants, 0.8)
    ink, white, hm = mat("141414", 0.5), mat("ffffff", 0.5), mat(hair, 0.8)
    for s, a, sw, lg in zip((-1, 1), arms, swing, legs):
        hip = empty((s*U/2, 0, 2*U), 0, g); hip.rotation_euler = (math.radians(-lg), math.radians(-s*splay), 0)
        block((U, U, 2*U), pn, (0, 0, -U), hip)
        pivot = empty((s*1.5*U, 0, 3.75*U), 0, g); pivot.rotation_euler = (math.radians(-sw), math.radians(-s*a), 0)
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
        tall = random.uniform(0.3, 0.55)*hair_up
        block((0.25*U, 0.5*U, tall*U), hm, (x*U, 0.05*U, (0.92 + (tall - tall/hair_up)/2)*U), h)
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
    return bg, l
SKY, SUN = sky_and_lights()

# name -> (sky colour, sky strength, sun strength, sun colour)
LIGHTS = {"day": ((0.24, 0.5, 0.9), 0.9, 3.4, (1, 0.93, 0.8)),
          "blackout": ((0.05, 0.07, 0.2), 1.0, 1.9, (0.55, 0.68, 1)),
          "overload": ((0.13, 0.04, 0.3), 1.0, 2.0, (1, 0.85, 0.7)),
          "sunset": ((0.95, 0.42, 0.24), 0.8, 2.6, (1, 0.8, 0.6))}

def light(name):
    sky, strength, sun, colour = LIGHTS[name]
    SKY.inputs["Color"].default_value = sky + (1,); SKY.inputs["Strength"].default_value = strength
    SUN.energy = sun; SUN.color = colour
cam = bpy.data.cameras.new("c"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
c = link(bpy.data.objects.new("c", cam)); scene.camera = c
r = scene.render
def use_gpu():
    """Render on the graphics card when there is one."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        found = [d for d in prefs.devices if d.type == kind]
        for d in prefs.devices:
            d.use = d.type == kind
        if found:
            scene.cycles.device = "GPU"
            return

r.engine = "CYCLES"; use_gpu(); r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 100
scene.cycles.samples = 10; scene.cycles.use_denoising = True; scene.cycles.denoising_use_gpu = scene.cycles.device == "GPU"; scene.cycles.max_bounces = 3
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

# ---------------------------------------------------------------- story shots (walking, disaster, aftermath)
def jogger(loc, rz=0, **k):
    return r6(loc, rz, "2f7de1", "1d2433", "b5532a", **k)
def granny(loc, rz=0, **k):
    return r6(loc, rz, "d67bb0", "6b5a86", "e4e4ea", mood="smug", **k)
def worker(loc, rz=0, **k):
    return r6(loc, rz, "2f9e6b", "3a3f4a", "24190f", **k)

STREET = -8.0      # a stretch of road away from the parked cars
def crosswalk(x):
    for i in range(6):
        box((0.42, 3.0, 0.012), mat("e9e9e4", 0.8), (x - 2.1 + i*0.84, -0.4, 0.008), bevel=0)

def pigeon(loc):
    g = empty(loc, -25)
    block((0.16, 0.24, 0.14), mat("8f96a3", 0.8), (0, 0, 0.1), g); block((0.1, 0.1, 0.12), mat("5f7f86", 0.7), (0, -0.12, 0.22), g)
    block((0.04, 0.07, 0.03), mat("e79a2c", 0.6), (0, -0.19, 0.22), g, bevel=0); block((0.12, 0.16, 0.04), mat("6d7480", 0.8), (0, 0.17, 0.12), g)

def cable(a, b, sag=0.5, colour="15161a"):
    a, b = Vector(a), Vector(b); pts = []
    for i in range(13):
        t = i/12; p = a.lerp(b, t); p.z = max(0.04, p.z - sag*4*t*(1 - t)); pts.append(p)
    for p, q in zip(pts, pts[1:]):
        rod(p, q, 0.028, mat(colour, 0.5), n=10)

def bolt(a, b, seed, n=6, r=0.022):
    rnd = random.Random(seed); a, b = Vector(a), Vector(b)
    pts = [a] + [a.lerp(b, i/n) + Vector((rnd.uniform(-.16, .16), rnd.uniform(-.1, .1), rnd.uniform(-.16, .16))) for i in range(1, n)] + [b]
    for p, q in zip(pts, pts[1:]):
        rod(p, q, r, mat("fff06a", 0.4, emit=2.2), n=8)

def stride(t, steps, angle=34):
    a = angle*math.sin(2*math.pi*steps*t)
    return {"legs": (a, -a), "swing": (-a, a)}

def over(x, y, width=0.76):       # a sign carried above someone's head
    return (width, (x, y, 2.26), 0.12)

CROWD = 48         # frames in the walking shot; make.py spreads them over the spoken line
def crowd(t):
    hx, hy, gx, gy = STREET - 0.72, -1.4 - 0.5*t, STREET + 0.14, 1.3 - 1.1*t
    cx, cy = STREET + 1.02, 7.0 - 7.9*t
    def people():
        crosswalk(STREET)
        hero((hx, hy, 0), 4, arms=(6, 6), mouth="closed", **stride(t, 1.5, 16))
        granny((gx, gy, 0), 0, arms=(6, 6), **stride(t, 3, 26))
        chad((cx, cy, 0), 0, arms=(4, 4), **stride(t, 6, 52))
    return (people, [over(hx, hy), over(gx, gy), over(cx, cy)], ((STREET, -7.1 - 0.3*t, 1.75), (STREET + 0.03, 0.5, 1.45), 42), "day")
for i in range(CROWD):
    SHOTS[f"crowd_{i:02d}"] = crowd(i/(CROWD - 1))

def frozen_jogger():
    crosswalk(STREET); jogger((STREET, -1.2, 0), -14, arms=(10, 10), legs=(62, -12), swing=(-60, 62)); pigeon((STREET - 0.02, -1.24, 1.68))
SHOTS["jogger_closed"] = (frozen_jogger, [(1.15, (STREET - 0.1, 0.9, 2.75), 1.2)], ((STREET + 0.35, -5.4, 1.45), (STREET, 0.0, 1.45), 50), "day")

for m in MOUTHS:
    def overload(m=m):
        hero((-0.2, -1.9, 0.5), 4, arms=(128, 128), splay=24, hair_up=2.7, mouth=m)
        for j, (a, b) in enumerate([((-0.75, -1.9, 2.1), (-1.5, -1.2, 3.0)), ((0.35, -1.9, 2.1), (1.25, -1.2, 2.9)), ((-0.5, -1.9, 0.7), (-1.5, -1.5, 0.05)),
                                    ((0.15, -1.9, 0.7), (1.2, -1.5, 0.05)), ((-0.6, -2.0, 1.5), (-1.45, -1.8, 1.55)), ((0.25, -2.0, 1.5), (1.15, -1.8, 1.35))]):
            bolt(a, b, j + (50 if m == "open" else 0))
    SHOTS[f"overload_{m}"] = (overload, [(1.6, (-0.1, 0.6, 3.95), 1.6)], ((0.1, -6.3, 1.35), (-0.1, 0.0, 2.05), 41), "overload")

    def plugged(m=m):
        hero((-0.3, -1.9, 0), 2, arms=(38, 38), hair_up=1.9, mouth=m)
        chad((0.86, -1.45, 0), -22, arms=(12, 14)); granny((-1.3, -0.7, 0), 20, arms=(10, 12)); worker((1.5, 0.3, 0), -26, arms=(12, 12))
        cable((-0.02, -2.06, 1.0), (0.6, -1.66, 0.95), 0.42, "d3142d"); cable((-0.58, -2.06, 1.0), (-1.1, -0.85, 0.9), 0.4, "2f7de1")
        cable((0.0, -1.9, 0.82), (1.3, 0.12, 0.85), 0.45, "46c42a")
    SHOTS[f"plugged_{m}"] = (plugged, [(1.35, (-0.35, 0.7, 2.75), 0.9)], ((0.1, -6.6, 1.75), (-0.02, 0.0, 1.5), 43), "sunset")

def flamingo():
    chad((STREET - 0.05, -1.7, 0), -58, arms=(78, 78), legs=(0, -84), look=40)
    jogger((STREET - 1.35, 0.9, 0), 24, arms=(8, 8), legs=(48, -20), swing=(-48, 48)); granny((STREET + 1.5, 1.3, 0), -18, arms=(150, 12), legs=(-28, 26))
    worker((STREET - 0.35, 3.2, 0), 8, arms=(30, 110), legs=(34, -20))
SHOTS["flamingo_closed"] = (flamingo, [(1.15, (STREET + 0.05, 0.4, 2.7), 1.1)], ((STREET - 0.1, -6.0, 1.45), (STREET, 0.0, 1.45), 48), "blackout")

def family(o):
    for ch in o.children: yield from family(ch)
    yield o

OUT.mkdir(exist_ok=True)
meta = {}
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
for name, (people, tags, camera, *mood) in SHOTS.items():
    light(mood[0] if mood else "day")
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
    wanted = only is None or name in only or name.rsplit("_", 1)[0] in only
    if wanted and ("--force" in sys.argv or not Path(r.filepath).exists()):
        bpy.ops.render.render(write_still=True)
    for o in [o for o in scene.collection.objects if o not in before and o.parent is None]:
        for x in list(family(o)): bpy.data.objects.remove(x)
(OUT / "shots.json").write_text(json.dumps(meta, indent=1))
print("DONE", len(meta))
