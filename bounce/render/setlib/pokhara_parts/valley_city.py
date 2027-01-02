"""Real-3D city center, north-valley landmarks, and east-shore embankment.

Templates (bazaar houses, modern concrete buildings, civic corner, coach, car, trees,
bollards, benches, streetlights) are built once and instanced through ``townkit.Template``
so every repeated asset shares one mesh datablock. All new materials are PBR procedural
and named ``valley_*``; no shadow-casting lights are added.
"""
import math
import random

import bpy

from sets import Batch, plane, mat, hexcol
from townkit import Template
import nepalikit
import pokhara_props
import streetkit
import lifelib

from . import valley_kit as K, valley_layout as L

Z_ROAD = 0.060
Z_BLOCK = 0.062


# ------------------------------------------------------------------ helpers
def _rot(x, y, yaw):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def _mat(name, color, rough=0.85, spec=0.25, emit=0.0, metal=0.0, nvar=0.12, nscale=1.6,
         bump=0.35, two_sided=False):
    """Procedural PBR material (noise colour/roughness breakup + bump), cached by name."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = mat(name, color, rough, emit=emit, spec=spec)
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return m
    if metal:
        try:
            bsdf.inputs["Metallic"].default_value = metal
        except KeyError:
            pass
    if nvar > 0.0 or bump > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = nscale
        if "Detail" in nz.inputs:
            nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        if nvar > 0.0:
            base = hexcol(color)
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            e = ramp.color_ramp.elements
            e[0].position, e[1].position = 0.30, 0.70
            e[0].color = (base[0] * (1 - nvar), base[1] * (1 - nvar), base[2] * (1 - nvar), 1.0)
            e[1].color = (min(1.0, base[0] * (1 + nvar)), min(1.0, base[1] * (1 + nvar)),
                          min(1.0, base[2] * (1 + nvar)), 1.0)
            nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
            rgh = nt.nodes.new("ShaderNodeMath")
            rgh.operation = "MULTIPLY_ADD"
            rgh.inputs[1].default_value = max(0.04, nvar)
            rgh.inputs[2].default_value = max(0.02, min(0.96, rough - 0.5 * nvar))
            nt.links.new(nz.outputs["Fac"], rgh.inputs[0])
            nt.links.new(rgh.outputs[0], bsdf.inputs["Roughness"])
        if bump > 0.0:
            bmp = nt.nodes.new("ShaderNodeBump")
            try:
                bmp.inputs["Strength"].default_value = bump
                bmp.inputs["Distance"].default_value = 0.06
            except Exception:
                pass
            nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    m.use_backface_culling = not two_sided
    return m


def _water_pbr(m):
    """Upgrade valley_city_water in place with reflective low-roughness ripple bump."""
    if m.get("_vc_pbr"):
        return m
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.10
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.2
    nz.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    try:
        bmp.inputs["Strength"].default_value = 0.30
        bmp.inputs["Distance"].default_value = 0.03
    except Exception:
        pass
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    rgh = nt.nodes.new("ShaderNodeMath")
    rgh.operation = "MULTIPLY_ADD"
    rgh.inputs[1].default_value = 0.06
    rgh.inputs[2].default_value = 0.06
    nt.links.new(nz.outputs["Fac"], rgh.inputs[0])
    nt.links.new(rgh.outputs[0], bsdf.inputs["Roughness"])
    m["_vc_pbr"] = 1
    return m


def _materials(M):
    P = pokhara_props.props_materials("valley_city")
    for key, val in (("bulb_warm", 2.8), ("flame", 2.8)):
        b = next((n for n in P[key].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is not None and "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = val
    G = nepalikit.materials("valley_city", real=True, detail=True)

    def pm(key, color, rough=0.85, spec=0.25, **kw):
        return _mat("valley_city_pbr_" + key, color, rough, spec, **kw)

    C = {
        "grass": pm("grass", "#5f7f50", 0.95, 0.12, nvar=0.16, nscale=0.5, bump=0.5),
        "hill": pm("hill", "#3e6044", 0.95, 0.12, nvar=0.16, nscale=0.35, bump=0.5),
        "hill_dark": pm("hill_dark", "#2f4c3c", 0.95, 0.10, nvar=0.16, nscale=0.30, bump=0.5),
        "stone": pm("stone", "#8f887a", 0.90, 0.22, nvar=0.20, nscale=1.8, bump=0.6),
        "stone_dark": pm("stone_dark", "#5a5850", 0.92, 0.20, nvar=0.20, nscale=1.8, bump=0.6),
        "pave": pm("pave", "#b3a58b", 0.90, 0.18, nvar=0.12, nscale=1.2, bump=0.4),
        "pave_slot": pm("pave_slot", "#a2937a", 0.92, 0.16, nvar=0.16, nscale=2.4, bump=0.5),
        "kerb": pm("kerb", "#c3bdb0", 0.88, 0.20, nvar=0.12, nscale=2.2, bump=0.35),
        "concrete": pm("concrete", "#a8a59c", 0.88, 0.20, nvar=0.14, nscale=1.4, bump=0.35),
        "road": pm("asphalt", "#3a3c40", 0.90, 0.20, nvar=0.10, nscale=1.0, bump=0.45),
        "mark": pm("mark", "#eee6c8", 0.72, 0.25, nvar=0.05, nscale=4.0, bump=0.05),
        "mark_y": pm("mark_yellow", "#e0b93c", 0.72, 0.25, nvar=0.05, nscale=4.0, bump=0.05),
        "zone_lobby": pm("zone_lobby", "#c2a46c", 0.90, 0.16, nvar=0.16, nscale=1.5, bump=0.5),
        "zone_rental": pm("zone_rental", "#9aa8a4", 0.90, 0.16, nvar=0.14, nscale=1.6, bump=0.45),
        "zone_market": pm("zone_market", "#b99b86", 0.90, 0.16, nvar=0.16, nscale=1.8, bump=0.5),
        "plaster_ochre": pm("plaster_ochre", "#c9925a", 0.90, 0.20, nvar=0.10, nscale=1.8, bump=0.30),
        "plaster_cream": pm("plaster_cream", "#ddd0b4", 0.90, 0.20, nvar=0.08, nscale=1.8, bump=0.30),
        "plaster_teal": pm("plaster_teal", "#53838a", 0.90, 0.20, nvar=0.10, nscale=1.8, bump=0.30),
        "plaster_rose": pm("plaster_rose", "#c3857b", 0.90, 0.20, nvar=0.10, nscale=1.8, bump=0.30),
        "trim": pm("concrete_trim", "#c9c4b5", 0.86, 0.22, nvar=0.08, nscale=2.0, bump=0.25),
        "tank": pm("tank", "#2a2e33", 0.65, 0.35, nvar=0.06, nscale=1.5, bump=0.15),
        "tin": pm("rooftin", "#7c8896", 0.55, 0.45, nvar=0.12, nscale=1.4, bump=0.30, metal=0.45),
        "steel": pm("steel", "#4c535b", 0.45, 0.50, nvar=0.08, nscale=2.0, bump=0.15, metal=0.70),
        "timber": pm("timber", "#6b4a2e", 0.76, 0.25, nvar=0.18, nscale=1.9, bump=0.40),
        "darkwood": pm("darkwood", "#33251a", 0.75, 0.25, nvar=0.16, nscale=2.1, bump=0.40),
        "white": pm("white_paint", "#eae3d1", 0.80, 0.22, nvar=0.06, nscale=2.0, bump=0.20),
        "brick": pm("brick", "#9a513a", 0.90, 0.20, nvar=0.18, nscale=2.6, bump=0.50),
        "roof_red": pm("roof_red", "#a4372c", 0.72, 0.28, nvar=0.14, nscale=2.2, bump=0.35),
        "roof_tile": pm("roof_tile", "#a25838", 0.82, 0.22, nvar=0.16, nscale=2.4, bump=0.45),
        "roof_slate": pm("roof_slate", "#586270", 0.80, 0.24, nvar=0.14, nscale=2.2, bump=0.40),
        "gold": pm("gold", "#e6b43c", 0.30, 0.85, nvar=0.05, nscale=2.0, bump=0.10, metal=0.85),
        "brass": pm("brass", "#b8862f", 0.35, 0.75, nvar=0.06, nscale=2.0, bump=0.10, metal=0.80),
        "win_dark": pm("win_dark", "#1d2a36", 0.20, 0.70, nvar=0.04, nscale=3.0, bump=0.05, metal=0.25),
        "win_lit": pm("win_lit", "#ffca7a", 0.35, 0.50, emit=1.35, nvar=0.05, nscale=3.0, bump=0.05),
        "butter": pm("butter_lamp", "#ffbd66", 0.40, 0.30, emit=2.40, nvar=0.0, bump=0.0),
        "sign_green": pm("sign_green", "#1f6b45", 0.50, 0.40, emit=0.85, nvar=0.04, nscale=2.5, bump=0.10),
        "sign_blue": pm("sign_blue", "#24548c", 0.50, 0.40, emit=0.85, nvar=0.04, nscale=2.5, bump=0.10),
        "sign_ochre": pm("sign_ochre", "#9a6a1f", 0.50, 0.40, emit=0.85, nvar=0.04, nscale=2.5, bump=0.10),
        "sign_text": pm("sign_text", "#f4efe0", 0.55, 0.35, emit=1.25, nvar=0.02, nscale=4.0, bump=0.0),
        "awning_a": pm("awning_red", "#a23f30", 0.88, 0.16, nvar=0.12, nscale=2.5, bump=0.35, two_sided=True),
        "awning_b": pm("awning_teal", "#2f6a66", 0.88, 0.16, nvar=0.12, nscale=2.5, bump=0.35, two_sided=True),
        "awning_c": pm("awning_blue", "#38557a", 0.88, 0.16, nvar=0.12, nscale=2.5, bump=0.35, two_sided=True),
        "awning_d": pm("awning_ochre", "#c98b2e", 0.88, 0.16, nvar=0.12, nscale=2.5, bump=0.35, two_sided=True),
        "canvas_w": pm("canvas_white", "#ddd6c4", 0.88, 0.15, nvar=0.10, nscale=1.8, bump=0.25, two_sided=True),
        "jet": pm("water_jet", "#cfe8ef", 0.25, 0.60, emit=0.45, nvar=0.0, bump=0.0, two_sided=True),
        "flag_red": pm("flag_red", "#c23b2e", 0.86, 0.16, nvar=0.10, nscale=2.0, bump=0.15, two_sided=True),
        "flag_blue": pm("flag_blue", "#2f5d9a", 0.86, 0.16, nvar=0.10, nscale=2.0, bump=0.15, two_sided=True),
        "flag_gold": pm("flag_gold", "#d9a62e", 0.86, 0.16, nvar=0.10, nscale=2.0, bump=0.15, two_sided=True),
        "flag_green": pm("flag_green", "#3c7a46", 0.86, 0.16, nvar=0.10, nscale=2.0, bump=0.15, two_sided=True),
        "flag_white": pm("flag_white", "#e8e2d0", 0.86, 0.16, nvar=0.08, nscale=2.0, bump=0.15, two_sided=True),
        "flower": pm("flower", "#c96a45", 0.78, 0.22, nvar=0.12, nscale=3.0, bump=0.25, two_sided=True),
    }
    for k, col in (("car_red", "#a8372c"), ("car_blue", "#2f5d86"),
                   ("car_white", "#d8d4c8"), ("car_teal", "#2d6f6a")):
        C[k] = pm(k, col, 0.42, 0.50, nvar=0.05, nscale=2.0, bump=0.08, metal=0.35)
    # roofs: per-tile palette variation + weather patches + per-house hue shift
    _upgrade_roof_tiles(G["tile"],
                        ("#6f3a2a", "#8d4a31", "#a85838", "#b86a42", "#7e5745", "#5f5146"), "#4f5244")
    for k, pal, moss in (
        ("roof_tile", ("#7a3c2a", "#96503a", "#b06040", "#8a604b", "#6d5a4c", "#a45a3a"), "#545747"),
        ("roof_red", ("#7f2f26", "#983a2d", "#a84837", "#874036", "#6f3e36"), "#4d4a40"),
        ("roof_slate", ("#3d4652", "#4f5b69", "#616e7d", "#4a535e", "#5f5952", "#566270"), "#47514a"),
    ):
        _upgrade_roof_tiles(C[k], pal, moss)
    # peeling paint on plaster walls (modern houses, market block, bus booth)
    for k in ("plaster_ochre", "plaster_cream", "plaster_teal", "plaster_rose"):
        _upgrade_peeling(C[k])
    # interior mapping on house windows (bazaar + modern + civic templates get per-window UVs)
    _upgrade_interior_window(G["win"], False)
    _upgrade_interior_window(G["winlit"], True)
    _upgrade_interior_window(G["winnight"], True)
    C["win_int_dark"] = pm("win_int_dark", "#1d2a36", 0.20, 0.70, nvar=0.0, bump=0.0)
    C["win_int_lit"] = pm("win_int_lit", "#ffca7a", 0.35, 0.50, emit=1.35, nvar=0.0, bump=0.0)
    _upgrade_interior_window(C["win_int_dark"], False)
    _upgrade_interior_window(C["win_int_lit"], True)
    C["water"] = _water_pbr(M["water_city"])
    return C, P, G


def _vc_inst_pos(nt):
    """Object coords + per-object random offset so shared templates vary per house."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    for i, amp in enumerate((13.7, 7.9, 5.3)):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(oi.outputs["Random"], mul.inputs[0])
        mul.inputs[1].default_value = amp
        nt.links.new(mul.outputs[0], cb.inputs[i])
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(tc.outputs["Object"], add.inputs[0])
    nt.links.new(cb.outputs[0], add.inputs[1])
    return add.outputs[0], oi


