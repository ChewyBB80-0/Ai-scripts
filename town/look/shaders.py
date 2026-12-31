"""The "shader pack": soft shadows, light beams, a rim light, shinier surfaces, a blurred background and glow.
Loaded by render_shots.py last, only with TOWN_SHADERS=1. Nothing in a scene has to know about it: it hooks the camera call that every shot makes."""
RIM = bpy.data.lights.new("rim", "SUN"); RIM.angle = 0.2; RIM.specular_factor = 0.08; RIM_O = link(bpy.data.objects.new("rim", RIM)); RIM_O.rotation_euler = (math.radians(-58), math.radians(-24), 0)
SUN.angle = 0.11                                           # a bigger sun: shadows go soft further from what casts them
if r.engine == "BLENDER_EEVEE":
    e_ = scene.eevee; e_.taa_render_samples = 16; e_.shadow_ray_count = 2; e_.fast_gi_ray_count = 2; e_.fast_gi_distance = 10.0
    e_.ray_tracing_options.trace_max_roughness = 0.3
    for k, v in (("volumetric_tile_size", "4"), ("volumetric_samples", 48), ("volumetric_start", 0.5), ("volumetric_end", 34.0), ("use_volumetric_shadows", True), ("volumetric_shadow_samples", 16)):
        if hasattr(e_, k): setattr(e_, k, v)
# mood -> (rim strength, rim colour, haze, haze colour)
AIR = {"day": (3.0, (1, 0.93, 0.76), 0.0, (1, 1, 1)), "indoor": (2.6, (1, 0.82, 0.58), 0.0022, (1, 0.9, 0.74)), "dusk": (4.2, (1, 0.55, 0.32), 0.0016, (1, 0.66, 0.5)), "sunset": (4.2, (1, 0.55, 0.32), 0.0016, (1, 0.66, 0.5)),
       "hotel": (0.35, (0.6, 0.75, 1), 0.012, (1, 0.84, 0.62)), "planet": (3.4, (1, 0.6, 0.85), 0.0, (1, 1, 1)), "doom": (4.0, (1, 0.3, 0.18), 0.003, (1, 0.35, 0.3)), "space": (3.2, (0.7, 0.8, 1), 0.0, (1, 1, 1)),
       "night": (0.9, (0.55, 0.7, 1), 0.006, (0.6, 0.75, 1)), "blackout": (1.0, (0.55, 0.7, 1), 0.004, (0.6, 0.75, 1)), "overload": (2.4, (0.9, 0.5, 1), 0.004, (0.8, 0.6, 1))}
FOG = bpy.data.materials.new("fog"); FOG.use_nodes = True; _n = FOG.node_tree.nodes; _n.clear(); _o = _n.new("ShaderNodeOutputMaterial"); _v = _n.new("ShaderNodeVolumePrincipled"); FOG.node_tree.links.new(_v.outputs[0], _o.inputs["Volume"]); _v.inputs["Anisotropy"].default_value = 0.35
def sheen():
    """Plastic toys and polished floors: a thin clear coat on everything that is not cloth, grass or glowing."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name == "fog" or m.get("sheen"): continue
        b = m.node_tree.nodes.get("Principled BSDF"); m["sheen"] = 1
        if b and m.name.startswith("cloth"): b.inputs["Specular IOR Level"].default_value = 0.0
        if not b or b.inputs["Emission Strength"].default_value > 0.01 or m.name.startswith(("grass", "noise", "brick", "siding", "concrete", "tiles", "face_")): continue
        floor_ = m.name.startswith(("floor", "asphalt")); soft = m.name.startswith("cloth")
        b.inputs["Coat Weight"].default_value = 0.6 if floor_ else 0.0 if soft else 0.18; b.inputs["Coat Roughness"].default_value = 0.12 if floor_ else 0.4 if soft else 0.3
        if floor_ and not b.inputs["Roughness"].is_linked: b.inputs["Roughness"].default_value = 0.42
NOW = ["day"]; plain_light, plain_aim = light, aim
def light(name): NOW[0] = name; plain_light(name); SKY.inputs["Strength"].default_value *= 0.72; SUN.energy *= 1.16; s_, c_, _, _ = AIR.get(name, AIR["day"]); RIM.energy = s_; RIM.color = c_
def aim(pos, target, lens):
    plain_aim(pos, target, lens); sheen(); _, _, thick, tint = AIR.get(NOW[0], AIR["day"])
    if thick >= 0.003 and thick: box((60, 60, 16), FOG, (target[0], target[1] + 6, 7.0), bevel=0).visible_shadow = False; _v.inputs["Density"].default_value = thick; _v.inputs["Color"].default_value = tint + (1,)
    for l in bpy.data.lights:
        if l.type == "POINT": l.specular_factor = 0.15
    lamps = [l for l in bpy.data.lights if l.type == "POINT" and l.users]
    for l in lamps: l.use_shadow = len(lamps) < 7 or l.energy > 60          # a hallway full of lamps overflows the shadow memory, and shadows flicker
    bpy.context.view_layer.update(); p = Vector(pos); near = [(g["head"].matrix_world.translation - p).length for g in RIGS if g.get("head")]
    cam.dof.use_dof = True; cam.dof.focus_distance = min(near) - 0.15 if near else (Vector(target) - p).length; cam.dof.aperture_fstop = 1.1 if near and min(near) < 4.2 else 1.7

GRADER = os.environ.get("TOWN_PYTHON", "C:/Program Files/Python312/python.exe")      # needs opencv, which Blender's Python may not have
plain_film = film
def film(frames, out):
    import subprocess
    subprocess.run([GRADER, str(Path(__file__).resolve().parent / "look" / "grade.py"), str(frames)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", f"{frames}/%03d.jpg", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", str(out)], check=True); print("LOOP", out.name, flush=True)
