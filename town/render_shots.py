"""One-time render of the shot library.  Only needed to add or change a SHOT, never per episode.

    pip install bpy        (Blender as a Python module)
    python town/render_shots.py [--force] [--only crowd,plugged]
    python town/render_shots.py --loops [--only calm,win]      (moving versions, town/loops/<name>.mkv)
    python town/render_shots.py --clips [--only race]          (people travelling: crowd, race, balloon)

Writes town/shots/<name>.jpg and town/shots/shots.json (where each price tag sits on screen).
Tags are rendered blank; make.py draws the text and colour per episode.
"""
import bpy, json, math, random, sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
import os
HD = "_hd" if os.environ.get("TOWN_LOOK", "2") == "2" else ""
OUT = Path(__file__).resolve().parent / f"shots{HD}"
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

RIGS = []          # the joints of every character in the current shot, in the order they were made

def r6(loc, rz, shirt, pants, hair, mood="shock", arms=(0, 0), look=0, shades=False, mouth=None, fry=False,
       legs=(0, 0), swing=(0, 0), splay=0, hair_up=1.0,
       wheels=None, puff=1.0, head=1.0):
    """R6 proportions: head 1.25, torso 2x2x1, limbs 1x2x1 studs. arms = raise angle per side,
    swing / legs = forward angle per arm / leg, splay = legs apart, hair_up stretches the hair,
    wheels = wheels for feet, turned by this angle, puff = blown-up body, head = head size."""
    g = empty(loc, rz)
    rig = {"root": g, "arms": [], "legs": [], "held": None}; RIGS.append(rig)
    skin, sh, pn = mat("f2c14e", 0.75), mat(shirt, 0.8), mat(pants, 0.8)
    ink, white, hm = mat("141414", 0.5), mat("ffffff", 0.5), mat(hair, 0.8)
    for s, a, sw, lg in zip((-1, 1), arms, swing, legs):
        hip = empty((s*U/2, 0, 2*U), 0, g); hip.rotation_euler = (math.radians(-lg), math.radians(-s*splay), 0)
        rig["legs"].append(hip)
        if wheels is None:
            block((U, U, 2*U), pn, (0, 0, -U), hip)
        else:
            block((U*0.8, U*0.8, 1.1*U), pn, (0, 0, -0.55*U), hip)
            axle = empty((0, 0, -1.4*U), 0, hip); axle.rotation_euler.x = math.radians(wheels)
            rod((-0.42*U, 0, 0), (0.42*U, 0, 0), 0.82*U, mat("16171a", 0.8), axle)
            for side in (-1, 1):
                rod((side*0.4*U, 0, 0), (side*0.47*U, 0, 0), 0.55*U, mat("ffcf33", 0.5), axle)
                block((0.04*U, 1.0*U, 0.2*U), mat("d3142d", 0.5), (side*0.49*U, 0, 0), axle, bevel=0)
        pivot = empty((s*1.5*U, 0, 3.75*U), 0, g); pivot.rotation_euler = (math.radians(-sw), math.radians(-s*a), 0)
        rig["arms"].append(pivot)
        block((U, U, 2*U), sh, (0, 0, -0.75*U), pivot)
        block((U*1.01, U*1.01, U*0.5), skin, (0, 0, -1.55*U), pivot)
    block((2*U*puff, U*(2.2*puff - 1.2), 2*U*(0.6 + 0.4*puff)), sh, (0, 0, 3*U), g, bevel=0.012 if puff == 1 else 0.16)
    if fry:  # held in the raised right hand, kept upright
        a = math.radians(arms[1]); hx, hz = 1.5*U + 1.75*U*math.sin(a), 3.75*U - 1.75*U*math.cos(a)
        rig["held"] = block((0.34*U, 0.34*U, 1.9*U), mat("ffc531", 0.6), (hx, -0.65*U, hz + 0.5*U), g, rot=(0, math.radians(12), 0), bevel=0.02)
    h = empty((0, 0, (4.0 + 0.65*head)*U), look, g, scale=head); rig["head"] = h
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