def _vc_base_link(nt, bsdf):
    sock = bsdf.inputs["Base Color"] if bsdf is not None else None
    return sock.links[0].from_socket if sock is not None and sock.is_linked else None


def _vc_ramp(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    while len(el) > 2:
        el.remove(el[-1])
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[1]
    for pos, col in stops[2:]:
        e = el.new(pos)
        e.color = col
    nt.links.new(fac, r.inputs[0])
    return r.outputs[0]


def _vc_mix(nt, a, b, fac):
    """RGBA mix; a/b/fac may be sockets, colour tuples or constants."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    for sock, val in ((mx.inputs[0], fac), (mx.inputs[6], a), (mx.inputs[7], b)):
        if isinstance(val, (int, float, tuple)):
            sock.default_value = val
        else:
            nt.links.new(val, sock)
    return mx.outputs[2]


def _vc_maprange(nt, val, fmin, fmax, tmin, tmax):
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(val, mr.inputs["Value"])
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    return mr.outputs["Result"]


def _upgrade_roof_tiles(m, pal, moss):
    """Vary tile colours per tile cell, add weathered/moss patches and a per-house hue shift."""
    if m.get("_vc_roofvar"):
        return m
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    paint = _vc_base_link(nt, bsdf)
    if paint is None:
        return m
    pos, oi = _vc_inst_pos(nt)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 2.1
    nt.links.new(pos, vor.inputs["Vector"])
    vsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vor.outputs["Color"], vsep.inputs[0])
    stops = [(i / (len(pal) - 1), hexcol(col)) for i, col in enumerate(pal)]
    tiles = _vc_ramp(nt, vsep.outputs[0], stops)
    res = _vc_mix(nt, paint, tiles, 0.52)
    wn = nt.nodes.new("ShaderNodeTexNoise")
    wn.inputs["Scale"].default_value = 0.42
    wn.inputs["Detail"].default_value = 3.0
    nt.links.new(pos, wn.inputs["Vector"])
    res = _vc_mix(nt, res, hexcol(moss),
                  _vc_maprange(nt, wn.outputs["Fac"], 0.56, 0.72, 0.0, 0.28))
    hue = _vc_maprange(nt, oi.outputs["Random"], 0.0, 1.0, 0.485, 0.515)
    val = _vc_maprange(nt, oi.outputs["Random"], 0.0, 1.0, 0.86, 1.08)
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    nt.links.new(hue, hs.inputs["Hue"])
    nt.links.new(val, hs.inputs["Value"])
    hs.inputs["Saturation"].default_value = 1.0
    nt.links.new(res, hs.inputs["Color"])
    nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(vor.outputs["Distance"], inv.inputs[1])
    K.apply_displacement(m, inv.outputs[0], scale=0.25, midlevel=0.45)
    m["_vc_roofvar"] = 1
    return m


def _upgrade_peeling(m, under="#9d907c", under2="#786d5d", edge="#6d6354"):
    """Peeling paint mask: paint flecks off to a rougher undercoat with darker flaked edges."""
    if m.get("_vc_peel"):
        return m
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    paint = _vc_base_link(nt, bsdf)
    if paint is None:
        return m
    pos, _ = _vc_inst_pos(nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.85
    nz.inputs["Detail"].default_value = 5.0
    if "Roughness" in nz.inputs:
        nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(pos, nz.inputs["Vector"])
    zf = _vc_maprange(nt, sep.outputs[2], 0.4, 6.0, 1.0, 0.0)
    hb = nt.nodes.new("ShaderNodeMath")
    hb.operation = "MULTIPLY"
    nt.links.new(zf, hb.inputs[0])
    hb.inputs[1].default_value = 0.075
    nf = nt.nodes.new("ShaderNodeMath")
    nf.operation = "ADD"
    nt.links.new(nz.outputs["Fac"], nf.inputs[0])
    nt.links.new(hb.outputs[0], nf.inputs[1])
    peel = _vc_maprange(nt, nf.outputs[0], 0.555, 0.600, 0.0, 1.0)
    core = _vc_maprange(nt, nf.outputs[0], 0.585, 0.625, 0.0, 1.0)
    edgef = nt.nodes.new("ShaderNodeMath")
    edgef.operation = "SUBTRACT"
    nt.links.new(peel, edgef.inputs[0])
    nt.links.new(core, edgef.inputs[1])
    edgef2 = nt.nodes.new("ShaderNodeMath")
    edgef2.operation = "MULTIPLY"
    nt.links.new(edgef.outputs[0], edgef2.inputs[0])
    edgef2.inputs[1].default_value = 0.7
    nu = nt.nodes.new("ShaderNodeTexNoise")
    nu.inputs["Scale"].default_value = 3.1
    nu.inputs["Detail"].default_value = 3.0
    nt.links.new(pos, nu.inputs["Vector"])
    ucol = _vc_mix(nt, hexcol(under), hexcol(under2),
                   _vc_maprange(nt, nu.outputs["Fac"], 0.35, 0.68, 0.0, 1.0))
    res = _vc_mix(nt, paint, ucol, peel)
    res = _vc_mix(nt, res, hexcol(edge), edgef2.outputs[0])
    nt.links.new(res, bsdf.inputs["Base Color"])
    invp = nt.nodes.new("ShaderNodeMath")
    invp.operation = "SUBTRACT"
    invp.inputs[0].default_value = 1.0
    nt.links.new(peel, invp.inputs[1])
    K.apply_displacement(m, invp.outputs[0], scale=0.06, midlevel=1.0)
    m["_vc_peel"] = 1
    return m


def _upgrade_interior_window(m, lit):
    """Fake interior-mapping window: view parallax room (wall/floor/ceiling + furniture/lamp/curtains)."""
    if m.get("_vc_interior"):
        return m
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    uv = tc.outputs["UV"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tan = nt.nodes.new("ShaderNodeVectorMath")
    tan.operation = "CROSS_PRODUCT"
    nt.links.new(geo.outputs["Normal"], tan.inputs[0])
    tan.inputs[1].default_value = (0.0, 0.0, 1.0)
    tn = nt.nodes.new("ShaderNodeVectorMath")
    tn.operation = "NORMALIZE"
    nt.links.new(tan.outputs["Vector"], tn.inputs[0])
    vt = nt.nodes.new("ShaderNodeVectorMath")
    vt.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Incoming"], vt.inputs[0])
    nt.links.new(tn.outputs["Vector"], vt.inputs[1])
    vz = nt.nodes.new("ShaderNodeVectorMath")
    vz.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Incoming"], vz.inputs[0])
    vz.inputs[1].default_value = (0.0, 0.0, 1.0)
    sx = nt.nodes.new("ShaderNodeMath")
    sx.operation = "MULTIPLY"
    nt.links.new(vt.outputs["Value"], sx.inputs[0])
    sx.inputs[1].default_value = 0.17
    sy = nt.nodes.new("ShaderNodeMath")
    sy.operation = "MULTIPLY"
    nt.links.new(vz.outputs["Value"], sy.inputs[0])
    sy.inputs[1].default_value = 0.11
    shift = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sx.outputs[0], shift.inputs[0])
    nt.links.new(sy.outputs[0], shift.inputs[1])

    def layer(k):
        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        nt.links.new(shift.outputs[0], sc.inputs[0])
        sc.inputs["Scale"].default_value = k
        ad = nt.nodes.new("ShaderNodeVectorMath")
        ad.operation = "ADD"
        nt.links.new(uv, ad.inputs[0])
        nt.links.new(sc.outputs["Vector"], ad.inputs[1])
        sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(ad.outputs["Vector"], sp.inputs[0])
        return sp.outputs[0], sp.outputs[1]

    bx, by = layer(1.0)
    fx, fy = layer(2.0)

    def cmp(sock, op, val):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        nt.links.new(sock, n.inputs[0])
        n.inputs[1].default_value = val
        return n.outputs[0]

    def mul2(a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = "MULTIPLY"
        nt.links.new(a, n.inputs[0])
        nt.links.new(b, n.inputs[1])
        return n.outputs[0]

    def box(xs, ys, x0, x1, y0, y1):
        return mul2(mul2(cmp(xs, "GREATER_THAN", x0), cmp(xs, "LESS_THAN", x1)),
                    mul2(cmp(ys, "GREATER_THAN", y0), cmp(ys, "LESS_THAN", y1)))

    oi = nt.nodes.new("ShaderNodeObjectInfo")
    if lit:
        wall = _vc_ramp(nt, oi.outputs["Random"], [(0.0, hexcol("#d2b184")),
                                                   (0.35, hexcol("#c79d68")),
                                                   (0.7, hexcol("#c9b393")),
                                                   (1.0, hexcol("#aeb091"))])
        floor_c, ceil_c, dado_c = "#6c482c", "#e2cda9", "#7d5a3b"
        side_c, curtain_c = "#8f6c45", "#b2684d"
        frame_c, pic_c = "#5e452f", "#728d86"
        fur_c, fur2_c, lamp_c = "#3a2a1d", "#5b412c", "#ffe2a4"
        glow_c, glow_gain = "#ffb45a", 0.55
        emit_s, rough, spec = 1.45, 0.42, 0.50
    else:
        wall = _vc_ramp(nt, oi.outputs["Random"], [(0.0, hexcol("#34424e")),
                                                   (0.5, hexcol("#2f3a45")),
                                                   (1.0, hexcol("#3b4650"))])
        floor_c, ceil_c, dado_c = "#252d34", "#2d3842", "#222b33"
        side_c, curtain_c = "#1b242c", "#273844"
        frame_c, pic_c = "#1c242c", "#31414c"
        fur_c, fur2_c, lamp_c = "#161c22", "#242d35", "#5c666d"
        glow_c, glow_gain = "#46515a", 0.16
        emit_s, rough, spec = 0.18, 0.10, 0.60

    col = wall
    col = _vc_mix(nt, col, hexcol(dado_c), cmp(by, "LESS_THAN", 0.37))
    col = _vc_mix(nt, col, hexcol(floor_c), cmp(by, "LESS_THAN", 0.24))
    col = _vc_mix(nt, col, hexcol(ceil_c), cmp(by, "GREATER_THAN", 0.86))
    side = nt.nodes.new("ShaderNodeMath")
    side.operation = "MAXIMUM"
    nt.links.new(cmp(bx, "LESS_THAN", 0.10), side.inputs[0])
    nt.links.new(cmp(bx, "GREATER_THAN", 0.90), side.inputs[1])
    col = _vc_mix(nt, col, hexcol(side_c), side.outputs[0])
    col = _vc_mix(nt, col, hexcol(frame_c), box(bx, by, 0.36, 0.62, 0.46, 0.68))
    col = _vc_mix(nt, col, hexcol(pic_c), box(bx, by, 0.385, 0.595, 0.485, 0.655))
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(bx, comb.inputs[0])
    nt.links.new(by, comb.inputs[1])
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    nt.links.new(comb.outputs[0], dist.inputs[0])
    dist.inputs[1].default_value = (0.76, 0.55, 0.0)
    col = _vc_mix(nt, col, hexcol(glow_c),
                  _vc_maprange(nt, dist.outputs["Value"], 0.04, 0.34, glow_gain, 0.0))
    # furniture + lamp + curtains on nearer layer (more parallax)
    col = _vc_mix(nt, col, hexcol(fur_c), box(fx, fy, 0.17, 0.65, 0.05, 0.29))
    col = _vc_mix(nt, col, hexcol(fur2_c), box(fx, fy, 0.22, 0.60, 0.26, 0.38))
    col = _vc_mix(nt, col, hexcol(fur2_c), box(fx, fy, 0.69, 0.87, 0.05, 0.24))
    col = _vc_mix(nt, col, hexcol(fur_c), box(fx, fy, 0.755, 0.765, 0.20, 0.46))
    col = _vc_mix(nt, col, hexcol(lamp_c), box(fx, fy, 0.71, 0.81, 0.46, 0.64))
    curtains = nt.nodes.new("ShaderNodeMath")
    curtains.operation = "MAXIMUM"
    nt.links.new(cmp(bx, "LESS_THAN", 0.085), curtains.inputs[0])
    nt.links.new(cmp(bx, "GREATER_THAN", 0.915), curtains.inputs[1])
    col = _vc_mix(nt, col, hexcol(curtain_c), curtains.outputs[0])

    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(col, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit_s
    bsdf.inputs["Roughness"].default_value = rough
    try:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    m["_vc_interior"] = 1
    return m


def _normalize_window_uvs(t):
    """Give interior-window faces per-face 0..1 UVs (u across, v up) for room layout."""
    for fi, f in enumerate(t._faces):
        mi = t._fidx[fi]
        if mi >= len(t._mats) or not t._mats[mi].get("_vc_interior"):
            continue
        pts = [t._verts[i] for i in f]
        if len(pts) < 3:
            continue
        ax, ay, az = pts[0]
        bx, by, bz = pts[1]
        cx, cy, cz = pts[2]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx = abs(uy * vz - uz * vy)
        ny = abs(uz * vx - ux * vz)
        nz = abs(ux * vy - uy * vx)
        if nz >= nx and nz >= ny:
            us, vs = 0, 1
        elif ny >= nx:
            us, vs = 0, 2
        else:
            us, vs = 1, 2
        umin = min(p[us] for p in pts)
        umax = max(p[us] for p in pts)
        vmin = min(p[vs] for p in pts)
        vmax = max(p[vs] for p in pts)
        ur = (umax - umin) or 1.0
        vr = (vmax - vmin) or 1.0
        t._fuvs[fi] = [((p[us] - umin) / ur, (p[vs] - vmin) / vr) for p in pts]


def _pbr_band(B, matl, p0, p1, w, h=None):
    """Oriented box between two points (reuses Batch.parts without a helper file)."""
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    sl = math.hypot(dx, dy)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux = dy * sz - dz * sy
    uy = dz * sx - dx * sz
    uz = dx * sy - dy * sx
    sw, hw = w * 0.5, h * 0.5
    vs = []
    for px, py, pz in (p0, p1):
        for a, c in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    fs = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    _add(B, matl, vs, fs)


def _add(B, matl, verts, faces):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _quad3(B, matl, pts):
    _add(B, matl, list(pts), ((0, 1, 2, 3),))


def _cyl_y(B, matl, cx, cy, cz, r, depth, seg=10):
    n = depth * 0.5
    vs = []
    for sy in (-n, n):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            vs.append((cx + r * math.cos(a), cy + sy, cz + r * math.sin(a)))
    fs = [tuple(range(seg - 1, -1, -1)), tuple(seg + i for i in range(seg))]
    for k in range(seg):
        k2 = (k + 1) % seg
        fs.append((k, k2, seg + k2, seg + k))
    _add(B, matl, vs, fs)


def _cyl(B, matl, cx, cy, z0, r0, r1, h, seg=12):
    B.cone((cx, cy, z0), r0, r1, h, matl, seg)


def _merge(dst, src, x=0.0, y=0.0, z=0.0, yaw=0.0):
    for matl, (vs, fs) in src.parts.items():
        dv, df = dst.parts.setdefault(matl, ([], []))
        o = len(dv)
        for vx, vy, vz in vs:
            rx, ry = _rot(vx, vy, yaw)
            dv.append((x + rx, y + ry, z + vz))
        df.extend(tuple(o + i for i in f) for f in fs)


def _freeze(name, b):
    """Turn a temporary Batch (built at local origin) into a shared townkit.Template."""
    t = Template(name)
    for matl, (vs, fs) in b.parts.items():
        mi = t._mat(matl)
        o = len(t._verts)
        t._verts.extend(vs)
        for f in fs:
            t._faces.append(tuple(o + i for i in f))
            t._fidx.append(mi)
            t._fuvs.append(t._face_box_uvs([t._verts[o + i] for i in f]))
    _normalize_window_uvs(t)
    _tessellate(t)
    return t


def _tessellate(t):
    """Tessellate displaced roof/plaster template faces so EEVEE true displacement has vertices."""
    if not any(m.get("_vc_roofvar") or m.get("_vc_peel") for m in t._mats):
        return t
    verts, faces, fidx, fuvs = [], [], [], []
    for fi, f in enumerate(t._faces):
        mi = t._fidx[fi]
        m = t._mats[mi]
        target = 0.65 if m.get("_vc_roofvar") else (0.5 if m.get("_vc_peel") else None)
        if target is None or len(f) not in (3, 4):
            o = len(verts)
            verts.extend(t._verts[i] for i in f)
            faces.append(tuple(o + k for k in range(len(f))))
            fidx.append(mi)
            fuvs.append(t._fuvs[fi])
            continue
        for sp in L.subdivide_face([t._verts[i] for i in f], target):
            o = len(verts)
            verts.extend(sp)
            faces.append(tuple(o + k for k in range(len(sp))))
            fidx.append(mi)
            fuvs.append(t._face_box_uvs(sp))
    t._verts, t._faces, t._fidx, t._fuvs = verts, faces, fidx, fuvs
    return t


def _kerb(B, matl, x0, y0, x1, y1, h=0.16, w=0.26, z=0.045):
    """Axis-aligned kerb strip from (x0,y0) to (x1,y1)."""
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    B.box((cx, cy, z + h * 0.5), (abs(x1 - x0) + (w if abs(x1 - x0) < 1e-6 else 0.0),
                                  abs(y1 - y0) + (w if abs(y1 - y0) < 1e-6 else 0.0), h), matl)


def _flat(B, matl, x0, y0, x1, y1, z):
    K.quad(B, matl, x0, y0, x1, y1, z)


def _sign_card(B, x, y, z, w, h, header, C, lines=3):
    """Readable sign card facing -Y: cream panel, coloured header band, dark text bars."""
    B.box((x, y + 0.03, z), (w, 0.06, h), C["sign_text"])
    B.box((x, y + 0.005, z + h * 0.28), (w * 0.94, 0.07, h * 0.32), header)
    for k in range(lines):
        lw = w * (0.78 if k < lines - 1 else 0.52)
        lz = z - h * 0.08 - (k * h * 0.16)
        B.box((x - w * 0.06, y + 0.002, lz), (lw, 0.075, max(0.05, h * 0.075)), C["darkwood"])


# ------------------------------------------------------------------ templates
def _modern_template(name, wall, floors, w, d, seed, C, awn):
    t = Template(name)
    rng = random.Random(seed)
    trim = C["trim"]
    t.box((0, 0, 0.20), (w + 0.3, d + 0.3, 0.40), C["kerb"])
    fh = 3.05
    h = floors * fh
    t.box((0, 0, 0.40 + h * 0.5), (w, d, h), wall)
    for f in range(1, floors + 1):
        zf = 0.40 + f * fh
        t.box((0, 0, zf + 0.07), (w + 0.16, d + 0.16, 0.14), trim)
    zr = 0.40 + h
    ph = 0.72
    t.box((0, -d * 0.5 + 0.14, zr + ph * 0.5), (w, 0.28, ph), trim)
    t.box((0, d * 0.5 - 0.14, zr + ph * 0.5), (w, 0.28, ph), trim)
    t.box((w * 0.5 - 0.14, 0, zr + ph * 0.5), (0.28, d - 0.56, ph), trim)
    t.box((-w * 0.5 + 0.14, 0, zr + ph * 0.5), (0.28, d - 0.56, ph), trim)
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.box((sx * (w * 0.5 - 0.22), sy * (d * 0.5 + 0.03), 0.40 + h * 0.5),
                  (0.36, 0.14, h), trim)
    tx, ty = w * 0.24, d * 0.18
    t.cone((tx, ty, zr), 0.42, 0.42, 1.05, C["tank"], 10)
    t.box((tx, ty, zr + 1.10), (0.92, 0.92, 0.08), C["steel"])
    win_d, win_l = C["win_int_dark"], C["win_int_lit"]
    for f in range(floors):
        zc = 0.40 + (f + 0.5) * fh + 0.25
        ww, wh = 1.42, 1.32
        nf = 3 if w >= 10.2 else 2
        for i in range(nf):
            x = (-w * 0.33 + (w * 0.66) * (i / (nf - 1))) if nf > 1 else 0.0
            for sy in (-1, 1):
                if f == 0 and sy == 1 and i == nf // 2:
                    continue
                m = win_l if rng.random() < 0.40 else win_d
                t.box((x, sy * (d * 0.5 + 0.03), zc), (ww + 0.22, 0.06, wh + 0.22), trim)
                t.box((x, sy * (d * 0.5 + 0.06), zc), (ww, 0.07, wh), m)
        for i in range(2):
            y = -d * 0.26 + (d * 0.52) * i
            for sx in (-1, 1):
                m = win_l if rng.random() < 0.40 else win_d
                t.box((sx * (w * 0.5 + 0.03), y, zc), (0.06, 1.47, wh + 0.22), trim)
                t.box((sx * (w * 0.5 + 0.06), y, zc), (0.07, 1.25, wh), m)
    t.box((0, d * 0.5 + 0.05, 0.40 + 1.05), (1.35, 0.10, 2.10), C["darkwood"])
    t.box((0, d * 0.5 + 0.07, 0.40 + 0.06), (1.75, 0.14, 0.12), trim)
    for x in (-w * 0.22, w * 0.22):
        t.box((x, d * 0.5 + 0.48, 0.40 + 2.45), (w * 0.26, 1.05, 0.12), awn)
        t.box((x, d * 0.5 + 0.98, 0.40 + 2.38), (w * 0.26, 0.10, 0.26), awn)
    t.box((0, d * 0.5 + 0.09, 0.40 + 2.95), (w * 0.42, 0.08, 0.55), C["canvas_w"])
    t.box((0, d * 0.5 + 0.12, 0.40 + 2.95), (w * 0.30, 0.06, 0.12), C["darkwood"])
    _normalize_window_uvs(t)
    _tessellate(t)
    return t


def _civic_template(C):
    name = "valley_city_civic"
    t = Template(name)
    trim, wall, stone = C["trim"], C["concrete"], C["stone"]
    w, d, floors, fh = 13.6, 9.2, 3, 3.45
    t.box((0, 0, 0.24), (w + 0.6, d + 0.6, 0.48), stone)
    t.box((0, 0, 0.48 + 1.55), (w, d, 3.10), wall)
    t.box((0, 0, 3.58 + 1.42), (w - 0.5, d - 0.5, 2.84), C["plaster_cream"])
    t.box((0, 0, 6.42 + 1.72), (w - 1.0, d - 1.0, 3.44), wall)
    for zf in (3.52, 6.34, 9.80):
        t.box((0, 0, zf + 0.10), (w + 0.30, d + 0.30, 0.20), trim)
    t.box((0, 0, 10.20), (w + 0.2, d + 0.2, 0.36), trim)
    t.box((0, -d * 0.5 - 0.7, 0.62), (w * 0.6, 1.8, 0.30), stone)
    t.box((0, -d * 0.5 - 1.55, 0.47), (w * 0.68, 1.0, 0.24), C["kerb"])
    for px in (-3.4, 0.0, 3.4):
        t.box((px, -d * 0.5 - 1.55, 2.15), (0.36, 0.36, 3.2), stone)
        t.box((px, -d * 0.5 - 1.55, 3.86), (0.55, 0.55, 0.22), trim)
    t.box((0, -d * 0.5 - 1.55, 3.72), (w * 0.52, 0.42, 0.30), C["timber"])
    t.box((0, -d * 0.5 + 0.06, 2.15), (1.9, 0.12, 2.35), C["darkwood"])
    t.box((0, -d * 0.5 + 0.10, 2.15), (0.10, 0.08, 2.2), C["gold"])
    for f, (zc, side) in enumerate(((1.95, wall), (5.05, C["plaster_cream"]), (8.30, wall))):
        # recessed shutter windows on all 4 faces
        for i in range(4):
            x = -w * 0.34 + i * (w * 0.68 / 3)
            t.box((x, -d * 0.5 - 0.03, zc), (1.55, 0.08, 1.55), trim)
            t.box((x, -d * 0.5 - 0.055, zc), (1.24, 0.07, 1.24), C["win_int_dark"])
            if f > 0:
                for sx in (-1, 1):
                    t.box((x + sx * 0.82, -d * 0.5 - 0.08, zc), (0.34, 0.06, 1.42), C["darkwood"])
            for k in range(2):
                t.box((x, -d * 0.5 - 0.10, zc - 0.25 + k * 0.5), (1.2, 0.05, 0.10), C["timber"])
            t.box((x, d * 0.5 + 0.04, zc), (1.45, 0.08, 1.45), trim)
            t.box((x, d * 0.5 + 0.07, zc), (1.16, 0.07, 1.16),
                  C["win_int_lit"] if (i + f) % 3 == 0 else C["win_int_dark"])
        for i in range(2):
            y = -d * 0.22 + i * d * 0.44
            for sx in (-1, 1):
                t.box((sx * (w * 0.5 + 0.04), y, zc), (0.08, 1.45, 1.45), trim)
                t.box((sx * (w * 0.5 + 0.07), y, zc), (0.07, 1.16, 1.16),
                      C["win_int_lit"] if i == 0 else C["win_int_dark"])
                if f > 0:
                    t.box((sx * (w * 0.5 + 0.09), y, zc), (0.06, 0.22, 1.42), C["darkwood"])
    # council chamber lantern + flagpole
    t.box((w * 0.30, d * 0.26, 10.60), (1.8, 1.8, 0.72), C["plaster_cream"])
    t.box((w * 0.30, d * 0.26, 11.00), (2.1, 2.1, 0.14), trim)
    t.box((w * 0.30, d * 0.26, 10.60), (1.86, 0.72, 0.5), C["win_int_lit"])
    t.box((w * 0.30, d * 0.26, 10.60), (0.72, 1.86, 0.5), C["win_int_lit"])
    t.box((-w * 0.5 - 1.2, -d * 0.5 + 1.0, 3.2), (0.12, 0.12, 6.4), C["steel"])
    t.box((-w * 0.5 - 0.55, -d * 0.5 + 1.0, 5.9), (1.35, 0.06, 0.85), C["flag_red"])
    _normalize_window_uvs(t)
    _tessellate(t)
    return t


def _car_template(C, P):
    name = "valley_city_car"
    b = Batch(name)
    body, glass, dark = C["car_red"], C["win_dark"], C["tank"]
    tyre, chrome = P["rubber_dark"], C["steel"]
    b.box((0, 0, 0.62), (4.35, 1.78, 0.62), body)
    b.box((0, 0, 0.34), (4.15, 1.92, 0.22), dark)
    b.box((0.15, 0, 1.06), (4.05, 1.84, 0.30), body)
    b.box((-0.30, 0, 1.52), (2.35, 1.66, 0.72), body)
    b.box((-0.30, 0, 1.90), (2.10, 1.52, 0.06), body)
    for sy in (-1, 1):
        b.box((-0.30, sy * 0.84, 1.55), (2.05, 0.06, 0.46), glass)
    b.box((0.90, 0, 1.55), (0.06, 1.44, 0.46), glass)
    b.box((-1.50, 0, 1.55), (0.06, 1.40, 0.44), glass)
    b.box((1.72, 0, 1.02), (0.95, 1.72, 0.16), body)
    b.box((-1.78, 0, 0.98), (0.78, 1.74, 0.18), body)
    b.box((2.16, 0, 0.52), (0.14, 1.72, 0.24), dark)
    b.box((-2.14, 0, 0.52), (0.14, 1.72, 0.24), dark)
    for sy in (-0.58, 0.58):
        b.box((2.15, sy, 0.86), (0.08, 0.34, 0.16), P["bulb_warm"])
        b.box((-2.15, sy, 0.86), (0.08, 0.30, 0.14), P["vest_red"])
    for wx in (1.38, -1.34):
        for sy in (-0.93, 0.93):
            _cyl_y(b, tyre, wx, sy, 0.38, 0.38, 0.26, seg=12)
            _cyl_y(b, chrome, wx, sy * 1.02, 0.38, 0.18, 0.06, seg=10)
    return _freeze(name, b)


def _bench_template(C):
    b = Batch("valley_city_bench")
    wood, dark = C["timber"], C["darkwood"]
    for dy in (-0.22, -0.07, 0.08, 0.23):
        b.box((0, dy, 0.47), (1.9, 0.12, 0.08), wood)
    for dz in (0.68, 0.84, 1.0):
        b.box((0, 0.29, dz), (1.9, 0.07, 0.11), wood)
    for sx in (-0.78, 0.78):
        b.box((sx, 0, 0.23), (0.10, 0.46, 0.46), dark)
        b.box((sx, 0.27, 0.62), (0.10, 0.09, 0.86), dark)
        b.box((sx, 0.02, 0.64), (0.09, 0.42, 0.06), dark)
    return _freeze("valley_city_bench", b)


def _streetlight_template(C):
    b = Batch("valley_city_streetlight")
    steel, bulb = C["steel"], C["butter"]
    b.box((0, 0, 0.20), (0.34, 0.34, 0.40), C["concrete"])
    b.cone((0, 0, 0.40), 0.11, 0.08, 4.60, steel, 8)
    b.box((0.55, 0, 4.95), (1.15, 0.10, 0.10), steel)
    b.box((1.12, 0, 4.88), (0.46, 0.30, 0.14), steel)
    b.box((1.12, 0, 4.79), (0.34, 0.22, 0.06), bulb)
    return _freeze("valley_city_streetlight", b)


def _build_templates(C, P, G):
    T = {}
    bazaar = [
        ("valley_city_bazaar_a", 8.0, 8.8, 2, 3.0, "newari", 11),
        ("valley_city_bazaar_b", 8.4, 9.2, 3, 2.85, "shop", 23),
        ("valley_city_bazaar_c", 8.2, 9.0, 3, 2.95, "newari", 37),
    ]
    for name, w, d, fl, fh, kind, seed in bazaar:
        b = Batch(name)
        nepalikit.ghar(b, G, 0.0, 0.0, w=w, d=d, floors=fl, fh=fh, kind=kind, face=-1,
                       lit=True, wall=G["brick"], roof=G["tile"], seed=seed, z=0.0,
                       balcony=True, side_windows=True, detail=True)
        T[name] = _freeze(name, b)

    modern = [
        ("valley_city_modern_ochre", C["plaster_ochre"], 2, 11.4, 8.4, 101, C["awning_a"]),
        ("valley_city_modern_cream", C["plaster_cream"], 3, 12.0, 9.0, 212, C["awning_b"]),
        ("valley_city_modern_teal", C["plaster_teal"], 3, 10.6, 8.2, 323, C["awning_d"]),
        ("valley_city_modern_rose", C["plaster_rose"], 4, 11.2, 8.6, 434, C["awning_c"]),
    ]
    for name, wall, fl, w, d, seed, awn in modern:
        T[name] = _modern_template(name, wall, fl, w, d, seed, C, awn)
    T["valley_city_civic"] = _civic_template(C)
    T["valley_city_car"] = _car_template(C, P)
    T["valley_city_bench"] = _bench_template(C)
    T["valley_city_streetlight"] = _streetlight_template(C)

    b = Batch("valley_city_bollard")
    pokhara_props.lantern_bollard(b, P, 0.0, 0.0, 0.0, 0.0, seed=3)
    T["valley_city_bollard"] = _freeze("valley_city_bollard", b)

    for i, seed in enumerate((7, 19)):
        name = "valley_city_tree_bl_%d" % i
        b = Batch(name)
        pokhara_props.broadleaf_tree(b, P, 0.0, 0.0, 0.0, scale=1.0, seed=seed)
        T[name] = _freeze(name, b)
    for i, seed in enumerate((5, 13)):
        name = "valley_city_tree_pine_%d" % i
        b = Batch(name)
        pokhara_props.pine_tree(b, P, 0.0, 0.0, 0.0, scale=1.0, seed=seed)
        T[name] = _freeze(name, b)
    b = Batch("valley_city_shrub")
    pokhara_props.shrub(b, P, 0.0, 0.0, 0.0, scale=1.0, seed=9)
    T["valley_city_shrub"] = _freeze("valley_city_shrub", b)

    b = Batch("valley_city_coach")
    pokhara_props.parked_bus(b, P, 0.0, 0.0, 0.0, 0.0, livery="valley_city_none.jpg")
    T["valley_city_coach"] = _freeze("valley_city_coach", b)
    return T


# ------------------------------------------------------------------ city blocks
def _build_bazaar_block(city, T, C, rng, x0, y0, x1, y1):
    bw, bd = x1 - x0, y1 - y0
    marg = 1.4
    cw = (bw - 2 * marg) / 3.0
    cd = (bd - 2 * marg) / 2.0
    tpls = [T["valley_city_bazaar_a"], T["valley_city_bazaar_b"], T["valley_city_bazaar_c"]]
    for gx in range(3):
        for gy in range(2):
            hx = x0 + marg + (gx + 0.5) * cw + rng.uniform(-0.20, 0.20)
            hy = y0 + marg + (gy + 0.5) * cd + rng.uniform(-0.20, 0.20)
            yaw = 180.0 if gy == 1 else 0.0
            rng.choice(tpls).place(hx, hy, yaw=yaw, z=Z_BLOCK)


def _build_modern_block(city, T, C, rng, x0, y0, x1, y1):
    bw, bd = x1 - x0, y1 - y0
    marg = 1.6
    cw = (bw - 2 * marg) / 2.0
    cd = (bd - 2 * marg) / 2.0
    tpls = [T["valley_city_modern_ochre"], T["valley_city_modern_cream"],
            T["valley_city_modern_teal"], T["valley_city_modern_rose"]]
    for gx in range(2):
        for gy in range(2):
            hx = x0 + marg + (gx + 0.5) * cw + rng.uniform(-0.35, 0.35)
            hy = y0 + marg + (gy + 0.5) * cd + rng.uniform(-0.35, 0.35)
            # modern templates front = +Y; south row faces south (yaw 180), north row faces north (yaw 0)
            yaw = 180.0 if gy == 0 else 0.0
            rng.choice(tpls).place(hx, hy, yaw=yaw, z=Z_BLOCK)


def _build_civic_block(city, T, C, rng, x0, y0, x1, y1):
    cx = 0.5 * (x0 + x1)
    _flat(city, C["pave_slot"], x0 + 0.8, y0 + 0.8, x1 - 0.8, y0 + 15.5, Z_BLOCK)
    T["valley_city_civic"].place(cx, y0 + 20.0, yaw=0.0, z=Z_BLOCK)
    for i, seed in enumerate((31, 47)):
        T["valley_city_tree_pine_%d" % (i % 2)].place(
            x0 + 3.6 if i == 0 else x1 - 3.6, y0 + 8.5, yaw=seed, z=Z_BLOCK, scale=0.95)
    for x in (cx - 8.0, cx + 8.0):
        T["valley_city_bench"].place(x, y0 + 10.5, yaw=0.0, z=Z_BLOCK)



def _build_special_block(city, T, C, P, rng, kind, x0, y0, x1, y1):
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    if kind == "spawn_lobby":
        _flat(city, C["zone_lobby"], x0, y0, x1, y1, Z_BLOCK)
        # plaza paving pattern: cross paths + border
        _flat(city, C["pave"], x0 + 1.2, y0 + 1.2, x1 - 1.2, y0 + 2.0, Z_BLOCK + 0.002)
        _flat(city, C["pave"], x0 + 1.2, y1 - 2.0, x1 - 1.2, y1 - 1.2, Z_BLOCK + 0.002)
        _flat(city, C["pave"], x0 + 1.2, y0 + 1.2, x0 + 2.0, y1 - 1.2, Z_BLOCK + 0.002)
        _flat(city, C["pave"], x1 - 2.0, y0 + 1.2, x1 - 1.2, y1 - 1.2, Z_BLOCK + 0.002)
        _flat(city, C["pave_slot"], cx - 2.6, y0 + 1.5, cx + 2.6, y1 - 1.5, Z_BLOCK + 0.003)
        # ornate welcome arch (reused prop) facing south at block front
        tmp = Batch("_arch")
        pokhara_props.bazaar_arch(tmp, P, 0.0, 0.0, 0.0, 0.0, seed=4)
        _merge(city, tmp, cx, y0 + 4.2, Z_BLOCK)
        # timber info kiosk (north half)
        kx, ky, kz = cx, cy + 8.6, Z_BLOCK
        city.box((kx, ky, kz + 0.09), (5.4, 3.4, 0.18), C["stone"])
        for sx in (-2.45, 2.45):
            for sy in (-1.45, 1.45):
                city.box((kx + sx, ky + sy, kz + 1.45), (0.24, 0.24, 2.7), C["timber"])
        city.box((kx, ky - 1.30, kz + 1.05), (4.8, 0.26, 1.10), C["timber"])
        city.box((kx, ky - 1.30, kz + 1.65), (4.9, 0.36, 0.10), C["darkwood"])
        city.box((kx, ky + 1.35, kz + 1.35), (4.8, 0.20, 2.45), C["darkwood"])
        city.box((kx, ky - 0.2, kz + 0.98), (4.4, 2.5, 0.12), C["darkwood"])
        city.box((kx, ky, kz + 2.86), (5.8, 3.9, 0.16), C["tin"])
        city.cone((kx, ky, kz + 2.94), 4.25, 1.10, 1.15, C["roof_tile"], 4, 0.785398)
        city.box((kx, ky, kz + 4.14), (0.55, 0.55, 0.18), C["gold"])
        # readable signboard cards on the kiosk back wall facing south
        cards = ((C["awning_a"], -1.5), (C["awning_b"], 0.0), (C["awning_c"], 1.5))
        for hm, dx in cards:
            _sign_card(city, kx + dx, ky + 1.22, kz + 1.98, 1.25, 0.82, hm, C, lines=3)
        _sign_card(city, kx - 2.52, ky, kz + 2.25, 0.8, 1.0, C["awning_d"], C, lines=3)
        # 4 benches
        T["valley_city_bench"].place(cx - 7.5, cy + 1.5, yaw=90.0, z=Z_BLOCK)
        T["valley_city_bench"].place(cx + 7.5, cy + 1.5, yaw=-90.0, z=Z_BLOCK)
        T["valley_city_bench"].place(cx - 6.0, y0 + 6.5, yaw=180.0, z=Z_BLOCK)
        T["valley_city_bench"].place(cx + 6.0, y0 + 6.5, yaw=180.0, z=Z_BLOCK)
        # 8 emissive lantern bollards
        for bx, by in ((x0 + 9.0, y0 + 10.0), (x0 + 9.0, y1 - 10.0),
                       (x0 + 14.0, y1 - 3.2), (x1 - 14.0, y1 - 3.2),
                       (x1 - 9.0, y0 + 10.0), (x1 - 9.0, y1 - 10.0),
                       (x0 + 14.0, y0 + 3.2), (x1 - 14.0, y0 + 3.2)):
            T["valley_city_bollard"].place(bx, by, yaw=0.0, z=Z_BLOCK)
        for bx in (x0 + 4.0, x1 - 4.0):
            T["valley_city_shrub"].place(bx, y1 - 4.0, yaw=0.0, z=Z_BLOCK, scale=0.8)

    elif kind == "bike_car_rental":
        _flat(city, C["zone_rental"], x0, y0, x1, y1, Z_BLOCK)
        canx, cany = cx, cy + 5.0
        hx, hd = 13.0, 5.2
        z0 = Z_BLOCK
        for sx in (-12.0, -4.0, 4.0, 12.0):
            for sy in (-hd + 0.4, hd - 0.4):
                city.box((canx + sx, cany + sy, z0 + 2.4), (0.26, 0.26, 4.8), C["steel"])
        for sy in (-hd + 0.4, hd - 0.4):
            y = cany + sy
            _pbr_band(city, C["steel"], (canx - hx, y, z0 + 4.12), (canx + hx, y, z0 + 4.12), 0.14, 0.14)
            _pbr_band(city, C["steel"], (canx - hx, y, z0 + 4.78), (canx + hx, y, z0 + 4.78), 0.14, 0.14)
            for i in range(5):
                xa = canx - hx + i * (2 * hx / 5.0)
                xb = xa + hx / 5.0
                _pbr_band(city, C["steel"], (xa, y, z0 + 4.12), (xb, y, z0 + 4.78), 0.08, 0.08)
                _pbr_band(city, C["steel"], (xa, y, z0 + 4.78), (xb, y, z0 + 4.12), 0.08, 0.08)
        for i in range(14):
            px = canx - hx + 0.5 + i * ((2 * hx - 1.0) / 13.0)
            city.box((px, cany, z0 + 4.90), (0.10, 2 * hd + 0.8, 0.08), C["steel"])
        city.box((canx, cany, z0 + 5.00), (2 * hx + 0.9, 2 * hd + 1.1, 0.12), C["tin"])
        city.box((canx, cany, z0 + 5.09), (2 * hx + 0.5, 0.35, 0.10), C["steel"])
        _sign_card(city, canx - 8.0, cany - hd + 0.3, z0 + 3.78, 3.6, 0.72, C["awning_b"], C, lines=2)
        # striped bay markings + 4 cars in front of canopy
        bay_x = [cx - 7.5 + i * 5.0 for i in range(4)]
        for bi, bx in enumerate(bay_x):
            by0, by1 = y0 + 1.8, y0 + 12.2
            bw = 3.7
            for x, w in ((bx - bw / 2, 0.14), (bx + bw / 2, 0.14)):
                _flat(city, C["mark"], x - w / 2, by0, x + w / 2, by1, Z_BLOCK + 0.006)
            _flat(city, C["mark"], bx - bw / 2, by0, bx + bw / 2, by0 + 0.14, Z_BLOCK + 0.006)
            _flat(city, C["mark"], bx - bw / 2, by1 - 0.14, bx + bw / 2, by1, Z_BLOCK + 0.006)
            for k in range(5):
                sz = by0 + 1.4 + k * 1.9
                _flat(city, C["mark_y"] if k % 2 == 0 else C["mark"],
                      bx - bw / 2 + 0.25, sz, bx + bw / 2 - 0.25, sz + 0.55, Z_BLOCK + 0.004)
            car = T["valley_city_car"].place(bx, by0 + 5.6, yaw=90.0, z=Z_BLOCK)
            col = (C["car_red"], C["car_blue"], C["car_white"], C["car_teal"])[bi]
            if car.material_slots:
                car.material_slots[0].link = 'OBJECT'
                car.material_slots[0].material = col
        # 6 streetkit scooter/bicycle instances (headlamp material renamed valley_*)
        before = set(bpy.context.scene.objects)
        orig_mat = streetkit.mat
        try:
            def _sk_mat(name, color, rough=0.8, **kw):
                return _mat("valley_city_pbr_" + name, color, rough,
                            spec=kw.get("spec", 0.25), emit=kw.get("emit", 0.0),
                            nvar=0.0, bump=0.0)
            streetkit.mat = _sk_mat
            for i, sy in enumerate((y0 + 6.0, y0 + 9.0, y0 + 12.0, y0 + 15.0)):
                streetkit.scooter(city, x1 - 3.0, sy, 180.0,
                                  (P["canvas_red"], P["canvas_teal"], P["canvas_blue"], P["canvas_white"])[i],
                                  dark=P["rubber_dark"])
            for i, sy in enumerate((y0 + 7.5, y0 + 11.5)):
                streetkit.bicycle(city, x0 + 4.0, sy, 90.0,
                                  (P["canvas_blue"], P["canvas_red"])[i], dark=P["rubber_dark"])
        finally:
            streetkit.mat = orig_mat
        for ob in set(bpy.context.scene.objects) - before:
            if not ob.name.startswith("valley_city"):
                ob.name = "valley_city_" + ob.name

    elif kind == "chipledhunga_market":
        _flat(city, C["zone_market"], x0, y0, x1, y1, Z_BLOCK)
        z0 = Z_BLOCK
        hx0, hx1, hy0, hy1 = x0 + 5.0, x1 - 5.0, cy - 1.2, y1 - 5.5
        hcx, hw, hd = 0.5 * (hx0 + hx1), hx1 - hx0, hy1 - hy0
        hcy = 0.5 * (hy0 + hy1)
        # plinth + recessed ground core + upper floor
        city.box((hcx, hcy, z0 + 0.10), (hw + 0.8, hd + 0.8, 0.20), C["stone"])
        city.box((hcx, hcy + 1.8, z0 + 1.80), (hw - 0.4, hd - 3.6, 3.20), C["plaster_ochre"])
        city.box((hcx, hcy, z0 + 4.70), (hw, hd, 3.00), C["plaster_cream"])
        ncol = 8
        colx = [hx0 + 0.4 + i * ((hw - 0.8) / (ncol - 1)) for i in range(ncol)]
        for cx_ in colx:
            city.box((cx_, hy0 + 0.45, z0 + 1.80), (0.55, 0.55, 3.20), C["stone"])
            city.box((cx_, hy0 + 0.45, z0 + 3.50), (0.75, 0.75, 0.22), C["trim"])
        city.box((hcx, hy0 + 0.45, z0 + 3.28), (hw + 0.1, 0.50, 0.32), C["timber"])
        city.box((hcx, hcy, z0 + 3.22), (hw, hd, 0.14), C["darkwood"])
        awnings = (C["awning_a"], C["awning_b"], C["awning_c"], C["awning_d"])
        nbay = ncol - 1
        for i in range(nbay):
            bx = 0.5 * (colx[i] + colx[i + 1])
            bay_w = colx[i + 1] - colx[i] - 0.7
            # recessed stall: dark opening, counter, goods, cloth awning
            city.box((bx, hcy + 1.8 - (hd - 3.6) * 0.5 - 0.04, z0 + 1.75),
                     (bay_w, 0.10, 2.05), C["win_dark"])
            city.box((bx, hcy + 1.8 - (hd - 3.6) * 0.5 - 0.45, z0 + 1.02),
                     (bay_w, 0.70, 0.92), C["timber"])
            city.box((bx, hcy + 1.8 - (hd - 3.6) * 0.5 - 0.50, z0 + 1.52),
                     (bay_w * 0.8, 0.50, 0.18), awnings[(i + 1) % 4])
            city.box((bx, hy0 + 1.95, z0 + 2.86), (bay_w + 0.35, 1.85, 0.10), awnings[i % 4])
            city.box((bx, hy0 + 1.05, z0 + 2.74), (bay_w + 0.35, 0.09, 0.26), awnings[i % 4])
            # upper floor window with occasional lit pane
            wm = C["win_lit"] if (i * 7 + 3) % 5 < 2 else C["win_dark"]
            city.box((bx, hy0 - 0.04, z0 + 4.85), (bay_w * 0.68, 0.08, 1.40), C["timber"])
            city.box((bx, hy0 - 0.07, z0 + 4.85), (bay_w * 0.50, 0.07, 1.16), wm)
        # upper side/back windows
        for sx, fx in ((hx0, -1.0), (hx1, 1.0)):
            for i in range(3):
                wy = hy0 + 2.0 + i * ((hd - 4.0) / 2.0)
                wm = C["win_lit"] if (i + (1 if fx > 0 else 0)) % 3 == 0 else C["win_dark"]
                city.box((sx + fx * 0.03, wy, z0 + 4.85), (0.08, 1.35, 1.30), C["timber"])
                city.box((sx + fx * 0.06, wy, z0 + 4.85), (0.07, 1.10, 1.05), wm)
        for i in range(4):
            wx = hx0 + 2.5 + i * ((hw - 5.0) / 3.0)
            city.box((wx, hy1 + 0.03, z0 + 4.85), (1.35, 0.08, 1.30), C["timber"])
            city.box((wx, hy1 + 0.06, z0 + 4.85), (1.10, 0.07, 1.05),
                     C["win_lit"] if i == 1 else C["win_dark"])
        # fascia, sign card, roof
        city.box((hcx, hy0 - 0.10, z0 + 6.15), (hw + 0.2, 0.14, 0.46), C["darkwood"])
        _sign_card(city, hcx, hy0 - 0.20, z0 + 6.15, 6.8, 0.62, C["awning_a"], C, lines=2)
        city.box((hcx, hcy, z0 + 6.28), (hw + 1.4, hd + 1.4, 0.22), C["tin"])
        city.box((hcx, hcy, z0 + 6.55), (hw * 0.72, 0.5, 0.36), C["tin"])
        # two-tier carved stone fountain in south plaza
        fx, fy = hcx, y0 + 6.6
        _flat(city, C["stone"], fx - 3.6, fy - 3.6, fx + 3.6, fy + 3.6, Z_BLOCK + 0.004)
        city.cone((fx, fy, Z_BLOCK + 0.004), 3.05, 2.85, 0.50, C["stone"], 20)
        K.disc(city, C["water"], fx, fy, 2.62, 2.62, Z_BLOCK + 0.512, n=20)
        for k in range(16):
            a = 2 * math.pi * k / 16.0
            city.box((fx + 2.84 * math.cos(a), fy + 2.84 * math.sin(a), Z_BLOCK + 0.58),
                     (0.48, 0.86, 0.20), C["stone"], yaw=math.degrees(a))
        city.cone((fx, fy, Z_BLOCK + 0.50), 0.85, 0.62, 0.55, C["stone_dark"], 12)
        city.cone((fx, fy, Z_BLOCK + 1.05), 0.55, 0.42, 0.55, C["stone"], 12)
        city.cone((fx, fy, Z_BLOCK + 1.60), 1.62, 1.42, 0.28, C["stone"], 16)
        K.disc(city, C["water"], fx, fy, 1.30, 1.30, Z_BLOCK + 1.885, n=16)
        for k in range(12):
            a = 2 * math.pi * k / 12.0
            city.box((fx + 1.45 * math.cos(a), fy + 1.45 * math.sin(a), Z_BLOCK + 1.93),
                     (0.28, 0.72, 0.14), C["stone"], yaw=math.degrees(a))
        city.cone((fx, fy, Z_BLOCK + 1.88), 0.36, 0.24, 0.42, C["stone_dark"], 10)
        city.cone((fx, fy, Z_BLOCK + 2.30), 0.22, 0.16, 0.55, C["gold"], 10)
        # subtle jet cards: 5 thin crossed quads of pale reflective water
        for k in range(4):
            a = math.pi * k / 4.0
            dx, dy = 0.11 * math.cos(a), 0.11 * math.sin(a)
            bz0, bz1 = Z_BLOCK + 2.82, Z_BLOCK + 3.62
            _quad3(city, C["jet"], [
                (fx - dx - dy, fy - dy + dx, bz0), (fx + dx - dy, fy + dy + dx, bz0),
                (fx + dx + dy * 0.35, fy + dy - dx * 0.35, bz1),
                (fx - dx + dy * 0.35, fy - dy - dx * 0.35, bz1)])
        # 2 street carts + 2 planters
        pokhara_props.street_cart(city, P, fx - 8.8, y0 + 3.6, Z_BLOCK, 20.0, seed=5)
        pokhara_props.street_cart(city, P, fx + 8.9, y0 + 3.8, Z_BLOCK, 160.0, seed=12)
        for sx in (x0 + 2.6, x1 - 2.6):
            T["valley_city_shrub"].place(sx, y1 - 3.0, yaw=0.0, z=Z_BLOCK, scale=0.85)


# ------------------------------------------------------------------ roads, shore
def _dash_x(B, matl, x0, x1, y, z, dash=3.0, gap=3.0, w=0.16):
    x = x0
    while x + dash <= x1 + 1e-6:
        _flat(B, matl, x, y - w * 0.5, x + dash, y + w * 0.5, z)
        x += dash + gap


def _dash_y(B, matl, y0, y1, x, z, dash=3.0, gap=3.0, w=0.16):
    y = y0
    while y + dash <= y1 + 1e-6:
        _flat(B, matl, x - w * 0.5, y, x + w * 0.5, y + dash, z)
        y += dash + gap


def _zebra_x(B, matl, xc, y0, y1, z=0.065, band=3.0):
    y = y0 + 0.35
    while y + 0.55 <= y1 - 0.25:
        _flat(B, matl, xc - band * 0.5, y, xc + band * 0.5, y + 0.55, z)
        y += 1.10


def _zebra_y(B, matl, yc, x0, x1, z=0.065, band=3.0):
    x = x0 + 0.35
    while x + 0.55 <= x1 - 0.25:
        _flat(B, matl, x, yc - band * 0.5, x + 0.55, yc + band * 0.5, z)
        x += 1.10


def _gantry(B, C, cx, cy, yaw, panel, z=0.0):
    """Steel truss overhead directional gantry with emissive colour panel + text bars + chevrons."""
    g = Batch("_gantry")
    steel, text = C["steel"], C["sign_text"]
    for sx in (-6.5, 6.5):
        g.box((sx, 0, 0.25), (0.95, 0.95, 0.50), C["concrete"])
        g.box((sx, 0, 3.85), (0.30, 0.30, 7.40), steel)
    for zz in (6.60, 7.28):
        _pbr_band(g, steel, (-6.5, 0, zz), (6.5, 0, zz), 0.16, 0.16)
    for i in range(8):
        xa = -6.5 + i * 1.625
        xb = xa + 1.625
        _pbr_band(g, steel, (xa, 0, 6.60 if i % 2 == 0 else 7.28),
                  (xb, 0, 7.28 if i % 2 == 0 else 6.60), 0.08, 0.08)
    # sign assembly hanging under the truss, facing -Y
    g.box((0, -0.30, 5.55), (9.3, 0.16, 2.15), C["darkwood"])
    g.box((0, -0.42, 5.55), (8.9, 0.08, 1.82), panel)
    for zz in (4.69, 6.41):
        g.box((0, -0.47, zz), (8.9, 0.05, 0.10), text)
    for xx in (-4.40, 4.40):
        g.box((xx, -0.47, 5.55), (0.10, 0.05, 1.78), text)
    # text-like white bars (readable card layout) on the left 70%
    g.box((-1.95, -0.475, 6.02), (4.15, 0.06, 0.26), text)
    g.box((-2.85, -0.475, 5.57), (2.25, 0.06, 0.21), text)
    g.box((-0.90, -0.475, 5.57), (1.35, 0.06, 0.21), text)
    g.box((-3.05, -0.475, 5.16), (1.80, 0.06, 0.18), text)
    g.box((-1.45, -0.475, 5.16), (1.15, 0.06, 0.18), text)
    # double upward/forward chevron on the right
    for dz in (5.28, 5.82):
        _pbr_band(g, text, (2.28, -0.475, dz), (2.85, -0.475, dz + 0.44), 0.06, 0.20)
        _pbr_band(g, text, (2.85, -0.475, dz + 0.44), (3.42, -0.475, dz), 0.06, 0.20)
    _merge(B, g, cx, cy, z, yaw)


def _build_roads(city, C):
    K.quad(city, C["pave"], *L.CITY_SLAB, 0.052)
    cx0, cy0, cx1, cy1 = L.CITY_SLAB
    for i in range(len(L.CITY_COLS) - 1):
        K.quad(city, C["road"], L.CITY_COLS[i][1], cy0, L.CITY_COLS[i + 1][0], cy1, 0.056)
    for j in range(len(L.CITY_ROWS) - 1):
        K.quad(city, C["road"], cx0, L.CITY_ROWS[j][1], cx1, L.CITY_ROWS[j + 1][0], 0.058)
    # block perimeter kerbs (skip edges already kerbed by avenue)
    for x0, x1 in L.CITY_COLS:
        for y0, y1 in L.CITY_ROWS:
            if y0 != 58.0:
                _kerb(city, C["kerb"], x0, y0, x1, y0)
            if y1 != 38.0:
                _kerb(city, C["kerb"], x0, y1, x1, y1)
            _kerb(city, C["kerb"], x0, y0, x0, y1)
            _kerb(city, C["kerb"], x1, y0, x1, y1)
    # avenue
    ax0, ay0, ax1, ay1 = L.AVENUE
    K.quad(city, C["road"], ax0, ay0, ax1, ay1, 0.060)
    pcx, pcy, pr = L.PRITHVI_CHOWK
    for ya in (ay0, ay1):
        for xa, xb in ((ax0, 418.0), (424.0, 462.0), (468.0, 506.0),
                       (512.0, 550.0), (556.0, 614.0), (638.0, ax1)):
            _kerb(city, C["kerb"], xa, ya, xb, ya)
    _dash_x(city, C["mark"], ax0 + 2.0, 611.0, 0.5 * (ay0 + ay1), 0.064)
    _dash_x(city, C["mark"], 641.0, ax1 - 2.0, 0.5 * (ay0 + ay1), 0.064)
    for xc in (609.5, 643.0):
        for yy in (ay0 + 0.9, ay1 - 0.9):
            _flat(city, C["mark"], ax0 if xc < 620 else 638.0, yy - 0.09,
                  614.0 if xc < 620 else ax1, yy + 0.09, 0.063)
    # highways + kerbs
    bx0, by0, bx1, by1 = L.HIGHWAY_BAGLUNG
    K.quad(city, C["road"], bx0, by0, bx1, by1, 0.056)
    _kerb(city, C["kerb"], bx0, by0, bx0, by1)
    _kerb(city, C["kerb"], bx1, by0, bx1, by1)
    _dash_y(city, C["mark"], by0 + 2.0, by1 - 2.0, 0.5 * (bx0 + bx1), 0.060)
    for xx in (bx0 + 0.8, bx1 - 0.8):
        _flat(city, C["mark"], xx - 0.09, by0 + 1.0, xx + 0.09, by1 - 1.0, 0.0595)
    sx0, sy0, sx1, sy1 = L.HIGHWAY_SYANGJA
    K.quad(city, C["road"], sx0, sy0, sx1, sy1, 0.056)
    _kerb(city, C["kerb"], sx0, sy0, sx0, sy1 - 1.5)
    _kerb(city, C["kerb"], sx1, sy0, sx1, sy1 - 1.5)
    _dash_y(city, C["mark"], sy0 + 2.0, sy1 - 5.0, 0.5 * (sx0 + sx1), 0.060)
    for xx in (sx0 + 0.8, sx1 - 0.8):
        _flat(city, C["mark"], xx - 0.09, sy0 + 1.0, xx + 0.09, sy1 - 5.5, 0.0595)
    for i, (kx0, ky0, kx1, ky1) in enumerate(L.HIGHWAY_KATHMANDU):
        zr = 0.056 + 0.0004 * i
        K.quad(city, C["road"], kx0, ky0, kx1, ky1, zr)
        if (kx1 - kx0) >= (ky1 - ky0):
            _kerb(city, C["kerb"], kx0, ky0, kx1, ky0)
            _kerb(city, C["kerb"], kx0, ky1, kx1, ky1)
            _dash_x(city, C["mark"], kx0 + 2.0, kx1 - 2.0, 0.5 * (ky0 + ky1), zr + 0.004)
            for yy in (ky0 + 0.75, ky1 - 0.75):
                _flat(city, C["mark"], kx0 + 1.0, yy - 0.08, kx1 - 1.0, yy + 0.08, zr + 0.0035)
        else:
            _kerb(city, C["kerb"], kx0, ky0, kx0, ky1)
            _kerb(city, C["kerb"], kx1, ky0, kx1, ky1)
            _dash_y(city, C["mark"], ky0 + 2.0, ky1 - 2.0, 0.5 * (kx0 + kx1), zr + 0.004)
            for xx in (kx0 + 0.75, kx1 - 0.75):
                _flat(city, C["mark"], xx - 0.08, ky0 + 1.0, xx + 0.08, ky1 - 1.0, zr + 0.0035)
    # 3 steel overhead gantries with emissive colour sign panels + chevrons
    _gantry(city, C, 0.5 * (bx0 + bx1), 255.0, 0.0, C["sign_ochre"])
    _gantry(city, C, 0.5 * (sx0 + sx1), -25.0, 180.0, C["sign_green"])
    _gantry(city, C, 765.0, 48.0, -90.0, C["sign_blue"])


def _build_shore(shore, C):
    y0, y1, n = -268.0, -12.0, 16
    for i in range(n):
        ya = y0 + (y1 - y0) * i / n
        yb = y0 + (y1 - y0) * (i + 1) / n
        _quad3(shore, C["stone"], [(357.0, ya, 0.04), (359.6, ya, 0.58),
                                   (359.6, yb, 0.58), (357.0, yb, 0.04)])
        _quad3(shore, C["grass"], [(359.6, ya, 0.62), (362.4, ya, 0.56),
                                   (362.4, yb, 0.56), (359.6, yb, 0.62)])
    for i in range(13):
        yy = y0 + 8.0 + i * 20.5
        ww = 0.9 + 0.45 * math.sin(i * 2.3 + 0.4)
        shore.box((357.6 + 0.35 * math.sin(i * 1.7), yy, 0.20),
                  (1.5 + ww * 0.5, ww * 1.6, 0.75), C["stone_dark"], yaw=17.0 * i)


# ------------------------------------------------------------------ Bindhyabasini
_BX, _BY, _BRX, _BRY, _BH = L.BINDHYABASINI


def _bindhya_z(x, y):
    u, v = (x - _BX) / _BRX, (y - _BY) / _BRY
    r = math.hypot(u, v)
    if r >= 1.0:
        return -0.5
    t = max(0.0, (r - 0.16) / 0.84)
    f = 0.5 * (1.0 + math.cos(math.pi * t))
    q = f * 7.0
    fq = (math.floor(q) + min(1.0, (q - math.floor(q)) / 0.65) ** 1.4) / 7.0
    f = 0.55 * f + 0.45 * fq
    z = _BH * (max(0.0, f) ** 1.06)
    n = (0.45 * math.sin(x * 0.23 + 0.7) * math.cos(y * 0.19 - 0.4)
         + 0.25 * math.sin(x * 0.47 - y * 0.31 + 1.1))
    w = min(1.0, r / 0.25) * (1.0 - r)
    return min(float(_BH), max(0.0, z + n * 0.55 * w))


def _hill_mesh(B, matl, cx, cy, rx, ry, nrings, nseg, zfn):
    vs = [(cx, cy, zfn(cx, cy))]
    for i in range(1, nrings + 1):
        r = i / nrings
        for k in range(nseg):
            a = 2.0 * math.pi * k / nseg
            x = cx + rx * r * math.cos(a)
            y = cy + ry * r * math.sin(a)
            vs.append((x, y, -0.65 if i == nrings else zfn(x, y)))
    fs = []
    for k in range(nseg):
        fs.append((0, 1 + k, 1 + (k + 1) % nseg))
    for i in range(1, nrings):
        a0 = 1 + (i - 1) * nseg
        b0 = 1 + i * nseg
        for k in range(nseg):
            k2 = (k + 1) % nseg
            fs.append((a0 + k, b0 + k, b0 + k2, a0 + k2))
    _add(B, matl, vs, fs)


def _face_box(B, matl, cx, cy, side, lat, out, z, sw, sd, sh):
    if side == 0:
        B.box((cx + lat, cy + out, z), (sw, sd, sh), matl)
    elif side == 1:
        B.box((cx + out, cy - lat, z), (sd, sw, sh), matl)
    elif side == 2:
        B.box((cx - lat, cy - out, z), (sw, sd, sh), matl)
    else:
        B.box((cx - out, cy + lat, z), (sd, sw, sh), matl)


def _lattice_window(B, C, cx, cy, z, half, side, w, h):
    _face_box(B, C["timber"], cx, cy, side, 0.0, half + 0.03, z, w + 0.24, 0.12, h + 0.24)
    _face_box(B, C["win_dark"], cx, cy, side, 0.0, half + 0.07, z, w, 0.10, h)
    for dx in (-w * 0.28, 0.0, w * 0.28):
        _face_box(B, C["timber"], cx, cy, side, dx, half + 0.11, z, 0.09, 0.07, h)
    for dz in (-h * 0.25, h * 0.25):
        _face_box(B, C["timber"], cx, cy, side, 0.0, half + 0.11, z + dz, w, 0.07, 0.09)


def _prayer_cord(name, span, sag, C, P, nflags=10):
    b = Batch(name)
    rope = P["rope"]
    cols = (C["flag_blue"], C["flag_white"], C["flag_red"], C["flag_green"], C["flag_gold"])
    nseg = 8
    pts = [(span * i / nseg, 0.0, -sag * 4.0 * (i / nseg) * (1.0 - i / nseg))
           for i in range(nseg + 1)]
    for a, c in zip(pts, pts[1:]):
        _pbr_band(b, rope, a, c, 0.05, 0.05)
    for k in range(nflags):
        t = (k + 0.8) / (nflags + 0.6)
        b.box((span * t, 0.0, -sag * 4.0 * t * (1.0 - t) - 0.24),
              (0.42, 0.035, 0.36), cols[k % 5])
    return _freeze(name, b)


def _build_bindhyabasini(city, T, C, P, rng):
    bx, by, brx, bry, bh = L.BINDHYABASINI
    _hill_mesh(city, C["hill"], bx, by, brx, bry, 11, 40, _bindhya_z)

    # continuous south stone staircase with cheek walls + landings
    y_start, y_end = by - bry + 1.8, by - 6.0
    sx = bx
    nstep = 26
    prev_top = 0.10
    for i in range(nstep):
        ya = y_start + (y_end - y_start) * i / nstep
        yb = y_start + (y_end - y_start) * (i + 1) / nstep
        yc = 0.5 * (ya + yb)
        ztop = max(prev_top + 0.08, _bindhya_z(sx, yb) + 0.12)
        zbot = 0.0 if i == 0 else prev_top - 0.30
        city.box((sx, yc, 0.5 * (ztop + zbot)), (6.2, (yb - ya) + 0.04, ztop - zbot),
                 C["stone"])
        prev_top = ztop
    for side in (-1, 1):
        wx = sx + side * 3.25
        for i in range(14):
            ya = y_start + (y_end - y_start) * i / 14
            yb = y_start + (y_end - y_start) * (i + 1) / 14
            yc = 0.5 * (ya + yb)
            ztop = _bindhya_z(sx, yc) + 0.72
            zbot = min(_bindhya_z(wx, ya), _bindhya_z(wx, yb), _bindhya_z(sx, yc)) - 1.1
            city.box((wx, yc, 0.5 * (ztop + zbot)), (0.52, (yb - ya) + 0.05, ztop - zbot),
                     C["stone_dark"])
            city.box((wx, yc, ztop + 0.07), (0.68, (yb - ya) + 0.08, 0.14), C["stone"])
    for frac in (0.34, 0.67):
        ly = y_start + (y_end - y_start) * frac
        lt = _bindhya_z(sx, ly) + 0.24
        city.box((sx, ly, lt - 0.20), (8.2, 2.6, 0.40), C["stone"])
    city.box((sx, y_end + 0.9, _bindhya_z(sx, y_end) - 0.06), (9.2, 3.2, 0.36), C["stone"])

    # 3-tier carved pagoda on the plateau (Tal Barahi proportions)
    pz = _bindhya_z(bx, by)
    city.box((bx, by, pz - 0.55), (10.6, 10.6, 1.10), C["stone"])
    city.box((bx, by, pz + 0.14), (7.8, 7.8, 0.28), C["stone_dark"])
    zt = pz + 0.28
    z1b = zt
    h1, half1 = 2.80, 2.50
    city.box((bx, by, z1b + h1 * 0.5), (2 * half1, 2 * half1, h1), C["white"])
    city.box((bx, by, z1b + 0.17), (2 * half1 + 0.36, 2 * half1 + 0.36, 0.34), C["stone_dark"])
    for s in range(4):
        _lattice_window(city, C, bx, by, z1b + 1.50, half1, s, 1.35, 1.85)
    rf = {"slate": C["roof_red"], "tile": C["roof_tile"], "timber": C["timber"],
          "gold": C["gold"], "brass": C["brass"], "white": C["white"], "stone": C["stone"],
          "wood": C["timber"], "dark": C["darkwood"], "red": C["roof_red"]}
    try:
        from tal_barahi import _roof as _tb_roof
    except Exception:
        _tb_roof = None
    zr1 = z1b + h1
    z2b = zr1 + 1.30
    hr1 = (5.00, 1.95, 1.45, 0.28, 0.55, 1.64, 5)
    if _tb_roof is not None:
        _tb_roof(city, city, rf, bx, by, zr1, *hr1[:6], n_struts=hr1[6])
    else:
        city.cone((bx, by, zr1), 5.0, 1.9, 1.45, C["roof_red"], 4, 0.785398)
    h2, half2 = 2.15, 1.68
    city.box((bx, by, z2b + h2 * 0.5), (2 * half2, 2 * half2, h2), C["white"])
    for s in range(4):
        _lattice_window(city, C, bx, by, z2b + 1.10, half2, s, 0.95, 1.35)
    zr2 = z2b + h2
    z3b = zr2 + 0.95
    hr2 = (3.55, 1.22, 1.15, 0.24, 0.44, 1.02, 4)
    if _tb_roof is not None:
        _tb_roof(city, city, rf, bx, by, zr2, *hr2[:6], n_struts=hr2[6])
    else:
        city.cone((bx, by, zr2), 3.55, 1.35, 1.15, C["roof_red"], 4, 0.785398)
    h3, half3 = 1.85, 1.05
    city.box((bx, by, z3b + h3 * 0.5), (2 * half3, 2 * half3, h3), C["white"])
    for s in range(4):
        _lattice_window(city, C, bx, by, z3b + 1.00, half3, s, 0.62, 1.00)
    zr3 = z3b + h3
    hr3 = (2.25, 0.44, 1.00, 0.20, 0.36, 0.36, 3)
    if _tb_roof is not None:
        _tb_roof(city, city, rf, bx, by, zr3, *hr3[:6], n_struts=hr3[6])
    else:
        city.cone((bx, by, zr3), 2.25, 0.42, 1.00, C["roof_red"], 4, 0.785398)
    zf = zr3 + 1.00 + 0.12
    city.cone((bx, by, zf), 0.62, 0.46, 0.20, C["gold"], 10)
    city.cone((bx, by, zf + 0.20), 0.46, 0.28, 0.55, C["brass"], 10)
    city.cone((bx, by, zf + 0.75), 0.42, 0.10, 1.25, C["gold"], 10)
    city.cone((bx, by, zf + 1.55), 0.26, 0.30, 0.10, C["brass"], 10)
    city.cone((bx, by, zf + 1.65), 0.20, 0.01, 0.60, C["gold"], 8)

    # bell rack (west of top landing)
    rack_x, rack_y = bx - 9.0, by - 4.4
    gz = min(_bindhya_z(rack_x - 1.5, rack_y), _bindhya_z(rack_x + 1.5, rack_y)) - 0.15
    for dx in (-1.5, 1.5):
        city.box((rack_x + dx, rack_y, gz + 1.35), (0.22, 0.22, 2.70), C["timber"])
    city.box((rack_x, rack_y, gz + 2.62), (3.9, 0.24, 0.22), C["darkwood"])
    city.cone((rack_x, rack_y, gz + 2.84), 2.2, 1.0, 0.45, C["roof_tile"], 4, 0.785398)
    for dx in (-0.95, 0.0, 0.95):
        city.cone((rack_x + dx, rack_y, gz + 1.78), 0.18, 0.09, 0.30, C["brass"], 8)
        city.box((rack_x + dx, rack_y, gz + 2.48), (0.05, 0.05, 0.26), C["brass"])
        city.box((rack_x + dx, rack_y, gz + 1.72), (0.07, 0.07, 0.14), C["darkwood"])

    # brass lamp rail with butter lamps (east of landing)
    rail_x, rail_y = bx + 7.6, by - 4.6
    rgz = min(_bindhya_z(rail_x, rail_y - 1.5), _bindhya_z(rail_x, rail_y + 1.5)) - 0.12
    for dy in (-1.5, 1.5):
        city.box((rail_x, rail_y + dy, rgz + 0.62), (0.20, 0.20, 1.32), C["timber"])
    city.box((rail_x, rail_y, rgz + 1.22), (0.18, 3.3, 0.14), C["brass"])
    for k in range(6):
        ly = rail_y - 1.25 + k * 0.5
        city.cone((rail_x, ly, rgz + 1.29), 0.10, 0.13, 0.12, C["brass"], 8)
        city.cone((rail_x, ly, rgz + 1.41), 0.065, 0.015, 0.16, C["butter"], 6)

    # prayer-flag poles + sagging cords registered for lifelib sway
    poles = ((bx - 8.0, by - 7.4), (bx + 8.0, by - 7.4),
             (bx - 12.5, by - 11.5), (bx + 12.5, by - 11.5))
    gz_list = [_bindhya_z(px, py) for px, py in poles]
    top_a = max(gz_list[0], gz_list[1]) + 5.2
    for i in (0, 1):
        px, py = poles[i]
        g = gz_list[i] - 0.2
        city.box((px, py, 0.5 * (g + top_a)), (0.16, 0.16, top_a - g), C["timber"])
        city.cone((px, py, top_a), 0.14, 0.0, 0.42, C["gold"], 6)
        city.box((px, py, g + 0.18), (0.52, 0.52, 0.36), C["stone_dark"])
    top_b = max(gz_list[2], gz_list[3]) + 6.0
    for i in (2, 3):
        px, py = poles[i]
        g = gz_list[i] - 0.2
        city.box((px, py, 0.5 * (g + top_b)), (0.16, 0.16, top_b - g), C["timber"])
        city.cone((px, py, top_b), 0.14, 0.0, 0.42, C["gold"], 6)
        city.box((px, py, g + 0.18), (0.52, 0.52, 0.36), C["stone_dark"])
    cord_a = _prayer_cord("valley_city_flag_cord_a", 16.0, 1.7, C, P, nflags=11)
    cord_b = _prayer_cord("valley_city_flag_cord_b", 25.0, 1.8, C, P, nflags=16)
    ob_a = cord_a.place(poles[0][0], poles[0][1], yaw=0.0, z=top_a, name="valley_city_flag_cord_a")
    ob_b = cord_b.place(poles[2][0], poles[2][1], yaw=0.0, z=top_b, name="valley_city_flag_cord_b")
    bpy.context.view_layer.update()
    lifelib.register(ob_a, "sway", amp=2.2, freq=0.42, axis="y", gust=0.6, phase=0.3, seed=11)
    lifelib.register(ob_b, "sway", amp=1.9, freq=0.36, axis="y", gust=0.6, phase=1.7, seed=23)

    # clustered broadleaf/pine Template instances on the flanks (avoid south stair corridor)
    names_bl = ("valley_city_tree_bl_0", "valley_city_tree_bl_1")
    names_pn = ("valley_city_tree_pine_0", "valley_city_tree_pine_1")
    k = 0
    for ring, r in enumerate((0.50, 0.70)):
        for i in range(10):
            ang = math.radians(-68.0 + 316.0 * (i + 0.5) / 10.0)
            x = bx + brx * r * math.cos(ang)
            y = by + bry * r * math.sin(ang)
            if abs(x - bx) < 6.2 and y < by + 2.0:
                continue
            z = _bindhya_z(x, y) - 0.12
            use_pine = (k % 3 == 0)
            tpl_name = (names_pn if use_pine else names_bl)[k % 2]
            T[tpl_name].place(x, y, yaw=rng.uniform(0.0, 360.0), z=z,
                              scale=rng.uniform(0.78, 1.12))
            k += 1
    for i in range(6):
        ang = math.radians(-64.0 + 308.0 * (i + 0.5) / 6.0)
        x = bx + brx * 0.82 * math.cos(ang)
        y = by + bry * 0.82 * math.sin(ang)
        if abs(x - bx) < 6.2 and y < by + 2.0:
            continue
        T["valley_city_shrub"].place(x, y, yaw=rng.uniform(0.0, 360.0),
                                     z=_bindhya_z(x, y) - 0.08, scale=rng.uniform(0.7, 1.0))


# ------------------------------------------------------------------ Prithvi Chowk
def _build_prithvi_chowk(city, T, C, P, rng):
    cx, cy, r = L.PRITHVI_CHOWK
    nseg = 40
    for k in range(nseg):
        a = 2.0 * math.pi * k / nseg
        bx = cx + (r - 0.28) * math.cos(a)
        by = cy + (r - 0.28) * math.sin(a)
        city.box((bx, by, 0.060 + 0.13),
                 (2.0 * math.pi * (r - 0.28) / nseg + 0.04, 0.44, 0.26),
                 C["kerb"], yaw=math.degrees(a) + 90.0)
    K.disc(city, C["concrete"], cx, cy, r - 0.34, r - 0.34, 0.072, n=nseg)
    K.disc(city, C["grass"], cx, cy, 10.4, 10.4, 0.084, n=36)
    K.disc(city, C["stone"], cx, cy, 4.7, 4.7, 0.094, n=24)
    # stepped plinth -> white dome -> harmika -> brass/gold spire
    city.cone((cx, cy, 0.10), 4.40, 4.20, 0.34, C["stone"], 20)
    city.cone((cx, cy, 0.44), 3.65, 3.45, 0.34, C["stone_dark"], 20)
    city.cone((cx, cy, 0.78), 2.85, 2.62, 0.32, C["stone"], 20)
    K.dome(city, C["white"], cx, cy, 2.18, 2.18, 2.15, z0=1.10, rings=6, seg=18)
    city.box((cx, cy, 3.66), (1.55, 1.55, 0.84), C["white"])
    city.box((cx, cy, 3.29), (1.78, 1.78, 0.12), C["gold"])
    city.box((cx, cy, 4.07), (1.78, 1.78, 0.12), C["gold"])
    z = 4.13
    city.cone((cx, cy, z), 0.62, 0.50, 0.16, C["gold"], 12)
    z += 0.16
    city.cone((cx, cy, z), 0.52, 0.42, 0.18, C["brass"], 12)
    z += 0.18
    for rr0, rr1, hh in ((0.44, 0.34, 0.22), (0.36, 0.30, 0.18),
                         (0.32, 0.24, 0.18), (0.28, 0.12, 1.20)):
        city.cone((cx, cy, z), rr0, rr1, hh, C["gold"] if hh != 0.18 else C["brass"], 10)
        z += hh + (0.015 if hh < 1.0 else 0.0)
    city.cone((cx, cy, z), 0.16, 0.02, 0.55, C["brass"], 8)
    # four brass butter lamps on the first step ring
    for k in range(4):
        a = math.pi * 0.5 * k + math.pi * 0.25
        lx, ly = cx + 3.92 * math.cos(a), cy + 3.92 * math.sin(a)
        city.cone((lx, ly, 0.44), 0.24, 0.20, 0.10, C["brass"], 8)
        city.cone((lx, ly, 0.54), 0.10, 0.08, 0.42, C["brass"], 8)
        city.cone((lx, ly, 0.96), 0.17, 0.20, 0.11, C["brass"], 8)
        city.cone((lx, ly, 1.07), 0.08, 0.012, 0.24, C["butter"], 6)
    # shrubs on the grass ring
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0 + 0.3
        T["valley_city_shrub"].place(cx + 8.5 * math.cos(a), cy + 8.5 * math.sin(a),
                                     yaw=math.degrees(a), z=0.085,
                                     scale=rng.uniform(0.72, 0.95))
    # 4 zebra crossings on avenue / highway approaches, all outside r=13
    ax0, ay0, ax1, ay1 = L.AVENUE
    sx0, sy0, sx1, sy1 = L.HIGHWAY_SYANGJA
    _zebra_x(city, C["mark"], 608.0, ay0 + 0.55, ay1 - 0.55, z=0.066)
    _zebra_x(city, C["mark"], 644.0, ay0 + 0.55, ay1 - 0.55, z=0.066)
    _zebra_y(city, C["mark"], 29.5, sx0 + 0.45, sx1 - 0.45, z=0.066)
    _zebra_y(city, C["mark"], 20.0, sx0 + 0.45, sx1 - 0.45, z=0.066)


# ------------------------------------------------------------------ Kahun Danda
_KX, _KY, _KRX, _KRY, _KH = L.KAHUN_DANDA


def _kahun_z(x, y):
    u, v = (x - _KX) / _KRX, (y - _KY) / _KRY
    r = math.hypot(u, v)
    if r >= 1.0:
        return -0.65
    t = max(0.0, 1.0 - r)
    ridge = 0.88 + 0.12 * math.exp(-((u * 1.5) ** 2 + (v * 2.2) ** 2))
    n = (0.52 * math.sin(x * 0.045 + 0.3) * math.cos(y * 0.09 - 0.2)
         + 0.30 * math.sin(x * 0.10 - y * 0.16 + 1.2)
         + 0.18 * math.cos(x * 0.19 + y * 0.22 - 0.5))
    w = t * min(1.0, r * 4.0)
    z = _KH * (t ** 1.25) * ridge + n * 3.2 * w
    return max(0.0, min(_KH, z))


def _build_kahun(city, C):
    cx, cy, rx, ry, h = L.KAHUN_DANDA
    _hill_mesh(city, C["hill"], cx, cy, rx, ry, 12, 52, _kahun_z)
    zt = _kahun_z(cx, cy)
    stone, dark, steel = C["stone"], C["stone_dark"], C["steel"]
    # hilltop viewpoint tower silhouette
    city.box((cx, cy, zt + 0.10), (5.4, 5.4, 0.50), stone)
    city.box((cx, cy, zt + 0.55), (4.5, 4.5, 0.40), dark)
    for sx in (-1.75, 1.75):
        for sy in (-1.75, 1.75):
            city.box((cx + sx, cy + sy, zt + 4.05), (0.34, 0.34, 6.60), steel)
    for dx, dy, sxx, syy in ((0.0, -1.75, 4.0, 0.14), (0.0, 1.75, 4.0, 0.14),
                              (-1.75, 0.0, 0.14, 4.0), (1.75, 0.0, 0.14, 4.0)):
        city.box((cx + dx, cy + dy, zt + 4.15), (sxx, syy, 0.14), steel)
    city.box((cx, cy, zt + 7.46), (5.2, 5.2, 0.22), C["timber"])
    for dx, dy, sxx, syy in ((0.0, -2.45, 5.0, 0.10), (0.0, 2.45, 5.0, 0.10),
                              (-2.45, 0.0, 0.10, 5.0), (2.45, 0.0, 0.10, 5.0)):
        city.box((cx + dx, cy + dy, zt + 8.28), (sxx, syy, 0.12), C["darkwood"])
    for sx in (-2.45, -0.82, 0.82, 2.45):
        for sy in (-2.45, 2.45):
            city.box((cx + sx, cy + sy, zt + 7.94), (0.10, 0.10, 0.74), C["darkwood"])
    for sy in (-1.15, 1.15):
        for sx in (-2.45, 2.45):
            city.box((cx + sx, cy + sy, zt + 7.94), (0.10, 0.10, 0.74), C["darkwood"])
    for sx in (-1.35, 1.35):
        for sy in (-1.35, 1.35):
            city.box((cx + sx, cy + sy, zt + 8.82), (0.24, 0.24, 2.50), C["timber"])
    city.box((cx, cy, zt + 10.05), (4.7, 4.7, 0.16), dark)
    city.cone((cx, cy, zt + 10.05), 3.15, 0.12, 1.75, C["roof_slate"], 4, 0.785398)
    city.box((cx, cy, zt + 9.55), (0.30, 0.30, 0.42), C["butter"])
    city.cone((cx, cy, zt + 11.80), 0.16, 0.0, 0.55, C["gold"], 6)


# ------------------------------------------------------------------ Bus Park
def _build_buspark(B, T, C, P, rng):
    x0, y0, x1, y1 = L.BUS_PARK
    ax0, ay0, ax1, ay1 = L.AVENUE
    lane_x0, lane_x1 = 596.0, 604.0
    # access lane from the avenue to the park
    K.quad(B, C["road"], lane_x0, ay1, lane_x1, y0, 0.059)
    _dash_y(B, C["mark"], ay1 + 2.0, y0 - 2.0, 0.5 * (lane_x0 + lane_x1), 0.063,
            dash=2.6, gap=2.6, w=0.14)
    for xx in (lane_x0 - 0.13, lane_x1 + 0.13):
        _kerb(B, C["kerb"], xx, y0 - 12.0, xx, y0)
    # paved park slab + perimeter kerbs with south entry gap
    _flat(B, C["pave_slot"], x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, 0.056)
    _kerb(B, C["kerb"], x0, y1, x1, y1)
    _kerb(B, C["kerb"], x0, y0, x0, y1)
    _kerb(B, C["kerb"], x1, y0, x1, y1)
    _kerb(B, C["kerb"], x0, y0, lane_x0 - 0.6, y0)
    _kerb(B, C["kerb"], lane_x1 + 0.6, y0, x1, y0)
    _dash_y(B, C["mark_y"], y0 + 1.6, 282.0, 600.0, 0.063, dash=2.2, gap=2.2, w=0.14)
    # six striped coach bays along the north edge
    bay_x0, bay_w = 592.2, 4.6
    for i in range(7):
        xb = bay_x0 + i * bay_w
        _flat(B, C["mark"], xb - 0.08, 283.5, xb + 0.08, 296.2, 0.064)
    _flat(B, C["mark"], bay_x0 - 0.08, 283.42, bay_x0 + 6 * bay_w + 0.08, 283.58, 0.064)
    _flat(B, C["mark"], bay_x0 - 0.08, 296.12, bay_x0 + 6 * bay_w + 0.08, 296.28, 0.064)
    for i in range(6):
        bx = bay_x0 + (i + 0.5) * bay_w
        _flat(B, C["mark_y"], bx - 1.25, 284.0, bx + 1.25, 284.55, 0.064)
        for k in range(2):
            sx0 = bx - 1.55 + k * 1.55
            _quad3(B, C["mark_y"], [
                (sx0, 285.0, 0.064), (sx0 + 0.42, 285.0, 0.064),
                (sx0 + 0.82, 285.95, 0.064), (sx0 + 0.40, 285.95, 0.064)])
    # six detailed tourist coaches instanced from one Template
    for i in range(6):
        T["valley_city_coach"].place(bay_x0 + (i + 0.5) * bay_w, 290.4,
                                     yaw=-90.0, z=Z_BLOCK)
    # passenger shelter + ticket booth
    pokhara_props.bus_shelter(B, P, 583.4, 268.0, 0.056, 90.0, seed=2)
    tx, ty, z = 626.5, 266.0, 0.056
    B.box((tx, ty, z + 0.10), (3.8, 3.4, 0.20), C["stone"])
    B.box((tx, ty, z + 1.55), (3.1, 2.7, 2.70), C["plaster_teal"])
    B.box((tx, ty, z + 2.96), (3.5, 3.1, 0.18), C["trim"])
    B.box((tx, ty - 1.37, z + 1.75), (2.2, 0.10, 1.05), C["win_dark"])
    B.box((tx, ty - 1.42, z + 2.30), (2.4, 0.10, 0.12), C["timber"])
    B.box((tx, ty - 1.42, z + 1.20), (2.4, 0.10, 0.12), C["timber"])
    B.box((tx, ty - 1.50, z + 1.20), (2.5, 0.62, 0.10), C["timber"])
    B.box((tx - 1.58, ty + 0.35, z + 1.62), (0.08, 1.42, 1.02), C["timber"])
    B.box((tx - 1.61, ty + 0.35, z + 1.62), (0.07, 1.14, 0.78), C["win_dark"])
    B.box((tx + 0.02, ty + 1.37, z + 0.95), (0.85, 0.10, 1.70), C["darkwood"])
    B.box((tx, ty, z + 3.08), (4.2, 3.8, 0.14), C["tin"])
    B.box((tx - 0.40, ty + 0.05, z + 3.56), (1.9, 0.80, 0.16), C["sign_green"])
    _sign_card(B, tx, ty - 1.38, z + 2.48, 2.5, 0.62, C["awning_a"], C, lines=2)
    # entry signboard on timber posts
    _sign_card(B, 590.0, y0 + 0.55, 2.10, 3.0, 0.80, C["awning_b"], C, lines=2)
    for px in (588.7, 591.3):
        B.box((px, y0 + 0.63, 1.15), (0.18, 0.18, 2.30), C["timber"])
    # two entry bollards flanking the access lane
    T["valley_city_bollard"].place(lane_x0 - 0.9, y0 + 1.5, z=Z_BLOCK)
    T["valley_city_bollard"].place(lane_x1 + 0.9, y0 + 1.5, z=Z_BLOCK)


# ------------------------------------------------------------------ city + build
def _build_city(city, T, C, P, rng):
    for ci, (x0, x1) in enumerate(L.CITY_COLS):
        for ri, (y0, y1) in enumerate(L.CITY_ROWS):
            key = (ci, ri)
            if key in L.CITY_SPECIAL_BLOCKS:
                _build_special_block(city, T, C, P, rng, L.CITY_SPECIAL_BLOCKS[key],
                                     x0, y0, x1, y1)
            elif key in L.OLD_BAZAAR_BLOCKS:
                _build_bazaar_block(city, T, C, rng, x0, y0, x1, y1)
            elif key == (4, 1):
                _build_civic_block(city, T, C, rng, x0, y0, x1, y1)
            else:
                _build_modern_block(city, T, C, rng, x0, y0, x1, y1)
    # 12 streetlights along the avenue (south + north pavement strips)
    for i, x in enumerate((374.0, 412.0, 450.0, 488.0, 526.0, 564.0)):
        T["valley_city_streetlight"].place(x, 40.5, yaw=90.0, z=0.052)
    for i, x in enumerate((392.0, 430.0, 468.0, 506.0, 544.0, 582.0)):
        T["valley_city_streetlight"].place(x, 55.5, yaw=-90.0, z=0.052)


def build(M):
    rng = random.Random(2026)
    C, P, G = _materials(M)
    T = _build_templates(C, P, G)

    plane("valley_land_east", *L.LAND_EAST[:4], L.LAND_EAST[4], C["grass"])
    plane("valley_land_north", *L.LAND_NORTH[:4], L.LAND_NORTH[4], C["grass"])

    city = Batch("valley_city")
    bus = Batch("valley_buspark")
    shore = Batch("valley_shore")

    _build_roads(city, C)
    _build_city(city, T, C, P, rng)
    _build_prithvi_chowk(city, T, C, P, rng)
    _build_bindhyabasini(city, T, C, P, rng)
    _build_kahun(city, C)
    _build_buspark(bus, T, C, P, rng)
    _build_shore(shore, C)

    city.build()
    bus.build()
    shore.build()

