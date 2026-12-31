"""Smoke test: the single `pokhara` set builds the town world + street district.
blender -b --factory-startup --python-exit-code 1 --python tests/test_pokhara.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib"))
import bpy, sets
from pokhara_parts import DISTRICT_OFFSET
bpy.ops.wm.read_factory_settings(use_empty=True)
LOOK = sets.apply_tod_style(sets.look_for("pokhara", "dusk"), tod=None, style="cinematic_real")
sets.build("pokhara", bpy.context.scene, LOOK)
obs = list(bpy.context.scene.objects)
names = [o.name for o in obs]
for prefix in ("town_ground", "town_road", "pct_road", "pct_people", "pct_veg", "pct_kit", "pct_ground"):
    assert any(n.startswith(prefix) for n in names), "missing " + prefix
root = bpy.data.objects.get("pct_district")
assert root is not None and tuple(round(v, 3) for v in root.location[:2]) == DISTRICT_OFFSET, "district not at offset"
assert any(o.parent is root for o in obs), "district objects not parented to pct_district"
meshes = [o for o in obs if o.type == "MESH"]
assert len(meshes) >= 300, "too few meshes: %d" % len(meshes)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
print("pokhara smoke OK: %d objects, %d meshes, %d materials, %d tris" % (
    len(obs), len(meshes), len(bpy.data.materials), tris))