import os
DETAILED = os.environ.get("TOWN_LOOK", "2") == "2"      # the textured look
if DETAILED: exec(compile((Path(__file__).resolve().parent / "look" / "look.py").read_text(encoding="utf-8"), "look.py", "exec"))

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
          "night": ((0.03, 0.05, 0.17), 0.9, 0.35, (0.55, 0.66, 1)),
          "indoor": ((0.72, 0.8, 0.95), 0.75, 2.4, (1, 0.95, 0.88)),
          "sunset": ((0.95, 0.42, 0.24), 0.8, 2.6, (1, 0.8, 0.6))}

if DETAILED:
    LIGHTS["day"] = ((0.42, 0.62, 1.0), 0.95, 5.2, (1, 0.93, 0.8)); LIGHTS["indoor"] = ((0.8, 0.86, 1.0), 0.95, 3.0, (1, 0.95, 0.88))
    GRAD, CLOUDS = cloudy(SKY)

def light(name):
    sky, strength, sun, colour = LIGHTS[name]
    if DETAILED:
        low, high, cloud = SKIES[name]; GRAD[0].color, GRAD[1].color = rgb(low), rgb(high); CLOUDS.inputs[7].default_value = rgb(cloud)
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
scene.cycles.samples = int(os.environ.get("TOWN_SAMPLES", 12)) if DETAILED else 10; scene.cycles.use_denoising = True; scene.cycles.denoising_use_gpu = scene.cycles.device == "GPU"; scene.cycles.max_bounces = 3
if DETAILED and os.environ.get("TOWN_ENGINE", "eevee") == "eevee":      # 3 to 4 times faster than Cycles and looks the same here
    r.engine = "BLENDER_EEVEE"; e = scene.eevee
    e.taa_render_samples = 16; e.use_shadows = True; e.shadow_ray_count = 2; e.shadow_step_count = 8
    e.use_raytracing = True; e.ray_tracing_method = "SCREEN"
    e.use_fast_gi = True; e.fast_gi_method = "GLOBAL_ILLUMINATION"; e.fast_gi_ray_count = 3; e.fast_gi_step_count = 8; e.fast_gi_distance = 6.0
scene.view_settings.view_transform = "Standard"; scene.view_settings.exposure = -0.1
r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92

def aim(pos, target, lens):
    c.location = pos; cam.lens = lens
    c.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- tags (blank) and shots
def tag(width, loc, post):
    """A blank floating sign. Returns its corner points for projection."""
    if post is None:                    # nothing to build: the text goes straight on a board or a poster
        return [Vector(loc) + Vector((sx*width/2, 0, sz*width*0.23)) for sx in (-1, 1) for sz in (-1, 1)]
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
        [(1.0, (-0.4,-0.4,2.55), 0.9)], ((0.06,-5.9,1.7), (-0.03,-2.0,1.55), 45))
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

PIGEONS = {}
def pigeon(loc, rz=-25, scale=1):
    g = empty(loc, rz, scale=scale); PIGEONS[g] = (g.location.copy(), g.rotation_euler.copy(), scale)
    block((0.16, 0.24, 0.14), mat("8f96a3", 0.8), (0, 0, 0.1), g); block((0.1, 0.1, 0.12), mat("5f7f86", 0.7), (0, -0.12, 0.22), g)
    block((0.04, 0.07, 0.03), mat("e79a2c", 0.6), (0, -0.19, 0.22), g, bevel=0); block((0.12, 0.16, 0.04), mat("6d7480", 0.8), (0, 0.17, 0.12), g)
    for s in (-1, 1):
        block((0.024, 0.004, 0.03), mat("141414", 0.5), (s*0.034, -0.172, 0.245), g, bevel=0)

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

CROWD = 90         # frames in the walking shot; make.py spreads them over the spoken line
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

# ---------------------------------------------------------------- wacky endings: something happens to the whole town
FINALE = 90        # frames per moving ending
HILL = 17          # degrees
def downhill(y):   # height of the hill at y; it runs down towards the camera
    return max(0.0, (y + 3.0)*math.tan(math.radians(HILL)))

