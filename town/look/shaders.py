"""TEST: cinematic look. Lights placed from the camera, real 3D eyes, hair strands, softer skin, film colours."""
TEST = os.environ.get("CINE", "side")
scene.view_settings.view_transform = os.environ.get("CINE_VIEW", "Khronos PBR Neutral")
for l_ in (os.environ.get("CINE_LOOK") or "AgX - Medium High Contrast",):
    if scene.view_settings.view_transform.startswith(("AgX", "ACES")) and (scene.view_settings.view_transform == "AgX"):
        try: scene.view_settings.look = l_; break
        except TypeError: pass
scene.view_settings.exposure = float(os.environ.get("CINE_EXP", 0.0))
if r.engine == "BLENDER_EEVEE":
    e_ = scene.eevee; e_.taa_render_samples = int(os.environ.get("CINE_SAMPLES", 32)); e_.shadow_ray_count = 3; e_.shadow_step_count = 10; e_.fast_gi_ray_count = 4; e_.fast_gi_distance = 12.0; e_.ray_tracing_options.trace_max_roughness = 0.5
    for k, v in (("volumetric_tile_size", "4"), ("volumetric_samples", 64), ("volumetric_start", 0.5), ("volumetric_end", 50.0), ("use_volumetric_shadows", True), ("volumetric_shadow_samples", 16)):
        if hasattr(e_, k): setattr(e_, k, v)
FOG = bpy.data.materials.new("fog"); FOG.use_nodes = True; _n = FOG.node_tree.nodes; _n.clear(); _o = _n.new("ShaderNodeOutputMaterial"); _v = _n.new("ShaderNodeVolumePrincipled"); FOG.node_tree.links.new(_v.outputs[0], _o.inputs["Volume"]); _v.inputs["Anisotropy"].default_value = 0.45

def cine_lamp(name, kind, size=1.0):
    d = bpy.data.lights.new(name, kind); o = link(bpy.data.objects.new(name, d))
    if kind == "AREA": d.shape = "DISK"; d.size = size
    d.energy = 0; return d, o
KEY, KEY_O = cine_lamp("key", "AREA", 1.6); RIM, RIM_O = cine_lamp("rim", "AREA", 1.0); FILL, FILL_O = cine_lamp("fill", "AREA", 3.0)
SUN.angle = 0.06
# mood -> sun colour, sun strength, where the sun is (degrees round from the camera, height), face light (watts, colour), rim (watts, colour), sky light (colour, strength), haze (amount, colour), sky picture
CINE = {"day":    ((1, 0.82, 0.58), 6.5, (118, 30), (70, (1, 0.90, 0.78)), (60, (1, 0.78, 0.5)), ((0.36, 0.56, 1.0), 0.75), (0.0016, (1, 0.9, 0.76)), ("a8ddff", "1672e0", "fff6e6")),
        "sunset": ((1, 0.58, 0.32), 6.5, (140, 14), (95, (1, 0.86, 0.74)), (120, (1, 0.5, 0.25)), ((0.46, 0.38, 0.95), 0.6), (0.005, (1, 0.55, 0.38)), ("ff9a4a", "b0508f", "ffc08a")),
        "night":  ((0.45, 0.62, 1), 1.6, (130, 38), (40, (1, 0.72, 0.44)), (70, (0.4, 0.62, 1)), ((0.14, 0.24, 0.62), 0.5), (0.006, (0.5, 0.66, 1)), ("2c4a92", "0a1238", "4560a0")),
        "indoor": ((1, 0.84, 0.62), 4.0, (118, 34), (60, (1, 0.88, 0.74)), (50, (1, 0.8, 0.56)), ((0.62, 0.74, 1.0), 0.55), (0.0, (1, 0.9, 0.76)), ("a8ddff", "1672e0", "fff6e6"))}
