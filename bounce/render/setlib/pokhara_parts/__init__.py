"""Lakeside shop-street district of the single `pokhara` set (split by review section).

Built as a parented district at DISTRICT_OFFSET so the town world and the
up-close street share one scene/set; the district skips its own sky/far-ground
because the town already provides the sky, lake and 3D Himalaya.
"""
import bpy
from mathutils import Matrix

import lifelib
from . import materials, ground, facades, silhouette, signage, props, vehicles, vegetation, people, lighting, motion, valley

# world position of the district (city local origin). Sits on land east of the town's houses.
DISTRICT_OFFSET = (270.0, 48.0)


def _kit(rng, lk):
    lit = lk.get("name") in ("dusk", "night")
    k = materials.make_kit(lit)
    k["lit"] = lit
    k["rng"] = rng
    k["lk"] = lk
    k["houses"] = []
    k["sign_slots"] = []
    k["district"] = True
    return k


def build(rng, lk):
    """Standalone street (archived pokhara_city behaviour); kept for reference/eval."""
    lifelib.clear()
    k = _kit(rng, lk)
    ground.build(k)
    facades.build(k)
    silhouette.build(k)
    signage.build(k)
    props.build(k)
    vehicles.build(k)
    vegetation.build(k)
    people.build(k)
    lighting.build(k)
    motion.build(k)


def build_district(rng, lk):
    """Add the street district to the current `pokhara` scene at DISTRICT_OFFSET."""
    k = _kit(rng, lk)
    before = {ob.name for ob in bpy.data.objects}
    # no lifelib.clear() here: the town already registered its motion before this runs
    ground.build(k)
    facades.build(k)
    silhouette.build(k)
    signage.build(k)
    props.build(k)
    vehicles.build(k)
    vegetation.build(k)
    people.build(k)
    lighting.build(k)
    motion.build(k)

    root = bpy.data.objects.new("pct_district", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (DISTRICT_OFFSET[0], DISTRICT_OFFSET[1], 0.0)
    for ob in bpy.data.objects:
        if ob.name in before or ob is root or ob.parent is not None:
            continue
        ob.parent = root
        ob.matrix_parent_inverse = Matrix.Identity(4)
    return root


def build_valley(rng, lk):
    """Add the whole valley (city, airport, gorge, lakes, hill shrines) around town + district."""
    valley.build(rng, lk)