def race(t):
    lanes = [("hero", STREET - 0.56, 2.6 - 4.4*t, -34), ("granny", STREET + 0.24, 7.0 - 8.4*t, -30), ("chad", STREET + 1.12, 3.8 - 4.6*t, -38)]
    def people():
        slab = 24
        for size, m, lift in (((7.4, slab, 0.3), mat("63b043", 0.95), -0.19), ((4.6, slab, 0.3), noisy("55565a", "6a6a6d", 38, 0.93, bump=0.4), -0.15)):
            mid = slab/2*math.cos(math.radians(HILL)) - 3.0
            box(size, m, (STREET, mid, downhill(mid) + lift), bevel=0, rot=(HILL, 0, 0))
        for i in range(12):
            y = -2.2 + i*1.9
            box((0.12, 1.0, 0.012), mat("e8b93c", 0.8), (STREET - 0.33, y, downhill(y) + 0.012), bevel=0, rot=(HILL, 0, 0))
        spin = {"wheels": -1500*t}
        wob = 9*math.sin(t*24)
        for o, (_, x, y, turn), tilt in zip((hero, granny, chad), lanes, (wob, 0, -wob)):
            k = {"arms": (150 + wob, 150 - wob), "mouth": "open", "hair_up": 1.8} if o is hero else {"arms": (12, 12), "swing": (-55, -55)} if o is granny else {"arms": (95 - wob, 95 + wob)}
            g = o((x, y, downhill(y)), 0, **k, **spin); g.rotation_euler = (math.radians(HILL if y > -3 else 0), math.radians(tilt), math.radians(turn))
        y = 9.5 - 5.5*t
        g = jogger((STREET - 1.3, y, downhill(y)), 0, arms=(120, 120), **spin); g.rotation_euler.x = math.radians(HILL)
        pigeon((STREET - 1.3, y + 0.5, downhill(y) + 1.62))
    tags = [(0.74, (x, y, downhill(y) + (2.3 if who != "granny" else 2.62)), 0.12) for who, x, y, _ in lanes]
    return (people, tags, ((STREET, -7.0, 1.25), (STREET + 0.08, 0.5, 1.75), 42), "day")

def balloon(t):
    up = lambda start, speed: max(0.0, start + speed*t)
    def people():
        for o, x, y, z, k in ((hero, STREET - 0.1, -1.4, up(-0.15, 1.35), {"mouth": "open"}), (chad, STREET + 1.35, 0.6, up(-0.5, 2.6), {}),
                              (granny, STREET - 1.5, 0.9, up(-0.2, 3.1), {}), (jogger, STREET + 0.75, 3.2, up(0.2, 3.6), {}), (worker, STREET - 1.0, 4.4, up(0.6, 3.2), {})):
            sway = 9*math.sin(t*7 + x*2)
            g = o((x, y, z), 0, arms=(82 + sway, 82 - sway), splay=20, puff=1.0 + 0.95*min(1, t*4), **k); g.rotation_euler.y = math.radians(sway)
    return (people, [(1.0, (STREET - 0.1, -1.0, up(-0.15, 1.35) + 2.45), 0.15)], ((STREET, -6.9, 1.1), (STREET, 0.0, 1.55 + 0.75*t), 42), "day")

for i in range(FINALE):
    SHOTS[f"race_{i:02d}"] = race(i/(FINALE - 1))
    SHOTS[f"balloon_{i:02d}"] = balloon(i/(FINALE - 1))
for m in MOUTHS:
    def giant(m=m):
        pigeon((STREET + 0.9, 7.4, 0.0), -12, scale=17)
        hero((STREET - 0.75, -2.2, 0), 14, arms=(150, 150), legs=(38, -30), mouth=m)
        chad((STREET + 0.85, -1.0, 0), -14, arms=(160, 160), legs=(-34, 36)); granny((STREET - 0.05, 0.6, 0), 0, arms=(150, 150), legs=(30, -34))
    SHOTS[f"giant_{m}"] = (giant, [(1.9, (STREET + 0.45, 3.0, 5.0), 0.2)], ((STREET, -8.2, 1.1), (STREET + 0.1, 0.0, 2.35), 36), "day")
    def heads(m=m):
        hero((STREET - 0.72, -1.9, 0), 6, arms=(35, 35), head=1.95, mouth=m)
        granny((STREET + 0.35, 0.9, 0), 0, arms=(12, 12), head=2.1); chad((STREET + 1.05, -1.2, 0), -10, arms=(14, 14), head=1.8)
    SHOTS[f"heads_{m}"] = (heads, [(0.95, (STREET - 0.72, -1.7, 2.75), 0.1), (0.95, (STREET + 0.35, 1.1, 3.3), 0.1), (0.95, (STREET + 1.12, -1.0, 2.62), 0.1)],
                           ((STREET + 0.1, -7.4, 1.8), (STREET + 0.1, 0.5, 1.6), 41), "day")