CINE["overload"] = ((0.85, 0.7, 1), 3.2, (118, 30), (85, (1, 0.9, 0.8)), (110, (0.75, 0.45, 1)), ((0.34, 0.22, 0.75), 0.8), (0.003, (0.7, 0.5, 1)), ("8a3ac0", "2a0f5e", "b06be0"))
CINE["blackout"] = ((0.5, 0.66, 1), 2.6, (130, 38), (85, (1, 0.8, 0.58)), (90, (0.4, 0.62, 1)), ((0.18, 0.3, 0.7), 0.75), (0.004, (0.5, 0.66, 1)), ("2c4a92", "0a1238", "4560a0"))
CAM = {}; NOW = ["day"]; plain_light, plain_aim = light, aim
def light(name): NOW[0] = name; plain_light(name)

def aim(pos, target, lens):
    plain_aim(pos, target, lens); mood = os.environ.get("CINE_MOOD") or NOW[0]
    inside = lambda p_: (lambda u: u.z > 0 and -0.05 < u.x < 1.05 and -0.05 < u.y < 1.05)(world_to_camera_view(scene, c, p_)); bpy.context.view_layer.update(); far_ = [(g["head"].matrix_world.translation - Vector(pos)).length for g in RIGS if g.get("head") and inside(g["head"].matrix_world.translation)]
    faces_seen = bool(far_) and min(far_) < max(3.0, 2.2*(Vector(target) - Vector(pos)).length)          # only passers-by far behind: the shot is about something else
    if faces_seen and len(RIGS) == 1 and RIGS[0]["root"].get("turnable") and abs(RIGS[0]["root"].rotation_euler.x) < 0.2 and max(abs(l_.rotation_euler.x) for l_ in RIGS[0]["legs"]) < 1.25 and "rest" not in RIGS[0]:                 # alone on screen: three-quarter view
        RIGS[0]["root"].rotation_euler.z += math.radians(WANT); RIGS[0]["head"].rotation_euler.z -= math.radians(WANT*0.45)
    sc, se, (turn, high), (ke, kc), (re_, rc), (wc, we), (thick, tint), (low, top, cloud) = CINE.get(mood, CINE["day"])
    bpy.context.view_layer.update(); P = Vector(pos); T = Vector(target)
    heads = sorted((g["head"].matrix_world.translation for g in RIGS if g.get("head") and inside(g["head"].matrix_world.translation)), key=lambda h: (h - P).length) if faces_seen else []
    focus = heads[0] if heads else T; back = P - focus; back.z = 0; back.normalize(); side = Vector((-back.y, back.x, 0))
    near = [h for h in heads if (h - P).length < (heads[0] - P).length + 1.6]; mid = sum(near, Vector())/len(near) if near else T; spread = max([(a - mid).length for a in near] or [0]); far = max(1.0, (focus - P).length/2.6)
    def at(o, place, look):
        o.location = place; o.rotation_euler = (place - look).to_track_quat("Z", "Y").to_euler()
    def sun_from(deg, up_):
        a, b = math.radians(deg), math.radians(up_); d = (back*math.cos(a) + side*math.sin(a))*math.cos(b) + Vector((0, 0, math.sin(b))); SUN_O.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sun_from(turn if TEST == "back" else 62, high if TEST == "back" else 36); SUN.energy, SUN.color = se, sc
    if TEST == "side": ke *= 0.25
    if RIGS and not faces_seen: sun_from(20, 52); ke *= 1.6          # a detail, not a face: light it from the front
    KEY.use_shadow = FILL.use_shadow = mood != "indoor"               # indoors a wall may stand between the lamp and the face
    if mood == "indoor": ke *= 1.5
    d_ = 1.9 + spread; s_ = d_*d_/3.6
    at(KEY_O, mid - side*d_*0.75 + back*d_*0.95 + Vector((0, 0, 0.75*d_*0.6)), mid); KEY.energy = ke*s_; KEY.color = kc; KEY.size = 1.5 + spread
    at(RIM_O, mid + side*d_*0.9 - back*d_*0.9 + Vector((0, 0, 0.9)), mid); RIM.energy = re_*s_; RIM.color = rc
    at(FILL_O, mid + side*d_*1.0 + back*d_*0.9 - Vector((0, 0, 0.3)), mid); FILL.energy = ke*0.22*s_; FILL.color = (0.62, 0.76, 1)
    for l_ in (KEY, FILL): l_.specular_factor = 0.5
    SKY.inputs["Color"].default_value = wc + (1,); SKY.inputs["Strength"].default_value = we
    GRAD[0].color, GRAD[1].color = rgb(low), rgb(top); CLOUDS.inputs[7].default_value = rgb(cloud)
    for o in [o for o in bpy.data.objects if o.get("haze")]: bpy.data.objects.remove(o)          # aim() runs every frame in a flyover: one haze, not ninety
    if thick: hz = box((90, 70, 18), FOG, (T.x, T.y + 20, 8.0), bevel=0); hz.visible_shadow = False; hz["haze"] = 1; _v.inputs["Density"].default_value = thick; _v.inputs["Color"].default_value = tint + (1,)
    bpy.context.view_layer.update(); n_ = (focus - P).length if faces_seen else (T - P).length
    cam.dof.use_dof = True; cam.dof.focus_distance = max(0.3, n_ - 0.16); cam.dof.aperture_fstop = 1.5 if n_ < 3.2 else 0.95 if n_ < 6 else 0.7
    cam.dof.aperture_blades = 7; CAM.update(at=c.location.copy(), rot=c.rotation_euler.copy())          # the drift in act() starts from here
