"""Real-3D Seti River gorge, bridges, zipline, Devi's Falls & Gupteshwor Cave.

Wave 3 of the Pokhara real-3D conversion. All materials are `valley_*` (existing raw
materials are upgraded in place with procedural PBR node trees; new ones are created
locally and cached in the `M` dict). Geometry stays strictly inside the Seti bank
envelope `river_x(y) +/- (river_half(y) + RIVER_BANK_W) in [655.9, 724.1]`.
"""
import math
import random

import bpy

import lifelib
import sets as _sets
from sets import Batch, mat, emit_mat, hexcol
from townkit import Template

from . import valley_kit as K, valley_layout as L

# ------------------------------------------------------------------ small helpers


def _quad3d(B, matl, p0, p1, p2, p3):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend((p0, p1, p2, p3))
    fs.append((o, o + 1, o + 2, o + 3))


def _bar(B, matl, p0, p1, w=0.22, h=0.22):
    """Axis-aligned-section rectangular bar connecting 3D endpoints p0 and p1."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    ax, ay, az = dx / ln, dy / ln, dz / ln
    if abs(az) > 0.99:
        rx, ry, rz = 0.0, 1.0, 0.0
    else:
        rx, ry, rz = 0.0, 0.0, 1.0
    bx, by, bz = ay * rz - az * ry, az * rx - ax * rz, ax * ry - ay * rx
    bl = math.sqrt(bx * bx + by * by + bz * bz)
    bx, by, bz = bx / bl, by / bl, bz / bl
    ux, uy, uz = by * az - bz * ay, bz * ax - bx * az, bx * ay - by * ax
    hw, hh = w * 0.5, h * 0.5
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend((
        (p0[0] - bx * hw - ux * hh, p0[1] - by * hw - uy * hh, p0[2] - bz * hw - uz * hh),
        (p0[0] + bx * hw - ux * hh, p0[1] + by * hw - uy * hh, p0[2] + bz * hw - uz * hh),
        (p1[0] + bx * hw - ux * hh, p1[1] + by * hw - uy * hh, p1[2] + bz * hw - uz * hh),
        (p1[0] - bx * hw - ux * hh, p1[1] - by * hw - uy * hh, p1[2] - bz * hw - uz * hh),
        (p0[0] - bx * hw + ux * hh, p0[1] - by * hw + uy * hh, p0[2] - bz * hw + uz * hh),
        (p0[0] + bx * hw + ux * hh, p0[1] + by * hw + uy * hh, p0[2] + bz * hw + uz * hh),
        (p1[0] + bx * hw + ux * hh, p1[1] + by * hw + uy * hh, p1[2] + bz * hw + uz * hh),
        (p1[0] - bx * hw + ux * hh, p1[1] - by * hw + uy * hh, p1[2] - bz * hw + uz * hh),
    ))
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fs.append(tuple(o + i for i in f))


def _col(hexstr, k=1.0, a=1.0):
    c = hexcol(hexstr)
    return (min(1.0, c[0] * k), min(1.0, c[1] * k), min(1.0, c[2] * k), a)


def _set_b(b, names, val):
    for n in names:
        try:
            if n in b.inputs:
                b.inputs[n].default_value = val
                return True
        except Exception:
            pass
    return False


def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m, False
    return mat(name, "#808080", 0.8, 0.0, 0.15), True


def _start_nodes(m):
    """Reset a material to one Principled BSDF + Output; caller adds the rest."""
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    Lk = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    Lk(b.outputs["BSDF"], out.inputs["Surface"])
    return nt, Lk, b, out


def _mixc(nt, Lk, blend, fac, c1, c2):
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = blend
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = fac
    else:
        Lk(fac, mx.inputs[0])
    if isinstance(c1, (tuple, list)):
        mx.inputs[6].default_value = c1
    else:
        Lk(c1, mx.inputs[6])
    if isinstance(c2, (tuple, list)):
        mx.inputs[7].default_value = c2
    else:
        Lk(c2, mx.inputs[7])
    return mx.outputs[2]


def _ramp(nt, stops, interp="LINEAR"):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], stops[0][1]
    els[1].position, els[1].color = stops[-1][0], stops[-1][1]
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = col
    return r


def _map(nt, Lk, src, fmin, fmax, tmin=0.0, tmax=1.0):
    mr = nt.nodes.new("ShaderNodeMapRange")
    try:
        mr.clamp = True
    except Exception:
        pass
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    if src is not None:
        if isinstance(src, (int, float)):
            mr.inputs["Value"].default_value = src
        else:
            Lk(src, mr.inputs["Value"])
    return mr.outputs["Result"]


def _noise(nt, Lk, vec, scale, detail=3.0, rough=0.55, dist=0.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    try:
        n.inputs["Distortion"].default_value = dist
    except Exception:
        pass
    if vec is not None:
        Lk(vec, n.inputs["Vector"])
    return n


def _wave(nt, Lk, vec, scale, direction="Z", dist=1.5, detail=3.0, dscale=1.0):
    w = nt.nodes.new("ShaderNodeTexWave")
    try:
        w.wave_type = "BANDS"
        w.bands_direction = direction
    except Exception:
        pass
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = dist
    w.inputs["Detail"].default_value = detail
    if "Detail Scale" in w.inputs:
        w.inputs["Detail Scale"].default_value = dscale
    if vec is not None:
        Lk(vec, w.inputs["Vector"])
    return w


def _bump(nt, Lk, b, height, strength=0.35, dist=0.05):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = dist
    if isinstance(height, (int, float)):
        bp.inputs["Height"].default_value = height
    else:
        Lk(height, bp.inputs["Height"])
    Lk(bp.outputs["Normal"], b.inputs["Normal"])
    return bp


def _blended(m):
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass


def _scroll_tick(m, node_name, comp, speed):
    """Register a lifelib tick driving a Mapping node Location component ("v = speed * t")."""
    mp = m.node_tree.nodes.get(node_name) if (m and m.use_nodes) else None
    if mp is None:
        return
    inp = mp.inputs["Location"]

    def _tick(t, inp=inp, comp=comp, speed=speed):
        v = [0.0, 0.0, 0.0]
        v[comp] = speed * float(t)
        inp.default_value = v

    lifelib.register_tick(_tick)


# ------------------------------------------------------------------ materials (valley_* only)


def _mk_cliff(m, base, moss_top):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    Lk(obj, sep.inputs[0])
    wv = _wave(nt, Lk, obj, 2.15, "Z", dist=2.4, detail=4.0, dscale=1.1)
    wr = _ramp(nt, [(0.00, _col(base, 0.48)), (0.24, _col(base, 0.72)),
                    (0.44, _col(base, 1.20)), (0.60, _col(base, 0.62)),
                    (0.78, _col(base, 1.32)), (1.0, _col(base, 0.90))])
    Lk(wv.outputs["Fac"], wr.inputs[0])
    n1 = _noise(nt, Lk, obj, 0.42, 4.0, 0.62)
    mr = _ramp(nt, [(0.25, (0.62, 0.60, 0.56, 1)), (0.75, (1.16, 1.14, 1.08, 1))])
    Lk(n1.outputs["Fac"], mr.inputs[0])
    col = _mixc(nt, Lk, "MULTIPLY", 1.0, wr.outputs[0], mr.outputs[0])
    n2 = _noise(nt, Lk, obj, 7.0, 3.0, 0.60)
    gr = _ramp(nt, [(0.30, (0.74, 0.74, 0.72, 1)), (0.70, (1.06, 1.06, 1.04, 1))])
    Lk(n2.outputs["Fac"], gr.inputs[0])
    col = _mixc(nt, Lk, "MULTIPLY", 1.0, col, gr.outputs[0])
    wet = _map(nt, Lk, sep.outputs["Z"], 0.18, 0.82, 1.0, 0.0)
    col = _mixc(nt, Lk, "MIX", wet, col, (0.018, 0.030, 0.030, 1))
    if moss_top:
        mf = _map(nt, Lk, sep.outputs["Z"], 0.74, 0.89, 0.0, 1.0)
        mn = _noise(nt, Lk, obj, 2.6, 4.0, 0.60)
        mm = _ramp(nt, [(0.34, (0.09, 0.13, 0.05, 1)), (0.62, (0.20, 0.28, 0.10, 1)),
                        (0.82, (0.42, 0.40, 0.20, 1))])
        Lk(mn.outputs["Fac"], mm.inputs[0])
        col = _mixc(nt, Lk, "MIX", mf, col, mm.outputs[0])
    Lk(col, b.inputs["Base Color"])
    rn = _noise(nt, Lk, obj, 1.4, 3.0, 0.5)
    dry = _map(nt, Lk, rn.outputs["Fac"], 0.3, 0.7, 0.68, 0.96)
    rf = nt.nodes.new("ShaderNodeMix")
    rf.data_type = "FLOAT"
    Lk(wet, rf.inputs[0])
    Lk(dry, rf.inputs[2])
    rf.inputs[3].default_value = 0.24
    Lk(rf.outputs[0], b.inputs["Roughness"])
    _set_b(b, ("Specular IOR Level", "Specular"), 0.32)
    _set_b(b, ("Metallic",), 0.0)
    _bump(nt, Lk, b, n2.outputs["Fac"], 0.42, 0.055)
    K.apply_displacement(m, n1.outputs["Fac"], scale=0.75, midlevel=0.42)
    return m


def _mk_surface(m, base, rlo, rhi, bump=0.30, nscale=3.0, mscale=0.7, spec=0.14,
                metallic=0.0, wet_z=None, rust=None, hammer=None):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    n1 = _noise(nt, Lk, obj, mscale, 4.0, 0.6)
    r1 = _ramp(nt, [(0.26, _col(base, 0.72)), (0.50, _col(base, 1.0)), (0.76, _col(base, 1.22))])
    Lk(n1.outputs["Fac"], r1.inputs[0])
    col = r1.outputs[0]
    n2 = _noise(nt, Lk, obj, nscale, 3.0, 0.58)
    if rust is not None:
        rp = rust
        rn = _noise(nt, Lk, obj, 0.85, 4.0, 0.65, 0.2)
        rf = _map(nt, Lk, rn.outputs["Fac"], 0.56, 0.74, 0.0, 1.0)
        col = _mixc(nt, Lk, "MIX", rf, col, _col(rp))
    if wet_z is not None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        Lk(obj, sep.inputs[0])
        wf = _map(nt, Lk, sep.outputs["Z"], max(0.02, wet_z - 0.45), wet_z + 0.25, 1.0, 0.0)
        col = _mixc(nt, Lk, "MIX", wf, col, _col(base, 0.34))
    Lk(col, b.inputs["Base Color"])
    rv = _map(nt, Lk, n2.outputs["Fac"], 0.3, 0.7, rlo, rhi)
    Lk(rv, b.inputs["Roughness"])
    _set_b(b, ("Specular IOR Level", "Specular"), spec)
    _set_b(b, ("Metallic",), metallic)
    hs = hammer if hammer is not None else n2.outputs["Fac"]
    _bump(nt, Lk, b, hs, bump, 0.045)
    return m


def _mk_wood(m, base):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.45, 5.5, 5.5)
    Lk(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = _noise(nt, Lk, mp.outputs["Vector"], 1.25, 4.0, 0.6, 0.35)
    r1 = _ramp(nt, [(0.28, _col(base, 0.62)), (0.52, _col(base, 1.0)), (0.78, _col(base, 1.26))])
    Lk(n1.outputs["Fac"], r1.inputs[0])
    Lk(r1.outputs[0], b.inputs["Base Color"])
    n2 = _noise(nt, Lk, mp.outputs["Vector"], 4.2, 3.0, 0.55)
    rv = _map(nt, Lk, n2.outputs["Fac"], 0.3, 0.7, 0.58, 0.84)
    Lk(rv, b.inputs["Roughness"])
    _set_b(b, ("Specular IOR Level", "Specular"), 0.20)
    _set_b(b, ("Metallic",), 0.0)
    _bump(nt, Lk, b, n2.outputs["Fac"], 0.45, 0.035)
    return m


def _mk_water(m, deep, mid, light, rlo, rhi, spec, emit, map_name, mscale,
              nscale, bump=0.30, emission_hex=None):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = map_name
    mp.label = map_name
    mp.inputs["Scale"].default_value = mscale
    Lk(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = _noise(nt, Lk, mp.outputs["Vector"], nscale, 4.0, 0.56, 0.35)
    r = _ramp(nt, [(0.30, _col(deep)), (0.52, _col(mid)), (0.72, _col(light)),
                   (0.86, _col("#cfe6e4"))])
    Lk(n1.outputs["Fac"], r.inputs[0])
    Lk(r.outputs[0], b.inputs["Base Color"])
    n2 = _noise(nt, Lk, mp.outputs["Vector"], nscale * 2.7, 3.0, 0.6)
    rv = _map(nt, Lk, n2.outputs["Fac"], 0.3, 0.7, rlo, rhi)
    Lk(rv, b.inputs["Roughness"])
    _set_b(b, ("Specular IOR Level", "Specular"), spec)
    _set_b(b, ("Metallic",), 0.0)
    _set_b(b, ("Emission Color", "Emission"), _col(emission_hex or mid))
    _set_b(b, ("Emission Strength",), emit * _sets.EMIT_GAIN)
    _bump(nt, Lk, b, n2.outputs["Fac"], bump, 0.04)
    return m


def _mk_waterfall_sheet(m):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Curtain UVs: u across left->right, v top->bottom. Route v into Z so the
    # WaterfallUV Location.z scroll tick (-0.85*t) pulls streaks downward.
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    Lk(tc.outputs["UV"], sep_uv.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    Lk(sep_uv.outputs["X"], comb.inputs["X"])
    comb.inputs["Y"].default_value = 0.5
    Lk(sep_uv.outputs["Y"], comb.inputs["Z"])
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "WaterfallUV"
    mp.label = "WaterfallUV"
    # Stretched noise: high frequency across u, low along v -> long falling streaks.
    mp.inputs["Scale"].default_value = (8.5, 1.0, 1.15)
    Lk(comb.outputs[0], mp.inputs["Vector"])
    n = _noise(nt, Lk, mp.outputs["Vector"], 1.0, 4.0, 0.58, 0.35)
    n2 = _noise(nt, Lk, mp.outputs["Vector"], 2.7, 3.0, 0.62, 0.15)
    r = _ramp(nt, [(0.30, _col("#3d8390")), (0.52, _col("#9fd1d4")),
                   (0.70, _col("#eaf7f7")), (0.86, _col("#ffffff"))])
    Lk(n.outputs["Fac"], r.inputs[0])
    Lk(r.outputs[0], b.inputs["Base Color"])
    _set_b(b, ("Roughness",), 0.20)
    _set_b(b, ("Specular IOR Level", "Specular"), 0.80)
    _set_b(b, ("Emission Color", "Emission"), _col("#bfe6e6"))
    _set_b(b, ("Emission Strength",), 0.16 * _sets.EMIT_GAIN)
    _bump(nt, Lk, b, n.outputs["Fac"], 0.30, 0.025)

    # Streaky gaps in the falling water + soft fade at sheet edges/top/bottom.
    streak = _map(nt, Lk, n.outputs["Fac"], 0.36, 0.64, 0.14, 0.92)
    fine = _map(nt, Lk, n2.outputs["Fac"], 0.30, 0.68, 0.45, 1.0)
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    Lk(sep_uv.outputs["X"], mu.inputs[0])
    mu.inputs[1].default_value = math.pi
    su = nt.nodes.new("ShaderNodeMath")
    su.operation = "SINE"
    Lk(mu.outputs[0], su.inputs[0])
    ef_u = _map(nt, Lk, su.outputs[0], 0.0, 0.30, 0.0, 1.0)
    mv = nt.nodes.new("ShaderNodeMath")
    mv.operation = "MULTIPLY"
    Lk(sep_uv.outputs["Y"], mv.inputs[0])
    mv.inputs[1].default_value = math.pi
    sv = nt.nodes.new("ShaderNodeMath")
    sv.operation = "SINE"
    Lk(mv.outputs[0], sv.inputs[0])
    ef_v = _map(nt, Lk, sv.outputs[0], 0.0, 0.16, 0.0, 1.0)
    a1 = nt.nodes.new("ShaderNodeMath")
    a1.operation = "MULTIPLY"
    Lk(streak, a1.inputs[0])
    Lk(fine, a1.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    Lk(a1.outputs[0], a2.inputs[0])
    Lk(ef_u, a2.inputs[1])
    a3 = nt.nodes.new("ShaderNodeMath")
    a3.operation = "MULTIPLY"
    Lk(a2.outputs[0], a3.inputs[0])
    Lk(ef_v, a3.inputs[1])
    Lk(a3.outputs[0], b.inputs["Alpha"])
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    _blended(m)
    m["no_haze"] = True
    return m


def _mk_river_edge(m):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    Lk(tc.outputs["UV"], sep_uv.inputs[0])
    obj = tc.outputs["Object"]
    n_patch = _noise(nt, Lk, obj, 1.8, 4.0, 0.62, 0.45)
    n_fine = _noise(nt, Lk, obj, 7.0, 3.0, 0.60, 0.20)
    r = _ramp(nt, [(0.32, _col("#1c474d")), (0.46, _col("#5a9096")),
                   (0.58, _col("#d3e9e6")), (0.74, _col("#f2fbf8"))])
    Lk(n_patch.outputs["Fac"], r.inputs[0])
    Lk(r.outputs[0], b.inputs["Base Color"])
    _set_b(b, ("Roughness",), 0.55)
    _set_b(b, ("Specular IOR Level", "Specular"), 0.30)
    _set_b(b, ("Emission Color", "Emission"), _col("#d8ece8"))
    _set_b(b, ("Emission Strength",), 0.12 * _sets.EMIT_GAIN)
    _bump(nt, Lk, b, n_fine.outputs["Fac"], 0.24, 0.018)
    # u=0 river side (fade in), u=1 cliff side (tucked under the wet wall).
    u_fade = _map(nt, Lk, sep_uv.outputs["X"], 0.0, 0.55, 0.0, 1.0)
    a_lace = _map(nt, Lk, n_patch.outputs["Fac"], 0.34, 0.66, 0.0, 0.90)
    a_fine = _map(nt, Lk, n_fine.outputs["Fac"], 0.28, 0.64, 0.20, 1.0)
    am = nt.nodes.new("ShaderNodeMath")
    am.operation = "MULTIPLY"
    Lk(a_lace, am.inputs[0])
    Lk(a_fine, am.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    Lk(am.outputs[0], a2.inputs[0])
    Lk(u_fade, a2.inputs[1])
    Lk(a2.outputs[0], b.inputs["Alpha"])
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    _blended(m)
    m["no_haze"] = True
    return m


def _mk_mist_card(m):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    Lk = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _col("#e6f2f0")
    em.inputs["Strength"].default_value = 0.92 * _sets.EMIT_GAIN
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    Lk(mix.outputs[0], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = "DISTANCE"
    Lk(tc.outputs["UV"], vm.inputs[0])
    vm.inputs[1].default_value = (0.5, 0.5, 0.5)
    fade = _map(nt, Lk, vm.outputs["Value"], 0.48, 0.12, 0.0, 1.0)
    n = _noise(nt, Lk, tc.outputs["Object"], 1.4, 3.0, 0.55)
    wisp = _map(nt, Lk, n.outputs["Fac"], 0.30, 0.72, 0.40, 1.0)
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    Lk(fade, m1.inputs[0])
    Lk(wisp, m1.inputs[1])
    a1 = nt.nodes.new("ShaderNodeMath")
    a1.operation = "MULTIPLY"
    Lk(m1.outputs[0], a1.inputs[0])
    a1.inputs[1].default_value = 0.72
    Lk(a1.outputs[0], mix.inputs[0])
    Lk(tr.outputs[0], mix.inputs[1])
    Lk(em.outputs[0], mix.inputs[2])
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    _blended(m)
    m["no_haze"] = True
    return m


def _mk_cloth(m, base):
    if m.get("g_gorge"):
        return m
    m["g_gorge"] = True
    nt, Lk, b, out = _start_nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    n1 = _noise(nt, Lk, obj, 14.0, 2.0, 0.5)
    r = _ramp(nt, [(0.3, _col(base, 0.84)), (0.7, _col(base, 1.12))])
    Lk(n1.outputs["Fac"], r.inputs[0])
    Lk(r.outputs[0], b.inputs["Base Color"])
    rv = _map(nt, Lk, n1.outputs["Fac"], 0.3, 0.7, 0.78, 0.88)
    Lk(rv, b.inputs["Roughness"])
    _set_b(b, ("Specular IOR Level", "Specular"), 0.20)
    _set_b(b, ("Metallic",), 0.0)
    _bump(nt, Lk, b, n1.outputs["Fac"], 0.12, 0.02)
    return m


def _emit_lamp(name, color, strength):
    m = bpy.data.materials.get(name)
    if m is None:
        m = emit_mat(name, color, strength)
    return m


def _ensure_materials(M):
    """Upgrade existing raw valley_* materials in place and create new valley_* ones."""
    cliff = _mk_cliff(M["cliff"], "#5a554e", moss_top=True)
    cliff_face = _mk_cliff(M["cliff_face"], "#2e2a26", moss_top=False)
    stone = _mk_surface(M["stone"], "#8c8578", 0.72, 0.94, bump=0.40, nscale=5.5,
                        mscale=0.65, spec=0.14, wet_z=0.55)
    plinth = _mk_surface(M["plinth"], "#c6bda9", 0.74, 0.92, bump=0.22, nscale=6.0,
                         mscale=0.8, spec=0.12, rust=None)
    road = _mk_surface(M["road"], "#383b40", 0.58, 0.90, bump=0.34, nscale=6.5,
                       mscale=0.9, spec=0.20, rust=None)
    timber = _mk_wood(M["timber"], "#5a3a20")
    timber_dark = _mk_wood(M["timber_dark"], "#382512")
    gold = _mk_surface(M["gold"], "#deb048", 0.24, 0.42, bump=0.14, nscale=5.0,
                       mscale=1.0, spec=0.80, metallic=0.90, hammer=0.5)
    white = _mk_surface(M["wall_white"], "#e0dbd0", 0.78, 0.92, bump=0.18, nscale=5.5,
                        mscale=0.9, spec=0.12, rust=None)
    pole = _mk_surface(M["pole"], "#5c5c5c", 0.42, 0.62, bump=0.16, nscale=4.5,
                       mscale=0.9, spec=0.45, metallic=0.55, rust="#6a4a34")
    rail = _mk_surface(M["bridge_rail"], "#b8b2a4", 0.40, 0.60, bump=0.16, nscale=4.5,
                       mscale=0.9, spec=0.40, metallic=0.35, rust="#7a5c46")
    cave = _mk_surface(M["cave"], "#090b0e", 0.94, 0.99, bump=0.25, nscale=3.5,
                       mscale=1.2, spec=0.02, rust=None)
    for k, h in (("flag_red", "#c0392b"), ("flag_blue", "#2d6fa8"), ("flag_gold", "#d9a531"),
                 ("flag_green", "#3f8a4d"), ("flag_orange", "#d8792d")):
        _mk_cloth(M[k], h)

    river = _mk_water(M["river"], "#19505f", "#2d6f7e", "#5fa3ad", 0.14, 0.32, 0.72, 0.04,
                      "RiverFlow", (1.7, -0.42, 1.0), 1.15, bump=0.32)
    pool = _mk_water(M["pool"], "#071c23", "#0f3540", "#2d6a72", 0.16, 0.28, 0.70, 0.02,
                     "PoolRipple", (1.2, 1.2, 1.0), 1.6, bump=0.26)
    fall = _mk_water(M["fall"], "#5b9fa8", "#c4e4e6", "#f4fcfc", 0.18, 0.32, 0.80, 0.16,
                     "FallCore", (2.6, 1.0, 0.35), 1.7, bump=0.34, emission_hex="#d2eff0")
    foam_m = M["foam"]
    if not foam_m.get("g_gorge"):
        foam_m["g_gorge"] = True
        nt, Lk, b, out = _start_nodes(foam_m)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        obj = tc.outputs["Object"]
        n_patch = _noise(nt, Lk, obj, 1.5, 4.0, 0.62, 0.45)
        n_fine = _noise(nt, Lk, obj, 6.5, 3.0, 0.60, 0.20)
        r = _ramp(nt, [(0.30, _col("#8fb8b7")), (0.52, _col("#d9ece8")),
                       (0.74, _col("#f4fbf9"))])
        Lk(n_patch.outputs["Fac"], r.inputs[0])
        Lk(r.outputs[0], b.inputs["Base Color"])
        _set_b(b, ("Roughness",), 0.62)
        _set_b(b, ("Specular IOR Level", "Specular"), 0.28)
        _set_b(b, ("Metallic",), 0.0)
        _set_b(b, ("Emission Color", "Emission"), _col("#dff0ec"))
        _set_b(b, ("Emission Strength",), 0.20 * _sets.EMIT_GAIN)
        _bump(nt, Lk, b, n_fine.outputs["Fac"], 0.26, 0.018)
        # Lacy froth: patch density broken up by fine bubble noise + alpha holes.
        a_patch = _map(nt, Lk, n_patch.outputs["Fac"], 0.38, 0.68, 0.0, 0.86)
        a_fine = _map(nt, Lk, n_fine.outputs["Fac"], 0.28, 0.64, 0.10, 1.0)
        amul = nt.nodes.new("ShaderNodeMath")
        amul.operation = "MULTIPLY"
        Lk(a_patch, amul.inputs[0])
        Lk(a_fine, amul.inputs[1])
        Lk(amul.outputs[0], b.inputs["Alpha"])
        try:
            foam_m.use_backface_culling = False
        except Exception:
            pass
        _blended(foam_m)
        foam_m["no_haze"] = True

    # ---- new valley_* materials (cached in M)
    def _new(key, name):
        if key not in M:
            m, _ = _new_mat(name)
            M[key] = m
        return M[key]

    M["moss"] = _mk_surface(_new("moss", "valley_moss_lip"), "#556b35", 0.86, 0.97,
                            bump=0.38, nscale=6.5, mscale=2.2, spec=0.10, rust=None)
    M["concrete"] = _mk_surface(_new("concrete", "valley_concrete"), "#8a867e", 0.78, 0.94,
                                bump=0.28, nscale=5.0, mscale=0.7, spec=0.12, rust=None)
    M["steel"] = _mk_surface(_new("steel", "valley_steel"), "#4a5058", 0.38, 0.58,
                             bump=0.20, nscale=5.0, mscale=1.0, spec=0.50,
                             metallic=0.62, rust="#6b4b36")
    M["cable"] = _mk_surface(_new("cable", "valley_cable"), "#3b4046", 0.44, 0.62,
                             bump=0.20, nscale=8.0, mscale=1.5, spec=0.50,
                             metallic=0.55, rust="#5d4a3a")
    M["waterfall"] = _mk_waterfall_sheet(_new("waterfall", "valley_waterfall_sheet"))
    M["river_edge"] = _mk_river_edge(_new("river_edge", "valley_river_edge"))
    M["mist"] = _mk_mist_card(_new("mist", "valley_mist_card"))
    M["lamp_warm"] = _emit_lamp("valley_lamp_warm", "#ffc878", 3.2)
    return {
        "river": river, "pool": pool, "fall": fall,
        "cliff": cliff, "cliff_face": cliff_face, "moss": M["moss"],
    }


# ------------------------------------------------------------------ geometry helpers

_UNIT_ROD_MESH = None


def _rod_mesh(mat_):
    """Shared unit box (0.05 x 0.05 x 1.0, base at z=0) for instanced suspender rods."""
    global _UNIT_ROD_MESH
    if _UNIT_ROD_MESH is not None:
        return _UNIT_ROD_MESH
    me = bpy.data.meshes.new("valley_suspender_rod")
    v = [(-0.025, -0.025, 0.0), (0.025, -0.025, 0.0), (0.025, 0.025, 0.0), (-0.025, 0.025, 0.0),
         (-0.025, -0.025, 1.0), (0.025, -0.025, 1.0), (0.025, 0.025, 1.0), (-0.025, 0.025, 1.0)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.materials.append(mat_)
    me.update()
    _UNIT_ROD_MESH = me
    return me


def _link_mesh(ob, shadow=False):
    try:
        ob.visible_shadow = shadow
    except Exception:
        pass
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _mesh_obj(name, verts, faces, mats, uvs=None, smooth=False, shadow=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    if uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                uvl.data[li].uv = uvs[vi]
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.update()
    ob = bpy.data.objects.new(name, me)
    return _link_mesh(ob, shadow=shadow)


def _rock_mesh(name, mat_, seed, seg=24, rings=10):
    """Smooth noise-displaced boulder mesh (shared datablock), roughly unit radius."""
    verts = [(0.0, 0.0, 1.0)]
    ring_v = []
    phi0 = 0.25
    for r in range(rings):
        phi = phi0 + (math.pi - 2.0 * phi0) * r / (rings - 1)
        sp, cp = math.sin(phi), math.cos(phi)
        for i in range(seg):
            th = 2.0 * math.pi * i / seg
            rad = (1.0 + 0.105 * math.sin(3.0 * th + seed * 1.7 + phi * 1.3)
                   + 0.055 * math.cos(2.0 * phi + seed + 2.0 * th))
            zz = cp * (1.0 + 0.05 * sp * sp * math.sin(2.0 * th + seed + phi * 1.7))
            verts.append((rad * sp * math.cos(th), rad * sp * math.sin(th), zz))
            ring_v.append((r + 1) / float(rings + 1))
    verts.append((0.0, 0.0, -1.0))
    ring_v.append(1.0)
    bot_pole = len(verts) - 1
    ring0 = 1
    ring_last = 1 + (rings - 1) * seg
    faces = []
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((0, ring0 + i, ring0 + j))
    for r in range(rings - 1):
        a0 = 1 + r * seg
        b0 = a0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((a0 + i, b0 + i, b0 + j, a0 + j))
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((ring_last + i, bot_pole, ring_last + j))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat_)
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        angs = []
        for vi in poly.vertices:
            angs.append(math.atan2(verts[vi][1], verts[vi][0])
                        if 0 < vi < bot_pole else None)
        known = [a for a in angs if a is not None]
        ref = known[0] if known else 0.0
        for k, a in enumerate(angs):
            if a is not None:
                while a - ref > math.pi:
                    a -= 2.0 * math.pi
                while a - ref < -math.pi:
                    a += 2.0 * math.pi
                angs[k] = a
        mean = sum(a for a in angs if a is not None) / max(1, len(known))
        for li, vi, a in zip(poly.loop_indices, poly.vertices, angs):
            u = 0.5 + (mean if a is None else a) / (2.0 * math.pi)
            v = 0.0 if vi == 0 else ring_v[vi - 1]
            uvl.data[li].uv = (u, v)
        poly.use_smooth = True
    me.update()
    return me


def _place_mesh(me, name, x, y, z, s=1.0, yaw=0.0, scale=None, shadow=False):
    ob = bpy.data.objects.new(name, me)
    ob.location = (x, y, z)
    ob.rotation_euler = (0.0, 0.0, math.radians(yaw))
    if scale is not None:
        ob.scale = scale
    else:
        ob.scale = (s, s, s)
    return _link_mesh(ob, shadow=shadow)


def _card_mesh(name, mat_, w, h):
    """Unit-UV quad card centered at origin in the XZ plane (mist cards)."""
    hw, hh = w * 0.5, h * 0.5
    verts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    return _mesh_obj(name, verts, [(0, 1, 2, 3)], [mat_], uvs=uvs, shadow=False)


# ------------------------------------------------------------------ Seti gorge canyon walls

_BANK_W = L.RIVER_BANK_W

# (outward offset from water edge, z, x-wobble amp, z-wobble amp)
# Offsets are measured outward from the water edge; the rim/skirt stay exactly at
# RIVER_BANK_W so every vertex stays inside the bank envelope.
_CANYON_PROFILE = (
    (0.00, -0.30, 0.000, 0.000),   # P0 submerged wall foot
    (0.12, 0.075, 0.020, 0.000),   # P1 waterline
    (0.55, 0.30, 0.100, 0.030),    # P2 lower stratum
    (0.92, 0.34, 0.120, 0.030),    # P3 ledge shelf 1
    (0.80, 0.58, 0.120, 0.030),    # P4 recessed overhang band
    (1.45, 0.63, 0.160, 0.030),    # P5 ledge shelf 2
    (1.30, 0.79, 0.140, 0.025),    # P6 recessed overhang band 2
    (2.60, 0.84, 0.220, 0.020),    # P7 upper slope
    (4.10, 0.88, 0.100, 0.012),    # P8 rim inner
    (4.50, 0.90, 0.000, 0.000),    # P9 rim outer (bank envelope edge)
    (4.50, -1.50, 0.000, 0.000),   # P10 outer cliff skirt bottom
)
_CANYON_STRIP_MATS = ("cliff", "cliff", "cliff", "cliff_face", "cliff",
                      "cliff_face", "cliff", "cliff", "moss", "cliff_face")


def _canyon_wob(y, k):
    return (math.sin(y * 0.17 + k * 1.9) + 0.55 * math.sin(y * 0.43 + k * 0.7)
            + 0.30 * math.sin(y * 0.91 + k * 2.7))


def _canyon_station(y):
    """Return (west_pts, east_pts) profile vertices for one y station."""
    cx, h = L.river_x(y), L.river_half(y)
    out = []
    for side in (-1.0, 1.0):
        pts = []
        for pi, (off, z, aw, az) in enumerate(_CANYON_PROFILE):
            if aw == 0.0 and az == 0.0:
                o, zz = off, z
            else:
                o = off + aw * _canyon_wob(y + pi * 3.7, pi + side)
                o = max(0.02, min(_BANK_W - 0.015, o))
                zz = z + az * 0.6 * _canyon_wob(y * 1.3 + pi * 5.1, pi * 1.3 - side)
            x = cx + side * (h + o)
            pts.append((x, y, zz))
        out.append(pts)
    return out[0], out[1]


def _build_canyon(B, M, rocks):
    ys = []
    y = L.RIVER_Y1
    while y > L.RIVER_Y0 + 1e-6:
        ys.append(y)
        y -= 2.5
    ys.append(L.RIVER_Y0)
    stations = [_canyon_station(y) for y in ys]

    for k in range(len(ys) - 1):
        aw, ae = stations[k]
        bw, be = stations[k + 1]
        for i, mname in enumerate(_CANYON_STRIP_MATS):
            matl = M[mname]
            # West bank (normal points inward/up with A_i,A_j,B_j,B_i)
            _quad3d(B, matl, aw[i], aw[i + 1], bw[i + 1], bw[i])
            # East bank (reversed winding)
            _quad3d(B, matl, ae[i], be[i], be[i + 1], ae[i + 1])

    # Instanced rock outcrops on the rim and inner ledges (strictly inside the envelope).
    ri = 0
    y = 326.0
    while y > -512.0:
        side = 1.0 if int(y) % 2 == 0 else -1.0
        s = 0.52 + 0.30 * (0.5 + 0.5 * math.sin(y * 0.21 + 0.9))
        cx, h = L.river_x(y), L.river_half(y)
        # keep the rock's full noise radius inside river_x +/- (half + BANK_W)
        off = max(0.2, _BANK_W - 1.62 * s - 0.04)
        rx = cx + side * (h + off)
        me = rocks[ri % len(rocks)]
        _place_mesh(me, "valley_rim_rock_%d" % ri, rx, y, 0.90 + 0.42 * s,
                    scale=(s * 1.15, s, s * 0.9), yaw=17.0 * ri)
        ri += 1
        y -= 61.0
    y = 300.0
    while y > -505.0:
        side = -1.0 if int(y) % 2 == 0 else 1.0
        s = 0.40 + 0.24 * (0.5 + 0.5 * math.sin(y * 0.37 + 2.2))
        cx, h = L.river_x(y), L.river_half(y)
        off = 0.95 + 0.30 * (0.5 + 0.5 * math.sin(y * 0.19))
        rx = cx + side * (h + off)
        me = rocks[ri % len(rocks)]
        _place_mesh(me, "valley_wall_rock_%d" % ri, rx, y, 0.43 + 0.10 * math.sin(y),
                    scale=(s * 1.25, s, s * 0.8), yaw=23.0 * ri)
        ri += 1
        y -= 47.0


# ------------------------------------------------------------------ river water, rapids & boulders


def _foam_ribbon(Bw, M, y_north, y_south, frac, width, n=4, dz=0.0):
    zf = 0.082 + dz
    rows = []
    for i in range(n + 1):
        t = i / float(n)
        y = y_north + (y_south - y_north) * t
        cx, h = L.river_x(y), L.river_half(y)
        fr = max(-0.78, min(0.78, frac + 0.08 * math.sin(t * 5.0 + y_north * 0.11)))
        xc = cx + fr * h
        w = width * (0.55 + 0.45 * math.sin(t * math.pi))
        w = min(w, 0.72 * h)
        rows.append(((xc - w * 0.5, y, zf), (xc + w * 0.5, y, zf)))
    for i in range(n):
        ln, rn = rows[i]
        ls, rs = rows[i + 1]
        _quad3d(Bw, M["foam"], ln, ls, rs, rn)


def _river_edge_obj(M, ys):
    """UV-faded foam/wet strips hugging both banks (u=0 river, u=1 tucked under cliff)."""
    verts, uvs, faces = [], [], []
    z = 0.0735
    for k in range(len(ys) - 1):
        ya, yb = ys[k], ys[k + 1]
        cxa, ha = L.river_x(ya), L.river_half(ya)
        cxb, hb = L.river_x(yb), L.river_half(yb)
        for side in (-1.0, 1.0):
            ax_in, bx_in = cxa + side * 0.82 * ha, cxb + side * 0.82 * hb
            ax_out, bx_out = cxa + side * (ha + 0.16), cxb + side * (hb + 0.16)
            o = len(verts)
            verts.extend(((ax_in, ya, z), (bx_in, yb, z),
                          (bx_out, yb, z - 0.002), (ax_out, ya, z - 0.002)))
            uvs.extend(((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)))
            if side > 0:
                faces.append((o, o + 1, o + 2, o + 3))
            else:
                faces.append((o + 3, o + 2, o + 1, o))
    return _mesh_obj("valley_river_edge", verts, faces, [M["river_edge"]], uvs=uvs, shadow=False)


def _build_river(Bw, M, rocks):
    z_water = 0.070
    ys = []
    y = L.RIVER_Y1
    while y > L.RIVER_Y0 + 1e-6:
        ys.append(y)
        y -= 5.0
    ys.append(L.RIVER_Y0)
    for k in range(len(ys) - 1):
        ya, yb = ys[k], ys[k + 1]
        cxa, ha = L.river_x(ya), L.river_half(ya)
        cxb, hb = L.river_x(yb), L.river_half(yb)
        a_l, a_m, a_r = cxa - 0.985 * ha, cxa, cxa + 0.985 * ha
        b_l, b_m, b_r = cxb - 0.985 * hb, cxb, cxb + 0.985 * hb
        _quad3d(Bw, M["river"], (a_l, ya, z_water), (b_l, yb, z_water),
                (b_m, yb, z_water), (a_m, ya, z_water))
        _quad3d(Bw, M["river"], (a_m, ya, z_water), (b_m, yb, z_water),
                (b_r, yb, z_water), (a_r, ya, z_water))
    _river_edge_obj(M, ys)

    # White-water ribbons along narrow bends and rapids.
    y = -506.0
    idx = 0
    while y < 330.0:
        hm = L.river_half(y)
        curv = abs(L.river_x(y + 4.0) - 2.0 * L.river_x(y) + L.river_x(y - 4.0))
        narrow = max(0.0, 4.5 - hm)
        if curv > 0.10 or narrow > 0.16 or idx % 4 == 3:
            length = 4.5 + 3.5 * (0.5 + 0.5 * math.sin(y * 0.31 + 1.4))
            frac = 0.44 * math.sin(y * 0.23 + idx * 1.7)
            width = 0.55 + 0.55 * (0.5 + 0.5 * math.sin(y * 0.49 + 0.7))
            _foam_ribbon(Bw, M, min(334.0, y + length), y, frac, width, n=4,
                         dz=0.0015 * (idx % 3))
            if curv > 0.15 or narrow > 0.22:
                _foam_ribbon(Bw, M, min(334.0, y + length * 0.8), y + 0.5,
                             -frac * 0.7, width * 0.62, n=3, dz=0.002 * (idx % 3))
        y += 3.2 + 1.3 * (0.5 + 0.5 * math.sin(y * 0.13))
        idx += 1

    # Deterministic boulders poking through the rapids, each with foam collars.
    bi = 0
    y = 322.0
    while y > -502.0:
        hm = L.river_half(y)
        s = 0.40 + 0.30 * (0.5 + 0.5 * math.sin(y * 0.33 + 0.8))
        frac = max(-0.45, min(0.45, 0.52 * math.sin(y * 0.17 + 2.1)))
        cx = L.river_x(y)
        bx = cx + frac * hm
        me = rocks[bi % len(rocks)]
        _place_mesh(me, "valley_rapid_rock_%d" % bi, bx, y, z_water + 0.15 * s,
                    scale=(s * 1.1, s, s * 0.82), yaw=31.0 * bi)
        K.disc(Bw, M["foam"], bx, y, s * 1.75, s * 1.35, 0.079, n=8,
               wob=0.16, phase=0.7 * bi)
        bi += 1
        y -= 25.0 + 7.0 * (0.5 + 0.5 * math.sin(y * 0.29))


# ------------------------------------------------------------------ bridge lamps & prayer flags


def _make_lamp_template(M):
    tpl = Template("valley_bridge_lamp")
    tpl.box((0.0, 0.0, 0.12), (0.34, 0.34, 0.24), M["steel"])
    tpl.box((0.0, 0.0, 2.12), (0.16, 0.16, 4.0), M["steel"])
    tpl.box((0.0, 0.48, 4.10), (0.10, 0.96, 0.10), M["steel"])
    tpl.box((0.0, 0.92, 3.98), (0.32, 0.48, 0.22), M["steel"])
    tpl.box((0.0, 0.92, 3.83), (0.24, 0.40, 0.10), M["lamp_warm"])
    return tpl


def _flag_templates(M):
    keys = ("flag_red", "flag_blue", "flag_gold", "flag_green", "flag_orange")
    out = []
    for k in keys:
        tpl = Template("valley_flag_" + k)
        # top edge at origin so sway pivots on the cord attachment
        tpl.box((0.22, 0.0, -0.18), (0.44, 0.03, 0.34), M[k])
        out.append(tpl)
    return out


def _place_flag(flag_tpls, idx, x, y, z, yaw, name, amp=3.4, freq=0.42):
    tpl = flag_tpls[idx % len(flag_tpls)]
    ob = tpl.place(x, y, yaw, z=z, name=name)
    try:
        ob.visible_shadow = False
    except Exception:
        pass
    lifelib.register(ob, "sway", amp=amp, freq=freq, axis="xy", gust=0.6,
                     seed=3100 + idx)
    return ob


# ------------------------------------------------------------------ road bridge (y = 48)


def _ramp_wedge(B, M, xa, za, xb, zb, y0, y1):
    """Solid approach ramp wedge between xa<xb; road surface sits slightly above top."""
    zt = 0.045
    _quad3d(B, M["concrete"], (xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za))
    _quad3d(B, M["concrete"], (xa, y0, za), (xa, y0, zt), (xb, y0, zt), (xb, y0, zb))
    _quad3d(B, M["concrete"], (xa, y1, za), (xb, y1, zb), (xb, y1, zt), (xa, y1, zt))
    _quad3d(B, M["concrete"], (xa, y1, za), (xa, y1, zt), (xa, y0, zt), (xa, y0, za))
    _quad3d(B, M["road"], (xa, y0 + 0.35, za + 0.012), (xb, y0 + 0.35, zb + 0.012),
            (xb, y1 - 0.35, zb + 0.012), (xa, y1 - 0.35, za + 0.012))


def _build_road_bridge(B, M, lamp_tpl):
    by = L.ROAD_BRIDGE_Y
    bx, bh = L.river_x(by), L.river_half(by)
    z_top, z_bot = 1.30, 1.00
    y0, y1 = by - 6.0, by + 6.0

    # steel-girder concrete deck 30 x 12 m (center z=1.15, clear of the 0.90 rim)
    B.box((bx, by, 1.15), (30.0, 12.0, 0.30), M["concrete"])
    _quad3d(B, M["road"], (bx - 14.9, y0 + 0.55, z_top + 0.008),
            (bx + 14.9, y0 + 0.55, z_top + 0.008),
            (bx + 14.9, y1 - 0.55, z_top + 0.008),
            (bx - 14.9, y1 - 0.55, z_top + 0.008))
    for sy in (-4.3, 4.3):
        B.box((bx, by + sy, 0.86), (24.4, 0.50, 0.28), M["steel"])

    # concrete abutments recessed into the canyon walls (bank envelope edges)
    for side in (-1.0, 1.0):
        edge = bx + side * (bh + _BANK_W)
        ax = edge - side * 0.25
        B.box((ax, by, -0.22), (2.2, 12.0, 2.44), M["concrete"])
        B.box((ax, by, 0.94), (1.5, 11.0, 0.16), M["concrete"])
        for sy in (-1.0, 1.0):
            B.box((ax, by + sy * 5.2, 0.35), (2.0, 1.4, 1.5), M["concrete"])

    # Pratt steel trusses on both sides
    xt0, xt1 = bx - 14.7, bx + 14.7
    n_pan = 10
    xs = [xt0 + (xt1 - xt0) * i / n_pan for i in range(n_pan + 1)]
    zb_tr, zt_tr = 1.46, 3.72
    for sy in (-5.55, 5.55):
        yt = by + sy
        _bar(B, M["steel"], (xt0, yt, zb_tr), (xt1, yt, zb_tr), w=0.20, h=0.24)
        _bar(B, M["steel"], (xt0, yt, zt_tr + 0.15), (xt1, yt, zt_tr + 0.15), w=0.22, h=0.26)
        for i, xx in enumerate(xs):
            _bar(B, M["steel"], (xx, yt, zb_tr), (xx, yt, zt_tr + 0.15), w=0.14, h=0.14)
            if i < n_pan:
                if i < n_pan // 2:
                    p0, p1 = (xx, yt, zt_tr), (xs[i + 1], yt, zb_tr)
                else:
                    p0, p1 = (xx, yt, zb_tr), (xs[i + 1], yt, zt_tr)
                _bar(B, M["steel"], p0, p1, w=0.11, h=0.11)
        # kerb + pedestrian railing inside the truss
        B.box((bx, by + sy * 0.82, z_top + 0.16), (30.0, 0.36, 0.32), M["concrete"])
        yr = by + sy * 0.80
        for xx in xs:
            _bar(B, M["steel"], (xx, yr, z_top), (xx, yr, z_top + 0.92), w=0.07, h=0.07)
        _bar(B, M["steel"], (xt0, yr, z_top + 0.92), (xt1, yr, z_top + 0.92), w=0.08, h=0.08)
        _bar(B, M["steel"], (xt0, yr, z_top + 0.48), (xt1, yr, z_top + 0.48), w=0.05, h=0.05)
    for xx in xs:
        _bar(B, M["steel"], (xx, by - 5.55, zt_tr + 0.15), (xx, by + 5.55, zt_tr + 0.15),
             w=0.12, h=0.12)

    # approach ramps seamlessly meeting AVENUE (z=0.060) at both ends
    _ramp_wedge(B, M, bx - 24.1, 0.060, bx - 15.0, z_top, y0, y1)
    _ramp_wedge(B, M, bx + 15.0, z_top, bx + 24.0, 0.060, y0, y1)
    for sy in (-5.72, 5.72):
        _bar(B, M["concrete"], (bx - 24.0, by + sy, 0.42), (bx - 15.0, by + sy, z_top + 0.36),
             w=0.26, h=0.58)
        _bar(B, M["concrete"], (bx + 15.0, by + sy, z_top + 0.36), (bx + 24.0, by + sy, 0.42),
             w=0.26, h=0.58)

    # 4 emissive bridge lamp posts (instanced Template, no Light objects)
    for side in (-1.0, 1.0):
        yaw = 0.0 if side < 0 else 180.0
        for dx in (-9.0, 9.0):
            ob = lamp_tpl.place(bx + dx, by + side * 5.15, yaw, z=z_top,
                                name="valley_bridge_lamp_%d_%d" % (int(side), int(dx)))
            try:
                ob.visible_shadow = False
            except Exception:
                pass


# ------------------------------------------------------------------ suspension footbridge (y = -92) & zipline (y = -84)


def _build_foot_bridge(B, M, flag_tpls):
    fy = L.FOOT_BRIDGE_Y
    xc = L.river_x(fy)
    z_deck = 1.05
    pylon_h = 7.5
    px_w, px_e = xc - 12.0, xc + 12.0
    cable_y = 1.32

    # twin steel A-frame pylons with cross-bracing
    for pi, px in enumerate((px_w, px_e)):
        for sy in (-1.0, 1.0):
            B.box((px, fy + sy * 1.55, 0.16), (1.15, 1.15, 0.42), M["concrete"])
            _bar(B, M["steel"], (px, fy + sy * 1.62, 0.20), (px, fy + sy * 0.52, pylon_h - 0.30),
                 w=0.28, h=0.28)
        # cross braces between A-frame legs
        for zb, zt in ((1.15, 2.85), (3.10, 4.85), (5.05, 6.55)):
            def _leg_y(z):
                return 1.62 + (0.52 - 1.62) * (z - 0.20) / (pylon_h - 0.50)
            yb, yt = _leg_y(zb), _leg_y(zt)
            _bar(B, M["steel"], (px, fy - yb, zb), (px, fy + yt, zt), w=0.11, h=0.11)
            _bar(B, M["steel"], (px, fy + yb, zb), (px, fy - yt, zt), w=0.11, h=0.11)
        _bar(B, M["steel"], (px, fy - 1.45, 3.25), (px, fy + 1.45, 3.25), w=0.12, h=0.12)
        _bar(B, M["steel"], (px, fy - 1.05, 5.55), (px, fy + 1.05, 5.55), w=0.12, h=0.12)
        B.box((px, fy, pylon_h - 0.25), (0.72, 3.05, 0.32), M["steel"])
        for sy in (-cable_y, cable_y):
            B.box((px, fy + sy, pylon_h - 0.06), (0.34, 0.26, 0.22), M["steel"])

    # weathered timber plank deck 30 x 3.2 m
    n_pl = 28
    pl_l = 30.0 / n_pl
    for i in range(n_pl):
        px = xc - 15.0 + (i + 0.5) * pl_l
        matl = M["timber_dark"] if i % 5 == 2 else M["timber"]
        B.box((px, fy, z_deck - 0.05), (pl_l - 0.06, 3.2, 0.10), matl)
    for sy in (-1.15, 1.15):
        _bar(B, M["timber_dark"], (xc - 14.9, fy + sy, 0.86), (xc + 14.9, fy + sy, 0.86),
             w=0.26, h=0.24)
    for i in range(10):
        xx = xc - 13.5 + i * 3.0
        _bar(B, M["timber_dark"], (xx, fy - 1.55, 0.80), (xx, fy + 1.55, 0.80), w=0.18, h=0.18)

    # approach steps down to the banks at both deck ends
    for side, x_end in ((-1.0, xc - 15.0), (1.0, xc + 15.0)):
        for i in range(1, 5):
            top = z_deck - 0.25 * i
            if top < 0.06:
                top = 0.06
            cx = x_end + side * (0.21 + (i - 1) * 0.42)
            B.box((cx, fy, (top + 0.03) * 0.5), (0.42, 3.2, top - 0.03), M["stone"])

    # true catenary main cables + side anchor cables
    z_low, sag = 2.30, 4.95
    z_end = z_low + sag
    for sy in (-cable_y, cable_y):
        yc = fy + sy
        n_seg = 24
        for i in range(n_seg):
            u0, u1 = i / n_seg, (i + 1) / n_seg
            p0 = (px_w + 24.0 * u0, yc, z_low + sag * (2.0 * u0 - 1.0) ** 2)
            p1 = (px_w + 24.0 * u1, yc, z_low + sag * (2.0 * u1 - 1.0) ** 2)
            _bar(B, M["cable"], p0, p1, w=0.085, h=0.085)
        _bar(B, M["cable"], (px_w, yc, z_end - 0.08), (xc - 14.8, yc, z_deck + 0.05),
             w=0.075, h=0.075)
        _bar(B, M["cable"], (px_e, yc, z_end - 0.08), (xc + 14.8, yc, z_deck + 0.05),
             w=0.075, h=0.075)
        B.box((xc - 14.8, yc, z_deck + 0.06), (0.42, 0.34, 0.22), M["concrete"])
        B.box((xc + 14.8, yc, z_deck + 0.06), (0.42, 0.34, 0.22), M["concrete"])

    # instanced vertical suspender rods
    rod_me = _rod_mesh(M["cable"])
    n_rod = 17
    for sy in (-cable_y, cable_y):
        yc = fy + sy
        for i in range(n_rod):
            u = 0.07 + 0.86 * i / (n_rod - 1)
            xx = px_w + 24.0 * u
            zc = z_low + sag * (2.0 * u - 1.0) ** 2
            ln = max(0.15, zc - z_deck)
            _place_mesh(rod_me, "valley_suspender_%d_%d" % (int(sy > 0), i),
                        xx, yc, z_deck, scale=(1.25, 1.25, ln))

    # diamond chain-link side rail panels + posts
    xs_posts = [xc - 14.8 + i * 2.4667 for i in range(13)]
    for sy in (-1.52, 1.52):
        yr = fy + sy
        for xx in xs_posts:
            _bar(B, M["steel"], (xx, yr, z_deck), (xx, yr, z_deck + 0.96), w=0.07, h=0.07)
        _bar(B, M["steel"], (xs_posts[0], yr, z_deck + 0.96), (xs_posts[-1], yr, z_deck + 0.96),
             w=0.075, h=0.075)
        for i in range(len(xs_posts) - 1):
            xa, xb = xs_posts[i], xs_posts[i + 1]
            _bar(B, M["steel"], (xa, yr, z_deck + 0.06), (xb, yr, z_deck + 0.90),
                 w=0.028, h=0.028)
            _bar(B, M["steel"], (xa, yr, z_deck + 0.90), (xb, yr, z_deck + 0.06),
                 w=0.028, h=0.028)

    # two sagging prayer-flag cords crossing between the pylon tops
    fi = 0
    for c_i, (yw, ye, csag) in enumerate(((fy - 0.55, fy + 0.55, 1.30), (fy + 0.55, fy - 0.55, 1.15))):
        za = pylon_h - 0.42
        n_c = 10
        pts = []
        for i in range(n_c + 1):
            tt = i / float(n_c)
            pts.append((px_w + (px_e - px_w) * tt, yw + (ye - yw) * tt,
                        za - csag * 4.0 * tt * (1.0 - tt)))
        for i in range(n_c):
            _bar(B, M["cable"], pts[i], pts[i + 1], w=0.032, h=0.032)
        n_fl = 14
        yaw = math.degrees(math.atan2(ye - yw, px_e - px_w))
        for j in range(n_fl):
            tt = (j + 0.5) / n_fl
            xx = px_w + (px_e - px_w) * tt
            yy = yw + (ye - yw) * tt
            zz = za - csag * 4.0 * tt * (1.0 - tt) - 0.02
            _place_flag(flag_tpls, fi, xx, yy, zz, yaw, "valley_bridge_flag_%d_%d" % (c_i, j),
                        amp=3.1 + 0.5 * (j % 4), freq=0.37 + 0.035 * ((j + c_i) % 4))
            fi += 1


def _build_zipline(B, M):
    zy = -84.0
    zx, zh = L.river_x(zy), L.river_half(zy)
    pad_off = zh + _BANK_W + 4.0
    ax_w, ax_e = zx - pad_off, zx + pad_off

    # west elevated launch tower
    B.box((ax_w, zy, 0.19), (4.2, 4.2, 0.32), M["concrete"])
    plat_w = 4.55
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _bar(B, M["steel"], (ax_w + sx * 1.45, zy + sy * 1.45, 0.30),
                 (ax_w + sx * 1.35, zy + sy * 1.35, plat_w), w=0.18, h=0.18)
    for sx in (-1.0, 1.0):
        _bar(B, M["steel"], (ax_w + sx * 1.42, zy - 1.42, 0.6),
             (ax_w + sx * 1.40, zy + 1.40, 2.6), w=0.09, h=0.09)
        _bar(B, M["steel"], (ax_w + sx * 1.40, zy + 1.42, 2.6),
             (ax_w + sx * 1.30, zy - 1.34, plat_w - 0.2), w=0.09, h=0.09)
    for sy in (-1.0, 1.0):
        _bar(B, M["steel"], (ax_w - 1.42, zy + sy * 1.42, 0.6),
             (ax_w + 1.40, zy + sy * 1.40, 2.6), w=0.09, h=0.09)
        _bar(B, M["steel"], (ax_w + 1.42, zy + sy * 1.40, 2.6),
             (ax_w - 1.34, zy + sy * 1.30, plat_w - 0.2), w=0.09, h=0.09)
    B.box((ax_w, zy, plat_w), (3.8, 3.8, 0.18), M["timber"])
    # launch railing on 3 sides (east side open toward gorge)
    for (rx0, ry0, rx1, ry1) in ((ax_w - 1.75, zy - 1.75, ax_w - 1.75, zy + 1.75),
                                 (ax_w - 1.75, zy - 1.75, ax_w + 1.75, zy - 1.75),
                                 (ax_w - 1.75, zy + 1.75, ax_w + 1.75, zy + 1.75)):
        for xx, yy in ((rx0, ry0), (rx1, ry1)):
            _bar(B, M["steel"], (xx, yy, plat_w + 0.09), (xx, yy, plat_w + 1.05),
                 w=0.065, h=0.065)
        _bar(B, M["steel"], (rx0, ry0, plat_w + 1.05), (rx1, ry1, plat_w + 1.05),
             w=0.075, h=0.075)
    # launch frame / cable anchor posts at the east edge
    for sy in (-0.62, 0.62):
        _bar(B, M["steel"], (ax_w + 1.45, zy + sy, plat_w + 0.09),
             (ax_w + 1.45, zy + sy, 5.62), w=0.16, h=0.16)
    _bar(B, M["steel"], (ax_w + 1.45, zy - 0.85, 5.58), (ax_w + 1.45, zy + 0.85, 5.58),
         w=0.16, h=0.16)

    # east landing deck
    B.box((ax_e, zy, 0.19), (4.2, 4.2, 0.32), M["concrete"])
    plat_e = 2.25
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _bar(B, M["steel"], (ax_e + sx * 1.45, zy + sy * 1.45, 0.30),
                 (ax_e + sx * 1.45, zy + sy * 1.45, plat_e), w=0.16, h=0.16)
    for sy in (-1.0, 1.0):
        _bar(B, M["steel"], (ax_e - 1.45, zy + sy * 1.45, 0.45),
             (ax_e + 1.45, zy + sy * 1.45, plat_e - 0.25), w=0.08, h=0.08)
        _bar(B, M["steel"], (ax_e + 1.45, zy + sy * 1.45, 0.45),
             (ax_e - 1.45, zy + sy * 1.45, plat_e - 0.25), w=0.08, h=0.08)
    B.box((ax_e, zy, plat_e), (4.0, 4.0, 0.18), M["timber"])
    for (rx0, ry0, rx1, ry1) in ((ax_e + 1.85, zy - 1.85, ax_e + 1.85, zy + 1.85),
                                 (ax_e - 1.85, zy - 1.85, ax_e + 1.85, zy - 1.85),
                                 (ax_e - 1.85, zy + 1.85, ax_e + 1.85, zy + 1.85)):
        for xx, yy in ((rx0, ry0), (rx1, ry1)):
            _bar(B, M["steel"], (xx, yy, plat_e + 0.09), (xx, yy, plat_e + 1.02),
                 w=0.065, h=0.065)
        _bar(B, M["steel"], (rx0, ry0, plat_e + 1.02), (rx1, ry1, plat_e + 1.02),
             w=0.075, h=0.075)
    # cable catch posts on the east platform
    for sy in (-0.62, 0.62):
        _bar(B, M["steel"], (ax_e + 0.55, zy + sy, plat_e + 0.09),
             (ax_e + 0.55, zy + sy, plat_e + 0.52), w=0.15, h=0.15)

    # twin angled tension cables spanning the gorge + suspended pulley trolley
    p_w = (ax_w + 1.45, 5.55)
    p_e = (ax_e + 0.55, plat_e + 0.50)
    trolley_t = 0.43
    for sy in (-0.62, 0.62):
        n_seg = 12
        prev = None
        for i in range(n_seg + 1):
            tt = i / float(n_seg)
            xx = p_w[0] + (p_e[0] - p_w[0]) * tt
            zz = p_w[1] + (p_e[1] - p_w[1]) * tt - 0.20 * 4.0 * tt * (1.0 - tt)
            cur = (xx, zy + sy, zz)
            if prev is not None:
                _bar(B, M["cable"], prev, cur, w=0.052, h=0.052)
            prev = cur
    tx = p_w[0] + (p_e[0] - p_w[0]) * trolley_t
    tz = p_w[1] + (p_e[1] - p_w[1]) * trolley_t - 0.20 * 4.0 * trolley_t * (1.0 - trolley_t)
    for sy in (-0.62, 0.62):
        B.box((tx, zy + sy, tz + 0.02), (0.22, 0.14, 0.20), M["steel"])
        B.box((tx, zy + sy, tz + 0.13), (0.10, 0.08, 0.10), M["gold"])
    _bar(B, M["steel"], (tx, zy - 0.62, tz - 0.10), (tx, zy + 0.62, tz - 0.10),
         w=0.07, h=0.07)
    _bar(B, M["cable"], (tx, zy, tz - 0.10), (tx, zy, tz - 0.92), w=0.045, h=0.045)
    _bar(B, M["steel"], (tx - 0.28, zy, tz - 0.92), (tx + 0.28, zy, tz - 0.92),
         w=0.06, h=0.06)
    B.box((tx, zy, tz - 1.08), (0.52, 0.42, 0.26), M["flag_red"])
    B.box((tx, zy - 0.06, tz - 0.82), (0.46, 0.10, 0.30), M["flag_red"])


# ------------------------------------------------------------------ Devi's Falls (y = -196)


def _falls_cliff_obj(matl, dx, dy):
    """Terraced limestone amphitheatre wall behind the falls, stepping forward as shelves."""
    xs = [dx - 8.3 + 16.6 * i / 12.0 for i in range(13)]
    rows = ((0.015, 5.05), (0.55, 4.95), (0.62, 4.55), (1.60, 4.65), (1.72, 4.20),
            (2.90, 4.30), (3.05, 3.85), (3.70, 3.75), (3.86, 4.60), (3.95, 6.60),
            (0.02, 7.90))
    verts = []
    for r, (zr, yoff) in enumerate(rows):
        for x in xs:
            edge = abs(x - dx) / 8.3
            amp = max(0.0, 1.0 - edge ** 3)
            z = zr
            if 0 < r < len(rows) - 1:
                z = zr * (0.40 + 0.60 * (1.0 - edge ** 2.2)) + amp * 0.07 * math.sin(x * 1.7 + r)
            y = dy + yoff + amp * (0.16 * math.sin(x * 0.9 + r * 1.3)
                                   + 0.10 * math.sin(x * 2.1 - r * 0.7))
            verts.append((x, y, z))
    faces, uvs = [], []
    nc = len(xs)
    nr = len(rows)
    for r in range(nr):
        for i in range(nc):
            uvs.append((i / float(nc - 1), r / float(nr - 1)))
    for r in range(nr - 1):
        for i in range(nc - 1):
            a = r * nc + i
            faces.append((a, a + 1, a + nc + 1, a + nc))
    return _mesh_obj("valley_falls_cliff", verts, faces, [matl], uvs=uvs,
                     smooth=True, shadow=False)


def _curtain_obj(name, matl, dx, dy, top_z, bot_z, y_top, y_bot, half_top, half_bot,
                 nu=16, nv=10, y_off=0.0, ripple=0.06, smooth=True, curve=0.35):
    verts, uvs, faces = [], [], []
    for r in range(nv + 1):
        t = r / float(nv)
        z = top_z + (bot_z - top_z) * t
        y = dy + y_top + (y_bot - y_top) * (t ** 0.65) + y_off
        hw = half_top + (half_bot - half_top) * t
        for i in range(nu + 1):
            u = i / float(nu)
            x = dx - hw + 2.0 * hw * u
            yy = (y + ripple * math.sin(u * math.pi * 3.0 + t * 4.0) * t
                  - curve * (1.0 - (2.0 * u - 1.0) ** 2))
            verts.append((x, yy, z))
            uvs.append((u, t))
    for r in range(nv):
        for i in range(nu):
            a = r * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    return _mesh_obj(name, verts, faces, [matl], uvs=uvs, smooth=smooth, shadow=False)


def _build_devis_falls(B, Bw, M, rocks):
    dy = L.DEVIS_FALLS_Y
    dx = L.river_x(dy)

    K.disc(Bw, M["pool"], dx, dy, 8.8, 7.2, 0.085, n=28, wob=0.05, phase=0.8)
    _falls_cliff_obj(M["cliff"], dx, dy)

    # curved translucent rushing curtain + inner opaque milky core
    _curtain_obj("valley_falls_sheet_a", M["waterfall"], dx, dy,
                 top_z=3.78, bot_z=0.10, y_top=3.82, y_bot=1.95,
                 half_top=3.65, half_bot=3.15, nu=18, nv=11, y_off=0.0, ripple=0.07)
    _curtain_obj("valley_falls_sheet_b", M["waterfall"], dx, dy,
                 top_z=3.70, bot_z=0.16, y_top=3.70, y_bot=1.88,
                 half_top=3.25, half_bot=2.70, nu=14, nv=8, y_off=0.05, ripple=0.05)
    _curtain_obj("valley_falls_core", M["fall"], dx, dy,
                 top_z=3.66, bot_z=0.14, y_top=3.92, y_bot=2.12,
                 half_top=3.0, half_bot=2.45, nu=14, nv=8, y_off=0.02, ripple=0.03,
                 smooth=True)

    # rim foam lip + plunge foam
    for i in range(5):
        fxx = dx - 2.8 + i * 1.4
        Bw.box((fxx, dy + 3.72, 3.82), (1.25, 0.28, 0.10), M["foam"])
    K.disc(Bw, M["foam"], dx, dy + 2.05, 3.5, 1.0, 0.090, n=14, wob=0.18, phase=2.3)

    # flanking sculpted boulders (instanced shared rock meshes)
    for i, (ox, oy, rx, ry, h) in enumerate((
            (-6.9, 3.9, 3.2, 2.8, 4.3), (6.9, 3.6, 3.3, 2.9, 4.5),
            (-6.7, -3.2, 2.8, 2.5, 2.7), (6.8, -2.9, 2.7, 2.4, 2.5),
            (-5.6, 1.0, 2.2, 2.0, 1.8), (5.8, 1.2, 2.1, 1.9, 1.7))):
        _place_mesh(rocks[i % len(rocks)], "valley_falls_rock_%d" % i,
                    dx + ox, dy + oy, 0.02 + 0.5 * h,
                    scale=(rx / 1.1, ry / 1.1, h / 2.0), yaw=29.0 * i + 11.0)

    # layered rising mist cards (BLENDED, soft edge fade, lifelib steam) + drift veils
    for i, (ox, oy, z0, w, h) in enumerate((
            (-2.4, 2.35, 0.55, 2.6, 2.0), (0.0, 2.10, 0.90, 3.0, 2.3),
            (2.2, 2.40, 0.60, 2.8, 2.1), (-1.2, 2.80, 1.50, 2.2, 1.8),
            (1.4, 2.70, 1.80, 2.4, 1.9), (-2.8, 1.80, 1.00, 2.0, 1.7),
            (2.9, 1.70, 0.80, 2.1, 1.7), (0.4, 3.00, 2.40, 2.6, 2.0))):
        ob = _card_mesh("valley_mist_rise_%d" % i, M["mist"], w, h)
        ob.location = (dx + ox, dy + oy, z0 + h * 0.5)
        ob.rotation_euler = (0.0, 0.0, math.radians(-18.0 + (i * 37) % 36))
        lifelib.register(ob, "steam", rise=3.2, sway=0.4, period=4.5, grow=0.78,
                         seed=4100 + i)
    for i, (ox, oy, z0, w, h) in enumerate((
            (-1.4, 2.15, 1.35, 4.8, 2.2), (1.6, 1.25, 1.05, 4.0, 1.8))):
        ob = _card_mesh("valley_mist_drift_%d" % i, M["mist"], w, h)
        ob.location = (dx + ox, dy + oy, z0)
        ob.rotation_euler = (0.0, 0.0, math.radians(-10.0 + i * 22.0))
        lifelib.register(ob, "drift", span=(6.0, 0.0, 0.0), period=34.0 + 4.0 * i,
                         seed=4200 + i)

    # stone observation terrace cantilevered over the west rim + perimeter safety rail
    tx, ty = dx - 9.3, dy - 1.8
    tz = 1.02
    B.box((tx, ty, tz - 0.08), (3.4, 5.4, 0.16), M["stone"])
    B.box((tx - 0.9, ty, tz - 0.55), (1.2, 4.8, 0.86), M["concrete"])
    B.box((tx + 1.35, ty, tz - 0.62), (0.5, 4.4, 0.72), M["concrete"])
    for i in range(4):
        top = tz - 0.25 * (i + 1)
        B.box((tx - 1.98 - i * 0.40, ty, (top + 0.03) * 0.5),
              (0.40, 2.4, top - 0.03), M["stone"])
    # safety railing on east/north/south edges of the terrace
    posts = ((tx + 1.62, ty - 2.6), (tx + 1.62, ty - 0.9), (tx + 1.62, ty + 0.9),
             (tx + 1.62, ty + 2.6), (tx - 0.4, ty + 2.62), (tx - 0.4, ty - 2.62))
    for k, (px, py) in enumerate(posts):
        _bar(B, M["steel"], (px, py, tz), (px, py, tz + 1.06), w=0.07, h=0.07)
    # curved rail segments following the 3 open sides
    rail_pts = [(tx + 1.62, ty - 2.62), (tx + 1.62, ty + 2.62)]
    _bar(B, M["steel"], (rail_pts[0][0], rail_pts[0][1], tz + 1.06),
         (rail_pts[1][0], rail_pts[1][1], tz + 1.06), w=0.075, h=0.075)
    _bar(B, M["steel"], (rail_pts[0][0], rail_pts[0][1], tz + 0.56),
         (rail_pts[1][0], rail_pts[1][1], tz + 0.56), w=0.05, h=0.05)
    for sy in (-2.62, 2.62):
        _bar(B, M["steel"], (tx - 1.72, ty + sy, tz + 1.06), (tx + 1.62, ty + sy, tz + 1.06),
             w=0.075, h=0.075)
        _bar(B, M["steel"], (tx - 1.72, ty + sy, tz + 0.56), (tx + 1.62, ty + sy, tz + 0.56),
             w=0.05, h=0.05)
        _bar(B, M["steel"], (tx - 1.72, ty + sy, tz), (tx - 1.72, ty + sy, tz + 1.06),
             w=0.07, h=0.07)


# ------------------------------------------------------------------ Gupteshwor Cave

def _cave_hill_obj(matl, gx, gy, rx=11.5, ry=8.2, h=10.5, rings=12, seg=36):
    verts = [(gx + 0.32, gy + 0.14, 0.03 + h * 1.012)]
    phi0 = 0.12
    for r in range(rings):
        phi = phi0 + (math.pi * 0.5 - phi0) * r / (rings - 1)
        sp, cp = math.sin(phi), math.cos(phi)
        for i in range(seg):
            th = 2.0 * math.pi * i / seg
            rad = 1.0 + sp * (0.075 * math.sin(3.0 * th + r * 0.85 + 0.4)
                              + 0.045 * math.cos(5.0 * th - r * 1.3)) \
                + 0.030 * math.sin(4.0 * th + 1.2)
            x = gx + rx * sp * rad * math.cos(th)
            y = gy + ry * sp * rad * math.sin(th)
            z = 0.03 + (h - 0.03) * (cp ** 0.92) * (1.0 + 0.012 * math.sin(r * 1.9 + i))
            verts.append((x, y, max(0.03, z)))
    faces = []
    for i in range(seg):
        faces.append((0, 1 + i, 1 + (i + 1) % seg))
    for r in range(rings - 1):
        a0 = 1 + r * seg
        b0 = a0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((a0 + i, b0 + i, b0 + j, a0 + j))
    ob = _mesh_obj("valley_cave_hill", verts, faces, [matl], smooth=True, shadow=False)
    me = ob.data
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        angs = []
        for vi in poly.vertices:
            if vi == 0:
                angs.append(None)
            else:
                angs.append(math.atan2(verts[vi][1] - gy, verts[vi][0] - gx))
        known = [a for a in angs if a is not None]
        ref = known[0] if known else 0.0
        for k, a in enumerate(angs):
            if a is not None:
                while a - ref > math.pi:
                    a -= 2.0 * math.pi
                while a - ref < -math.pi:
                    a += 2.0 * math.pi
                angs[k] = a
        mean = sum(a for a in angs if a is not None) / max(1, len(known))
        for li, vi, a in zip(poly.loop_indices, poly.vertices, angs):
            u = 0.5 + (mean if a is None else a) / (2.0 * math.pi)
            v = min(1.0, max(0.0, (verts[vi][2] - 0.03) / h))
            uvl.data[li].uv = (u, v)
    me.update()
    return ob


def _arch_facade_mesh(matl, cx, y, z0, half_w, spring_z, top_z, arch_r, n_arc=12):
    """Rock-cut facade wall (x-z plane at depth y) with an arched opening cut out."""
    inner = [(cx - arch_r, z0)]
    for i in range(n_arc + 1):
        a = math.pi - math.pi * i / n_arc
        inner.append((cx + arch_r * math.cos(a), spring_z + arch_r * math.sin(a)))
    inner.append((cx + arch_r, z0))
    outer = []
    for px, pz in inner:
        dx, dz = px - cx, pz - spring_z
        cand = []
        if abs(dx) > 1e-6:
            cand.append(half_w / abs(dx))
        if dz > 1e-6:
            cand.append((top_z - spring_z) / dz)
        elif dz < -1e-6:
            cand.append((spring_z - z0) / (-dz))
        s = min(cand)
        outer.append((cx + dx * s, z0 if pz <= z0 + 1e-6 else spring_z + dz * s))
    # keep corner outer points snapped to the rectangle bounds
    outer[0] = (cx - half_w, z0)
    outer[-1] = (cx + half_w, z0)
    verts, faces = [], []
    for (ix, iz), (ox, oz) in zip(inner, outer):
        verts.append((ix, y, iz))
        verts.append((ox, y, oz))
    for i in range(len(inner) - 1):
        a, b = i * 2, i * 2 + 1
        c, d = (i + 1) * 2, (i + 1) * 2 + 1
        faces.append((a, c, d, b))
    # top filler band connecting the arch outer corners to the rect top
    t0 = len(verts)
    verts.extend(((cx - half_w, y, top_z), (cx + half_w, y, top_z)))
    faces.append((1, t0, t0 + 1, len(outer) * 2 - 1))
    return _mesh_obj("valley_cave_facade", verts, faces, [matl], shadow=False)


def _build_gupteshwor(B, M, flag_tpls):
    gx = L.river_x(L.DEVIS_FALLS_Y) + L.GUPTESHWOR_OFFSET[0]
    gy = L.DEVIS_FALLS_Y + L.GUPTESHWOR_OFFSET[1]
    z_plat = 0.345

    _cave_hill_obj(M["cliff"], gx, gy)

    # plinth terrace (14.5 x 11 m, top at 0.345) + south steps
    B.box((gx, gy - 12.2, 0.195), (14.5, 11.0, 0.30), M["plinth"])
    B.box((gx, gy - 12.2, 0.325), (14.1, 10.6, 0.06), M["stone"])
    for i in range(4):
        top = 0.045 + 0.30 * (3 - i) / 4.0
        B.box((gx, gy - 17.7 - 0.24 - i * 0.46, (top + 0.045) * 0.5),
              (6.4, 0.46, top - 0.045 + 0.02), M["plinth"])
    for sx in (-3.3, 3.3):
        for i in range(3):
            _bar(B, M["steel"], (gx + sx, gy - 17.9 - i * 0.92, 0.22),
                 (gx + sx, gy - 17.9 - i * 0.92, 1.02), w=0.07, h=0.07)
        _bar(B, M["steel"], (gx + sx, gy - 17.85, 1.04), (gx + sx, gy - 19.7, 0.42),
             w=0.08, h=0.08)

    # arched cave portal on the south face of the hill
    y_f = gy - 9.85
    _arch_facade_mesh(M["cliff"], gx, y_f, z_plat, 3.05, 2.35, 4.45, 1.50)
    # dark tunnel behind the opening
    B.box((gx, gy - 7.6, 1.95), (2.86, 4.3, 3.2), M["cave"])
    B.box((gx, gy - 9.78, 1.80), (2.8, 0.06, 2.9), M["cave"])
    # stone voussoir ring around the arch
    n_v = 11
    for i in range(n_v):
        a0 = math.pi * i / n_v
        a1 = math.pi * (i + 1) / n_v
        rm = 1.80
        p0 = (gx + rm * math.cos(a0), y_f - 0.12, 2.35 + rm * math.sin(a0))
        p1 = (gx + rm * math.cos(a1), y_f - 0.12, 2.35 + rm * math.sin(a1))
        _bar(B, M["stone"] if i % 2 == 0 else M["plinth"], p0, p1, w=0.80, h=0.62)
    # jamb stones
    for sx in (-1.0, 1.0):
        for k in range(4):
            zc = z_plat + 0.26 + k * 0.50
            B.box((gx + sx * 1.86, y_f - 0.14, zc), (0.64, 0.84, 0.46),
                  M["plinth"] if k % 2 else M["stone"])
    # keystone + hanging rock teeth in the mouth
    B.box((gx, y_f - 0.16, 4.36), (0.62, 0.86, 0.56), M["plinth"])
    for i, ox in enumerate((-0.9, -0.35, 0.30, 0.95)):
        B.box((gx + ox, y_f + 0.15, 3.62 - 0.16 * abs(ox)), (0.17, 0.20, 0.62 + 0.2 * (i % 2)),
              M["stone"])
    # warm diyas flanking the portal + bronze bell on the left jamb
    for sx in (-2.5, 2.5):
        B.box((gx + sx, y_f - 0.45, z_plat + 0.14), (0.34, 0.30, 0.26), M["gold"])
        B.box((gx + sx, y_f - 0.45, z_plat + 0.36), (0.13, 0.13, 0.20), M["lamp_warm"])
    _bar(B, M["steel"], (gx - 2.55, y_f - 0.50, z_plat + 1.02),
         (gx - 2.55, y_f - 0.50, z_plat + 1.28), w=0.05, h=0.05)
    B.cone((gx - 2.55, y_f - 0.50, z_plat + 0.86), 0.19, 0.07, 0.26, M["gold"], sides=8)

    # Mahadev shrine (white pavilion + tiered gold roof) at (gx - 4.4, gy - 13.0)
    sx, sy = gx - 4.4, gy - 13.0
    z0 = z_plat + 0.42
    B.box((sx, sy, z_plat + 0.21), (4.8, 4.8, 0.42), M["stone"])
    B.box((sx, sy, z_plat + 0.44), (4.5, 4.5, 0.07), M["plinth"])
    for i in range(3):
        top = z_plat + 0.42 * (3 - i) / 4.0
        B.box((sx, sy - 2.6 - 0.14 - i * 0.30, (top + z_plat) * 0.5),
              (2.2, 0.30, top - z_plat + 0.02), M["stone"])
    for px in (-1.55, 1.55):
        for py in (-1.55, 1.55):
            B.box((sx + px, sy + py, z0 + 1.28), (0.36, 0.36, 2.56), M["wall_white"])
            B.box((sx + px, sy + py, z0 + 0.10), (0.46, 0.46, 0.20), M["stone"])
    # back/side walls + lintel
    B.box((sx, sy + 1.48, z0 + 1.28), (3.1, 0.24, 2.40), M["wall_white"])
    for px in (-1.50, 1.50):
        B.box((sx + px, sy, z0 + 0.92), (0.22, 3.0, 1.72), M["wall_white"])
    B.box((sx, sy - 1.45, z0 + 2.66), (3.55, 0.34, 0.34), M["wall_white"])
    B.box((sx, sy + 1.45, z0 + 2.66), (3.55, 0.34, 0.34), M["wall_white"])
    for px in (-1.56, 1.56):
        B.box((sx + px, sy, z0 + 2.66), (0.34, 3.3, 0.34), M["wall_white"])
    # dark sanctum doorway + gold frame (faces south)
    B.box((sx, sy - 1.50, z0 + 0.96), (1.05, 0.16, 1.88), M["cave"])
    for px in (-0.62, 0.62):
        B.box((sx + px, sy - 1.60, z0 + 1.00), (0.14, 0.14, 2.02), M["gold"])
    B.box((sx, sy - 1.60, z0 + 1.98), (1.38, 0.14, 0.16), M["gold"])
    # tiered gold roof + spire
    B.cone((sx, sy, z0 + 2.84), 3.02, 1.86, 0.56, M["gold"], sides=4, rot=math.pi * 0.25)
    B.cone((sx, sy, z0 + 3.40), 1.98, 0.94, 0.56, M["gold"], sides=4, rot=math.pi * 0.25)
    B.cone((sx, sy, z0 + 3.96), 0.56, 0.0, 1.15, M["gold"], sides=8)
    B.cone((sx, sy, z0 + 5.10), 0.16, 0.0, 0.42, M["gold"], sides=6)
    B.box((sx, sy - 1.68, z0 + 3.05), (0.16, 0.16, 0.34), M["steel"])

    # brass bell rack, trishul and diyas around the shrine
    bx0, by0 = sx + 3.2, sy - 1.9
    for px in (-0.62, 0.62):
        B.box((bx0 + px, by0, z_plat + 0.92), (0.11, 0.11, 1.84), M["steel"])
    _bar(B, M["steel"], (bx0 - 0.78, by0, z_plat + 1.84), (bx0 + 0.78, by0, z_plat + 1.84),
         w=0.11, h=0.11)
    for i, px in enumerate((-0.42, 0.0, 0.42)):
        B.cone((bx0 + px, by0, z_plat + 1.50), 0.16, 0.05, 0.28, M["gold"], sides=8)
    tx, ty = sx - 3.05, sy - 2.1
    B.cone((tx, ty, z_plat), 0.06, 0.05, 2.95, M["steel"], sides=6)
    _bar(B, M["gold"], (tx, ty, z_plat + 2.92), (tx, ty, z_plat + 3.55), w=0.10, h=0.10)
    for px in (-0.24, 0.24):
        _bar(B, M["gold"], (tx + px, ty, z_plat + 2.52), (tx + px, ty, z_plat + 3.28),
             w=0.085, h=0.085)
        _bar(B, M["gold"], (tx, ty, z_plat + 2.55), (tx + px, ty, z_plat + 2.55),
             w=0.075, h=0.075)
    for i, (dx_, dy_) in enumerate(((-2.2, -1.8), (0.0, -2.1), (2.2, -1.8), (-2.2, 1.0),
                                    (2.2, 1.0), (0.0, 1.9))):
        B.box((sx + dx_, sy + dy_, z0 + 0.05), (0.30, 0.26, 0.12), M["gold"])
        B.box((sx + dx_, sy + dy_, z0 + 0.20), (0.11, 0.11, 0.17), M["lamp_warm"])

    # prayer-flag mast at (gx + 4.8, gy - 13.0) with flag strings
    mx, my = gx + 4.8, gy - 13.0
    B.cone((mx, my, z_plat), 0.13, 0.085, 6.55, M["pole"], sides=8)
    B.cone((mx, my, z_plat + 6.55), 0.15, 0.0, 0.42, M["gold"], sides=6)
    B.box((mx + 0.42, my, z_plat + 6.30), (0.84, 0.045, 0.52), M["flag_red"])
    fi = 200
    for c_i, (ex, ey, ez, csag) in enumerate(((-6.2, -2.4, 2.0, 1.05),
                                              (2.6, -3.2, 1.55, 0.85),
                                              (-3.6, 3.2, 2.4, 0.95))):
        tx_, ty_, tz_ = mx + ex, my + ey, z_plat + ez
        p_top = (mx, my, z_plat + 6.45)
        n_c = 12
        pts = []
        for i in range(n_c + 1):
            tt = i / float(n_c)
            pts.append((p_top[0] + (tx_ - p_top[0]) * tt,
                        p_top[1] + (ty_ - p_top[1]) * tt,
                        p_top[2] + (tz_ - p_top[2]) * tt - csag * 4.0 * tt * (1.0 - tt)))
        for i in range(n_c):
            _bar(B, M["cable"], pts[i], pts[i + 1], w=0.03, h=0.03)
        # anchor post at the far end
        B.cone((tx_, ty_, z_plat), 0.07, 0.055, max(0.6, ez), M["steel"], sides=6)
        n_fl = 15
        yaw = math.degrees(math.atan2(ty_ - my, tx_ - mx))
        for j in range(n_fl):
            tt = (j + 0.5) / n_fl
            xx = p_top[0] + (tx_ - p_top[0]) * tt
            yy = p_top[1] + (ty_ - p_top[1]) * tt
            zi = int(tt * n_c)
            zt = pts[min(n_c, zi)][2] + (pts[min(n_c, zi + 1)][2] - pts[min(n_c, zi)][2]) * (tt * n_c - zi)
            _place_flag(flag_tpls, fi, xx, yy, zt - 0.02, yaw,
                        "valley_cave_flag_%d_%d" % (c_i, j),
                        amp=2.9 + 0.45 * ((j + c_i) % 4),
                        freq=0.36 + 0.03 * ((j * 3 + c_i) % 4))
            fi += 1


# ------------------------------------------------------------------ build entry point

def build(M):
    mats = _ensure_materials(M)
    B = Batch("valley_seti")
    Bw = Batch("valley_seti_water")
    rocks = [_rock_mesh("valley_gorge_rock_%d" % i, mats["cliff"], i + 1.0, seg=24, rings=10)
             for i in range(3)]
    _build_canyon(B, M, rocks)
    _build_river(Bw, M, rocks)
    lamp_tpl = _make_lamp_template(M)
    _build_road_bridge(B, M, lamp_tpl)
    flag_tpls = _flag_templates(M)
    _build_foot_bridge(B, M, flag_tpls)
    _build_zipline(B, M)
    _build_devis_falls(B, Bw, M, rocks)
    _build_gupteshwor(B, M, flag_tpls)
    B.build(shadows=False)
    Bw.build(shadows=False)
    _scroll_tick(mats["river"], "RiverFlow", 1, -0.35)
    _scroll_tick(M["waterfall"], "WaterfallUV", 2, -0.85)