exec(compile((Path(__file__).resolve().parent / "places.py").read_text(encoding="utf-8"), "places.py", "exec"))
TICKS = []         # a shot adds functions f(t), t from 0 to 1, for things that move by themselves (clock hands); f(0) and f(1) must match
if DETAILED:
    for extra in ("angles.py", "objects.py", "actions.py", "actions2.py", "actions3.py", "worlds.py", "worlds2.py"):
        extra = Path(__file__).resolve().parent / extra
        if extra.exists(): exec(compile(extra.read_text(encoding="utf-8"), extra.name, "exec"))

def family(o):
    for ch in o.children: yield from family(ch)
    yield o

# ---------------------------------------------------------------- loops: every pose, moving
LOOP = int(os.environ.get("TOWN_LOOP", 60))          # frames; two seconds, and every motion below repeats exactly, so it never jumps
ONE_SET = {"aerial"}               # only the camera moves, so the set is built once
MOVING = ("crowd", "race", "balloon", "aerial")      # people or camera travel, so --clips films them
FROZEN = {"jogger", "flamingo"}    # frozen is the joke: only small things move

def move(rig, body=(0, 0, 0), bob=0.0, head=(0, 0, 0), left=(0, 0), right=(0, 0), legs=(0, 0)):
    """Add to the pose the shot was built with. Degrees; arms are (forward, out to the side)."""
    if "rest" not in rig:
        rig["rest"] = {id(o): (o.location.copy(), o.rotation_euler.copy()) for o in [rig["root"], rig["head"], *rig["arms"], *rig["legs"]]}
        if rig["held"]:                        # the banana follows the hand
            bpy.context.view_layer.update()
            o, hand = rig["held"], rig["arms"][1]
            keep = hand.matrix_world.inverted() @ rig["root"].matrix_world
            o.parent = hand; o.matrix_parent_inverse = keep     # in this order: setting the parent resets the offset
    def turn(o, x=0, y=0, z=0, lift=0):
        loc, rot = rig["rest"][id(o)]
        o.location = loc + Vector((0, 0, lift)); o.rotation_euler = (rot.x + math.radians(x), rot.y + math.radians(y), rot.z + math.radians(z))
    turn(rig["root"], *body, lift=bob); turn(rig["head"], *head)
    for o, (fwd, out), side in zip(rig["arms"], (left, right), (-1, 1)): turn(o, x=-fwd, y=-side*out)
    for o, fwd in zip(rig["legs"], legs): turn(o, x=-fwd)