SUN_O = next(o for o in bpy.data.objects if o.type == "LIGHT" and o.data == SUN)

# ------------------------------------------------ people
def strands(hexc):
    key = ("strands", hexc)
    if key in MATS: return MATS[key]
    m = mat(hexc, 0.6, name=f"hair{hexc}").copy(); N, L, b = nodes_of(m); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 0.25, 0.07); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 120; t.inputs["Detail"].default_value = 3; L.new(mp.outputs["Vector"], t.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); q = ramp.color_ramp.elements; q[0].position, q[1].position = 0.3, 0.72; q[0].color, q[1].color = rgb(shade(hexc, 0.93)), rgb(shade(hexc, 1.09)); L.new(t.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.16; bp.inputs["Distance"].default_value = 0.006; L.new(t.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    MATS[key] = m; return m
plain_cloth, plain_hair, plain_r6 = cloth, hair_for, r6; HAIR = [False]
def cloth(hexc, denim=False):
    if HAIR[0]: return strands(hexc)
    m = plain_cloth(hexc, denim); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Sheen Weight"].default_value = 0.35; b.inputs["Sheen Roughness"].default_value = 0.4; return m
def hair_for(h, hexc, style, up):
    HAIR[0] = True
    try:
        if style != "slick": plain_hair(h, hexc, style, up)
        else:                                       # swept back in thick soft waves instead of thin plates
            plain_hair(h, hexc, "bald_top", up) if False else None; m = strands(hexc if hexc != "151112" else "2a2024")
            block((1.33*U, 1.16*U, 0.42*U), m, (0, 0.1*U, 0.6*U), h, bevel=0.07); block((1.33*U, 0.34*U, 0.98*U), m, (0, 0.52*U, 0.2*U), h, bevel=0.06)
            for s in (-1, 1): block((0.13*U, 0.6*U, 0.5*U), m, (s*0.63*U, 0.18*U, 0.28*U), h, bevel=0.03)
            for k, (x, w, l, lift) in enumerate(((-0.47, 0.44, 1.2, 0), (0.47, 0.44, 1.2, 0), (-0.17, 0.46, 1.36, 0.1), (0.2, 0.46, 1.32, 0.07))):
                box((w*U, 0.52*U, l*U), m, (x*U, -0.02*U, (0.92 + lift)*U), h, 0.055, (-76, 0, x*-14), taper=(0.62, 0.5))
    finally: HAIR[0] = False
def skinned(m):
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.48; b.inputs["Subsurface Weight"].default_value = 0.18; b.inputs["Subsurface Radius"].default_value = (1, 0.35, 0.2); b.inputs["Subsurface Scale"].default_value = 0.03; return m

def r6(loc, rz, shirt, pants, hair, mood="shock", arms=(0, 0), look=0, shades=False, mouth=None, **k):
    g = plain_r6(loc, rz, shirt, pants, hair, mood=mood, arms=arms, look=look, shades=shades, mouth=mouth, **k); h = RIGS[-1]["head"]; feel = FACES.get(mood, "smug"); feel = "keen" if feel == "smug" and hair not in ("e4e4ea", "151112", "e7b842", "ff6fae", "8a5a34") else feel; old = None; skin = None
    for o in h.children:
        name = o.data.materials[0].name if o.type == "MESH" and o.data.materials else ""
        if name.startswith("face_"): old = o
        elif skin is None: skin = o.data.materials[0]
    skinned(skin)
    if old is None: return g
    old.data.materials[0] = decal(f"mouth_{'shades' if shades else feel}_{old.data.materials[0].name.split('.png')[0].rsplit('_', 1)[1]}.png")
    f = -0.6*U; brow = strands(shade(hair, 0.7)) if hair != "e4e4ea" else strands("b9b9c2")
    for s in (-1, 1):
        if not shades:
            x, z = s*0.225*U, 0.07*U
            if feel in ("sleep", "happy"):
                for q in range(9):
                    a = math.radians((200 if feel == "sleep" else 20) + q*17.5); a2 = math.radians((200 if feel == "sleep" else 20) + (q + 1)*17.5)
                    if q < 8: rod((x + 0.11*U*math.cos(a), f - 0.012, z + 0.07*U*math.sin(a)), (x + 0.11*U*math.cos(a2), f - 0.012, z + 0.07*U*math.sin(a2)), 0.0062, mat("2a1a18", 0.5), h, n=8)
            else:
                first = len(h.children); glass = mat("ffffff", 0.12, name="eyewhite"); iris = mat({"5a331b": "7a4420"}.get(hair, "4a6a8a"), 0.15, name="iris"+hair); lx = 0.012*U if feel == "smug" else 0
                ball(0.15*U, glass, (x, f + 0.02*U, z), h, (0.82, 0.42, 1.0), 4)
                ball(0.085*U, iris, (x + lx, f - 0.032*U, z - 0.004*U), h, (0.95, 0.3, 1.08), 4); ball(0.05*U, mat("0d0808", 0.08), (x + lx, f - 0.046*U, z - 0.004*U), h, (0.95, 0.3, 1.08), 3)
                ball(0.02*U, mat("ffffff", 0.2, emit=6), (x + lx - 0.03*U, f - 0.062*U, z + 0.038*U), h, (1, 0.5, 1.15), 2); ball(0.01*U, mat("ffffff", 0.2, emit=3), (x + lx + 0.028*U, f - 0.06*U, z - 0.034*U), h, (1, 0.5, 1), 2)
                lid = ball(0.162*U, skin, (x, f + 0.022*U, z), h, (0.84, 0.5, 1.0), 4); bm = bmesh.new(); bm.from_mesh(lid.data); cut = (0.25 if feel == "smug" else 0.62 if feel == "sad" else 0.8)*0.162*U; tilt = Vector((s*(-0.25 if feel == "smug" else 0.3 if feel in ("sad", "worried") else 0), 0, 1)).normalized()
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut), plane_no=tilt, clear_inner=True); bm.to_mesh(lid.data); bm.free(); sol = lid.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.004
                made = [o for o in h.children][first:]; rg = RIGS[-1]; rg.setdefault("eyes", []).extend(made); rg.setdefault("iris", []).extend((o, o.location.copy()) for o in made if o.data.materials[0].name.startswith(("iris", "0d0808")))
                full = ball(0.164*U, skin, (x, f + 0.022*U, z), h, (0.84, 0.5, 1.0), 4); full.hide_render = True; rg.setdefault("lids", []).append(full)
                for q in range(7):
                    a, a2 = (math.radians(200 + v*20) for v in (q, q + 1)); e = rod((x + 0.115*U*math.cos(a), f - 0.066*U, z + 0.05*U*math.sin(a)), (x + 0.115*U*math.cos(a2), f - 0.066*U, z + 0.05*U*math.sin(a2)), 0.0045, mat("3a201a", 0.5), h, n=8); e.hide_render = True; rg["lids"].append(e)
            tilt = {"worried": -14, "sad": -20, "smug": 12 if hair != "e4e4ea" else -5, "happy": -4, "sleep": -4}.get(feel, 0); up_ = {"worried": 0.33, "sad": 0.31, "smug": 0.235, "happy": 0.33}.get(feel, 0.28)
            box((0.27*U, 0.05*U, 0.062*U), brow, (x*1.04, f - 0.012*U, up_*U), h, 0.006, (0, s*-tilt if True else 0, 0))
    for s, pivot in zip((-1, 1), RIGS[-1]["arms"]): block((0.24*U, 0.3*U, 0.36*U), skin, (-s*0.46*U, -0.22*U, -1.6*U), pivot, rot=(0, s*14, 0), bevel=0.03)          # thumbs
    return g
