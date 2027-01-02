"""Ambient occlusion for the outer Pokhara valley (two valley-scoped layers).

1. Material contact AO (`apply`): darkens the base 0.6 m of `valley_*` building/prop materials with a
   smoothstep gradient on object-space Z (multiplied into Base Color), matching the town contact AO.
2. EEVEE screen-space AO (`apply_eevee`): version-safe raytracing + Fast GI ambient-occlusion-only settings
   for Blender 4.3 (BLENDER_EEVEE_NEXT) and 5.x (BLENDER_EEVEE); silently skips unknown properties.

Pure helpers (no bpy needed): ao_factor, is_ao_material.
"""
try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

AO_HEIGHT = 0.60
AO_STRENGTH = 0.34

EXCLUDE_TOKENS = (
    "grass", "hill", "apron", "basin", "road", "runway", "field", "sand", "lake", "river",
    "pool", "fall", "water", "foam", "mist", "moss", "leaf", "pine", "bark", "reed", "flower",
    "marigold", "mari", "cow", "rope", "rubber", "canvas", "awning", "win", "lit", "lamp",
    "bulb", "glow", "jet", "beacon", "rwy_", "sign", "flag", "glass", "fx_", "pave", "kerb",
    "zone_", "mark", "skid", "taxi", "cliff", "cave", "windsock",
)
SURFACE_TOKENS = (
    "plaster", "roof", "brick", "concrete", "stone", "timber", "wood", "white", "wall",
    "plinth", "steel", "tin", "pole", "gold", "brass", "cream", "tower", "corrugated",
    "statue", "stupa", "shingle", "metal_dark", "lightstone", "tank", "trim",
    "nslate", "ntile", "ndark", "nred", "ndamp", "nrust", "nmetal", "nshut",
)


def ao_factor(z, height=AO_HEIGHT, strength=AO_STRENGTH):
    """Contact darkening multiplier: 1 at z >= height, 1-strength at z <= 0, smoothstep between."""
    s = min(1.0, max(0.0, float(strength)))
    h = float(height)
    if s <= 0.0 or h <= 0.0:
        return 1.0
    t = float(z) / h
    if t <= 0.0:
        return 1.0 - s
    if t >= 1.0:
        return 1.0
    return 1.0 - s * (1.0 - t * t * (3.0 - 2.0 * t))


def is_ao_material(name):
    """True for valley_* building/prop surface materials that get contact AO."""
    if not name:
        return False
    ln = str(name).strip().lower()
    if not ln.startswith("valley_"):
        return False
    if any(tok in ln for tok in EXCLUDE_TOKENS):
        return False
    return any(tok in ln for tok in SURFACE_TOKENS)


def apply(lk=None):
    """Insert base contact AO into valley_* Principled materials; idempotent via m['v_ao']."""
    if bpy is None:
        raise RuntimeError("valley_ao.apply needs Blender's bpy")
    stats = {"materials": 0, "nodes": 0}
    for m in list(bpy.data.materials):
        if not getattr(m, "use_nodes", False) or m.node_tree is None:
            continue
        if getattr(m, "users", 0) <= 0:
            continue
        if m.get("v_ao") or not is_ao_material(m.name):
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        base = bsdf.inputs.get("Base Color")
        if base is None:
            continue
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.name = "ValleyAO_Coord"
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.name = "ValleyAO_Sep"
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.name = "ValleyAO_Range"
        mr.clamp = True
        try:
            mr.interpolation_type = "SMOOTHSTEP"
        except Exception:
            pass
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = AO_HEIGHT
        mr.inputs["To Min"].default_value = 1.0 - AO_STRENGTH
        mr.inputs["To Max"].default_value = 1.0
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.name = "ValleyAO_Mul"
        hsv.inputs["Fac"].default_value = 1.0
        hsv.inputs["Saturation"].default_value = 1.0
        nt.links.new(mr.outputs["Result"], hsv.inputs["Value"])
        if base.is_linked:
            nt.links.new(base.links[0].from_socket, hsv.inputs["Color"])
        else:
            col = base.default_value
            hsv.inputs["Color"].default_value = (col[0], col[1], col[2],
                                                 col[3] if len(col) > 3 else 1.0)
        for lnk in list(base.links):
            nt.links.remove(lnk)
        nt.links.new(hsv.outputs["Color"], base)
        m["v_ao"] = True
        stats["materials"] += 1
        stats["nodes"] += 4
    return stats


# EEVEE AO settings: AO only (no GI bounce changes) so global illumination stays a separate feature.
_EEVEE_SETTINGS = (
    ("use_raytracing", True),
    ("ray_tracing_method", "SCREEN"),
    ("use_fast_gi", True),
    ("fast_gi_method", "AMBIENT_OCCLUSION_ONLY"),
    ("fast_gi_distance", 3.0),
    ("fast_gi_resolution", "2"),
    ("fast_gi_ray_count", 2),
    ("fast_gi_step_count", 8),
    ("fast_gi_quality", 0.5),
    ("fast_gi_bias", 0.05),
    ("use_gtao", True),          # legacy EEVEE (4.3) property; skipped on 5.x
    ("gtao_distance", 3.0),
    ("gtao_quality", 0.5),
)


def apply_eevee(scene):
    """Apply version-safe EEVEE screen-space AO settings; returns dict of applied values."""
    ee = getattr(scene, "eevee", None) if scene is not None else None
    if ee is None:
        return {}
    applied = {}
    for attr, val in _EEVEE_SETTINGS:
        if not hasattr(ee, attr):
            continue
        try:
            setattr(ee, attr, val)
        except (AttributeError, TypeError, ValueError):
            continue
        applied[attr] = getattr(ee, attr, val)
    return applied