def act(shot, t):
    """Pose everyone for one moment of the loop. t runs 0..1; every wave completes whole turns."""
    w = lambda turns, late=0.0: math.sin(2*math.pi*(turns*t - late))
    up = lambda turns, late=0.0: abs(math.sin(math.pi*(turns*t - late)))**1.5       # bounce
    idle = lambda r, late, big=1.0: move(r, bob=0.008*w(1, late), body=(0, 1.2*big*w(1, late), 0), head=(2.5*big*w(1, late + .15), 0, 5*big*w(1, late + .1)),
                                         left=(5*big*w(1, late + .2), 3*w(1, late)), right=(-5*big*w(1, late + .25), 3*w(1, late + .1)))
    R = RIGS
    if shot == "wide":
        move(R[0], bob=0.008*w(1), body=(0, 1.5*w(1), 0), head=(3*w(2), 0, 9*w(1)), left=(6*w(1, .1), 5*w(1)), right=(8*w(2), 12*w(2, .1)))
        idle(R[1], .3, 1.3); move(R[2], bob=0.008*w(1, .5), head=(0, 5*w(1), 6*w(1, .2)), left=(4*w(1), 2*w(1)), right=(6*w(2), 13*w(2)))
    elif shot == "shock":
        move(R[0], bob=0.004*w(8), body=(0, 0.7*w(6), 0), head=(2*w(4), 2*w(3), 9*w(2)), left=(7*w(3), 6*w(2)), right=(9*w(3, .1), 9*w(2, .2)))
    elif shot == "fry":
        move(R[0], bob=0.012*up(4), body=(0, 1.6*w(1), 0), head=(3*w(2), 4*w(1), 8*w(1, .1)), left=(9*w(1), 6*w(1, .2)), right=(7*w(2), 11*w(2, .1)))
    elif shot == "calm":
        shrug = up(1)
        move(R[0], bob=0.015*shrug, body=(0, 1.2*w(1), 0), head=(-3*shrug, 5*w(1), 12*w(1, .1)), left=(16*shrug, 14*shrug), right=(16*shrug, 14*shrug))
    elif shot == "win":
        jump = up(4)
        move(R[0], bob=0.13*jump, body=(0, 2.5*w(2), 0), head=(-6*jump, 0, 7*w(1)), left=(0, 13*w(4)), right=(0, 13*w(4)), legs=(9*jump, -9*jump))
    elif shot == "rivals":
        move(R[0], bob=0.008*w(1), head=(5*w(2), 3*w(1), 5*w(1)), left=(5*w(1), 2*w(1)), right=(4*w(2), 9*w(2)))
        move(R[1], bob=0.008*w(1, .4), body=(0, 1.2*w(2), 0), head=(6*w(4), 0, 6*w(1, .2)), left=(5*w(4), 10*w(2, .1)), right=(6*w(1), 2*w(1)))
    elif shot == "overload":
        move(R[0], bob=0.07*w(1), body=(2*w(9), 3*w(7), 5*w(1)), head=(4*w(8), 5*w(5), 6*w(3)), left=(12*w(6), 12*w(5)), right=(12*w(6, .3), 12*w(5, .2)), legs=(13*w(3), -13*w(3)))
    elif shot == "plugged":                    # bodies stay put, because the cables are attached to them
        move(R[0], head=(7*up(1), 6*w(1), 9*w(1, .2)), left=(6*w(1), 5*w(1)), right=(-6*w(1), 5*w(1, .2)))
        for k, r in enumerate(R[1:]): move(r, head=(7*up(2, k*.2), 0, 7*w(1, k*.3)), left=(5*w(1, k*.2), 3*w(1)), right=(5*w(1, k*.4), 3*w(1)))
    elif shot == "flamingo":
        move(R[0], body=(0, 2.2*w(1), 0), head=(0, -1.5*w(1), 0), left=(0, 4*w(1)), right=(0, -4*w(1)))
    elif shot == "giant":
        for k, r in enumerate(R):
            s = w(4, k*.3)
            move(r, bob=0.05*up(8, k*.3), body=(0, 3*w(4, k*.3), 0), head=(4*w(4), 0, 9*w(2, k*.2)), left=(14*w(6, k*.1), 10*w(4)), right=(14*w(6, k*.2), 10*w(4, .4)),
                 legs=(44*s - (38, -34, 30)[k], -44*s - (-30, 36, -34)[k]))
    elif shot == "heads":
        for k, r in enumerate(R): move(r, body=(0, 2*w(1, k*.3), 0), head=(6*w(2, k*.2), 9*w(1, k*.3), 8*w(1, k*.3 + .2)), left=(6*w(1), 8*w(2, k*.2)), right=(6*w(1, .3), 8*w(2, k*.2 + .1)))
    elif shot == "party":
        for k, r in enumerate(R):
            j = up(4, (k*0.37) % 1)
            move(r, bob=0.13*j, body=(0, 2*w(2, k*.3), 0), head=(-5*j, 0, 6*w(1, k*.2)), left=(0, 12*w(4, k*.37)), right=(0, 12*w(4, k*.37)))
    elif shot not in FROZEN:                   # every other place: the first person made is not special, all of them breathe
        for k, r in enumerate(R): idle(r, (k*0.23) % 1, 1.4)
    for f in TICKS: f(t)
    for o, (loc, rot, scale) in PIGEONS.items():       # a bird is never still
        o.rotation_euler = (rot.x + math.radians(7*up(3)), rot.y, rot.z + math.radians(16*w(1)))
        o.location = loc + Vector((0, 0, 0.012*scale*up(6)))

def film(frames, out):
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", f"{frames}/%03d.jpg", *(["-vf", "eq=saturation=1.22:contrast=1.05"] if HD else []), "-c:v", "libx264", "-crf", "15",
                    "-preset", "slow", "-pix_fmt", "yuv420p", str(out)], check=True)
    print("LOOP", out.name, flush=True)

