"""Render sky-high establishing & top-down map shots of the whole Pokhara valley.

Usage (from repo root in WSL):
    blender -b --factory-startup --python-exit-code 1 --python pokhara/tools/render_valley_sky.py -- \
        --out pokhara/pics [--res 1280x720] [--samples 8] [--look dusk]
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (
    ROOT,
    os.path.join(ROOT, "bounce", "render"),
    os.path.join(ROOT, "bounce", "render", "setlib"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import sets  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


out_dir = opt("--out", os.path.join(ROOT, "pokhara", "pics"))
if not os.path.isabs(out_dir):
    out_dir = os.path.join(ROOT, out_dir)
res_str = opt("--res", "1280x720")
res_x, res_y = (int(v) for v in res_str.lower().split("x"))
samples = int(opt("--samples", 8))
look_name = opt("--look", "dusk")

os.makedirs(out_dir, exist_ok=True)

LOOK = dict(sets.apply_tod_style(sets.look_for("pokhara", look_name), tod=None, style="cinematic_real"))
# Disable near-shore haze so the 2 km valley stays readable from sky altitude.
LOOK["haze"] = None
sets.EMIT_GAIN = float(LOOK.get("emit_gain", 1.0))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
sets.build("pokhara", scene, LOOK)
sets.finish(LOOK)

cam = bpy.data.objects.new("sky_cam", bpy.data.cameras.new("sky_cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "HORIZONTAL"
cam.data.sensor_width = 36.0
cam.data.clip_start = 1.0
cam.data.clip_end = 20000.0

r = scene.render
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
r.engine = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines), r.engine)
scene.eevee.taa_render_samples = samples
r.resolution_x, r.resolution_y = res_x, res_y
r.resolution_percentage = 100
r.use_motion_blur = False
r.film_transparent = False
r.image_settings.file_format = "PNG"

try:
    scene.view_settings.view_transform = LOOK.get("view", "Standard")
except Exception:
    scene.view_settings.view_transform = "Standard"
try:
    scene.view_settings.look = LOOK.get("agx_look", "None") if scene.view_settings.view_transform == "AgX" else "None"
except Exception:
    scene.view_settings.look = "None"
scene.view_settings.exposure = (
    float(LOOK.get("exposure", 0.0))
    if scene.view_settings.view_transform != "Standard"
    else 0.0
)

SHOTS = (
    (
        "pokhara_valley_sky_hero.png",
        (320.0, 1140.0, 620.0),
        (260.0, -140.0, 110.0),
        17.0,
        None,
    ),
    (
        "pokhara_valley_sky_topdown.png",
        (320.0, 10.0, 1680.0),
        (320.0, 10.0, 0.0),
        22.0,
        (0.0, 0.0, 0.0),  # +X east right, +Y inland/north up
    ),
)

for idx, (fname, eye, look, lens_mm, fixed_rot) in enumerate(SHOTS, 1):
    t0 = time.time()
    cam.location = eye
    cam.data.lens = lens_mm
    if fixed_rot is not None:
        cam.rotation_euler = fixed_rot
    else:
        cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    r.filepath = os.path.join(out_dir, fname)
    bpy.ops.render.render(write_still=True)
    print(f"[{idx}/{len(SHOTS)}] {time.time() - t0:.1f}s -> {r.filepath}", flush=True)