GRADER = os.environ.get("TOWN_PYTHON", "C:/Program Files/Python312/python.exe")
def film(frames, out):
    import subprocess
    subprocess.run([GRADER, str(Path(__file__).resolve().parent / "look" / "grade.py"), str(frames)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", f"{frames}/%03d.jpg", "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", str(out)], check=True); print("LOOP", out.name, flush=True)
# three-quarter view: a block seen square-on has one flat face; turned, it has a light side and a dark side
WANT = float(os.environ.get("CINE_TURN", 24)); ROUND = float(os.environ.get("CINE_ROUND", 1.7)); turned_r6 = r6
def r6(loc, rz, *a, look=0, **k):
    g = turned_r6(loc, rz, *a, look=look, **k); g["turnable"] = abs(rz) < 30
    for o in family(g):
        if o.type != "MESH": continue
        for m_ in o.modifiers:
            if m_.type == "BEVEL" and m_.width >= 0.03: m_.width = min(m_.width*ROUND, min(d for d in o.dimensions if d > 0)*0.42); m_.segments = 6
    return g

for m_ in bpy.data.materials:                       # the road was nearly black and filled the lower half of the picture
    if m_.name.startswith("asphalt"):
        for n_ in m_.node_tree.nodes:
            if n_.type == "MIX": n_.inputs[7].default_value = (1.35, 1.28, 1.25, 1)

# ------------------------------------------------ life: blinks, small looks, and a camera that breathes
plain_act = act
def act(shot, t):
    plain_act(shot, t)
    w = lambda n, late=0: math.sin(2*math.pi*(n*t - late)); right = CAM["rot"].to_matrix() @ Vector((1, 0, 0)); ahead = CAM["rot"].to_matrix() @ Vector((0, 0, -1))
    signs = next((v[1] for k_, v in SHOTS.items() if k_.rsplit("_", 1)[0] == shot), [])
    if shot in OVER or not signs: c.location = CAM["at"] + right*0.055*w(1) + Vector((0, 0, 0.022*w(2, .1))) + ahead*0.09*(0.5 - 0.5*math.cos(2*math.pi*t))
    for k, g in enumerate(RIGS):
        shut = any(abs(((t - at_ + 0.5) % 1) - 0.5) < 0.034 for at_ in ((0.31 + 0.27*k) % 1,))
        for o in g.get("eyes", []): o.hide_render = shut
        for o in g.get("lids", []): o.hide_render = not shut
        dart = 0.0 if t < 0.45 or t > 0.9 else 1.0
        for o, rest in g.get("iris", []): o.location = rest + Vector((0.016*U*dart*(1 if k % 2 else -1), 0, 0))

if os.environ.get("TOWN_CAST"):                     # the new people, and the pictures they are in
    for extra in ("cast.py", "dotshots.py"): exec(compile((Path(__file__).resolve().parent / "look" / extra).read_text(encoding="utf-8"), extra, "exec"))