def clear(before):
    for o in [o for o in scene.collection.objects if o not in before and o.parent is None]:
        for x in list(family(o)): bpy.data.objects.remove(x)

# Whose head each sign floats over: the number of the person, in the order they were made, or "bird". None = a board or a
# banner that stays where the shot puts it. Shots that are not listed have boards only.
OVER = {"wide": (0, 1, 2), "crowd": (0, 1, 2), "race": (0, 1, 2), "heads": (0, 1, 2), "shop": (0, 1), "roof": (0, "bird"), "giant": ("bird",),
        "pigeonsays": ("bird",), "birdmayor": ("bird",), "cityhall": (None,), "party": (None,), "aerial": (None, None, None)}
OVER |= globals().get("ACTION_SIGNS", {})
OVER |= {k: (0,) for k in ("shock", "fry", "calm", "win", "longstreet", "rivals", "jogger", "overload", "flamingo", "plugged", "balloon", "bedroom", "forest",
                           "jail", "chadsays", "grannysays", "mayorsays", "nohat")}

def build_tags(shot, tags):
    """Signs drawn later get no 3D plate, so no stick and no shadow."""
    return [tag(w, at, None if DETAILED and shot in OVER else post) for w, at, post in tags]

def screen(points):
    uv = [world_to_camera_view(scene, c, p) for p in points]
    return [u.x*1080 for u in uv], [(1 - u.y)*1920 for u in uv]

def outline(top):
    """Every corner of a thing and what is attached to it, on the screen."""
    return screen([o.matrix_world @ Vector(k) for o in family(top) if o.type == "MESH" for k in o.bound_box])

def float_over(shot, rects):
    """Move each sign to just above its person's head (hair, hat and pigeon included), centred on it."""
    if not DETAILED or shot not in OVER: return rects
    out = []
    for who, (x0, y0, x1, y1) in zip(OVER[shot], rects):
        w, h = x1 - x0, y1 - y0
        if who is not None:
            if who == "bird": thing = list(PIGEONS)[-1]; xs, ys = outline(thing); mid = (min(xs) + max(xs))/2
            else:
                thing = RIGS[who]["head"]; xs, ys = outline(thing); mid = screen([thing.matrix_world.translation])[0][0]
                for b in PIGEONS:                    # a bird sitting on somebody's head
                    if (b.matrix_world.translation - thing.matrix_world.translation).length < 0.75: ys = ys + outline(b)[1]
            x0 = min(max(mid - w/2, 14), 1080 - 14 - w); y0 = max(min(ys) - h - 26, 44)
        for a in out:                                # two people close together: the second sign goes above the first
            if x0 < a[2] + 8 and x0 + w > a[0] - 8 and y0 < a[3] + 8 and y0 + h > a[1] - 8: y0 = a[1] - h - 12
        out.append([round(x0), round(y0), round(x0 + w), round(y0 + h)])
    return out

def sign_rects(corners):
    out = []
    for pts in corners:
        uv = [world_to_camera_view(scene, c, p) for p in pts]
        xs, ys = [u.x*1080 for u in uv], [(1-u.y)*1920 for u in uv]
        out.append([round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))])
    return out

def render_clips(only):
    import tempfile
    r.use_persistent_data = r.engine != "CYCLES"      # Cycles lost a material this way once (a black bell)
    path = OUT / "shots.json"
    for shot in MOVING:
        if only and shot not in only: continue
        names, rects = sorted(n for n in SHOTS if n.rsplit("_", 1)[0] == shot), {}
        with tempfile.TemporaryDirectory() as tmp:
            for i, name in enumerate(names):
                people, tags, camera, *mood = SHOTS[name]
                if i == 0 or shot not in ONE_SET:
                    before = set(scene.collection.objects)
                    RIGS.clear(); PIGEONS.clear(); light(mood[0]); random.seed(7); people(); corners = build_tags(shot, tags)
                aim(*camera); bpy.context.view_layer.update()
                rects[name] = float_over(shot, sign_rects(corners))
                r.filepath = f"{tmp}/{i:03d}.jpg"; bpy.ops.render.render(write_still=True)
                if i == len(names) - 1 or shot not in ONE_SET: clear(before)
            film(tmp, OUT.parent / f"loops{HD}" / f"{shot}.mkv")
        saved = {k: v for k, v in json.loads(path.read_text()).items() if k.rsplit("_", 1)[0] != shot}
        path.write_text(json.dumps(saved | rects, indent=1))

def render_loops(only):
    import tempfile
    folder = Path(os.environ.get("TOWN_LOOPS_TO") or OUT.parent / f"loops{HD}"); folder.mkdir(exist_ok=True)
    r.use_persistent_data = r.engine != "CYCLES"      # Cycles lost a material this way once (a black bell)
    for name, (people, tags, camera, *mood) in SHOTS.items():
        shot = name.rsplit("_", 1)[0]
        if shot in MOVING or name == "rivals_b" or (only and shot not in only and name not in only): continue
        out = folder / f"{'rivals_closed' if name == 'rivals_a' else name}.mkv"
        if out.exists() and "--force" not in sys.argv: continue
        before = set(scene.collection.objects)
        light(mood[0] if mood else "day"); random.seed(7); RIGS.clear(); PIGEONS.clear(); TICKS.clear()
        people(); corners = build_tags(shot, tags); aim(*camera); track = []
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(LOOP):
                act(shot, i/LOOP)
                if shot in OVER: bpy.context.view_layer.update(); track.append(float_over(shot, sign_rects(corners)))
                r.filepath = f"{tmp}/{i:03d}.jpg"; bpy.ops.render.render(write_still=True)
            film(tmp, out)
        if track: out.with_suffix(".json").write_text(json.dumps(track))        # where the signs are, frame by frame
        clear(before)

if DETAILED and os.environ.get("TOWN_SHADERS"): exec(compile((Path(__file__).resolve().parent / "look" / "shaders.py").read_text(encoding="utf-8"), "shaders.py", "exec"))

if "--loops" in sys.argv or "--clips" in sys.argv:
    (render_loops if "--loops" in sys.argv else render_clips)(sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None)
    sys.exit()

if "--draft" in sys.argv:                      # quick small pictures of new places, into output/draft
    r.resolution_percentage = int(os.environ.get("DRAFT_PCT", 34))
    for name in sys.argv[sys.argv.index("--draft") + 1].split(","):
        people, tags, camera, *mood = SHOTS[name]
        before = set(scene.collection.objects)
        light(mood[0] if mood else "day"); random.seed(7); RIGS.clear(); PIGEONS.clear(); TICKS.clear(); people(); corners = build_tags(name.rsplit("_", 1)[0], tags); aim(*camera); bpy.context.view_layer.update()
        (ROOT / "output" / "draft" / f"{name}.json").write_text(json.dumps(float_over(name.rsplit("_", 1)[0], sign_rects(corners))))
        r.filepath = str(ROOT / "output" / "draft" / f"{name}.jpg"); bpy.ops.render.render(write_still=True); clear(before)
    sys.exit()

OUT.mkdir(exist_ok=True)
meta = {}
known = json.loads((OUT / "shots.json").read_text()) if (OUT / "shots.json").exists() else {}
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
for name, (people, tags, camera, *mood) in SHOTS.items():
    if name.rsplit("_", 1)[0] in MOVING:      # filmed by --clips
        meta.update({name: known[name]} if name in known else {})
        continue
    wanted = only is None or name in only or name.rsplit("_", 1)[0] in only
    if not wanted and name in known:            # not asked for: keep its saved sign positions
        meta[name] = known[name]
        continue
    light(mood[0] if mood else "day")
    before = set(scene.collection.objects)
    RIGS.clear(); PIGEONS.clear(); TICKS.clear()
    random.seed(7)     # same hair in every pose, so only the intended thing changes
    people()
    corners = build_tags(name.rsplit("_", 1)[0], tags)
    aim(*camera)
    bpy.context.view_layer.update()
    meta[name] = float_over(name.rsplit("_", 1)[0], sign_rects(corners))
    r.filepath = str(OUT / f"{name}.jpg")
    if wanted and ("--force" in sys.argv or not Path(r.filepath).exists()):
        bpy.ops.render.render(write_still=True)
    for o in [o for o in scene.collection.objects if o not in before and o.parent is None]:
        for x in list(family(o)): bpy.data.objects.remove(x)
(OUT / "shots.json").write_text(json.dumps(meta, indent=1))
print("DONE", len(meta))
