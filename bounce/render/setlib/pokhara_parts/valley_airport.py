"""Real-3D airports for the outer Pokhara valley: Pokhara Intl (POX) + Old Pokhara Airport.

Builds both airports strictly inside `valley_layout` bounds using `townkit.Template`
shared-mesh instancing (ATR-72 x3, hangar x2, fence posts, beads) and PBR `valley_*`
materials. No shadow-casting lights; dusk glow is emissive materials only.
"""
import math

import bpy

import lifelib
from sets import Batch, emit_mat, hexcol, tex_mat
from townkit import Template

from . import materials as PM
from . import valley_kit as K
from . import valley_layout as L

_TAU = 2.0 * math.pi


# ------------------------------------------------------------------ materials (valley_* only)

def _emit(name, color, strength):
    m = bpy.data.materials.get(name)
    if m is not None and m.get("no_haze"):
        return m
    return emit_mat(name, color, strength)


def _metal(m, metallic, coat=0.0):
    b = PM._bsdf(m)
    if b is None:
        return m
    if "Metallic" in b.inputs:
        b.inputs["Metallic"].default_value = metallic
    if coat > 0.0:
        for cn in ("Coat Weight", "Clearcoat"):
            if cn in b.inputs:
                b.inputs[cn].default_value = coat
                break
        for cn in ("Coat Roughness", "Clearcoat Roughness"):
            if cn in b.inputs:
                b.inputs[cn].default_value = 0.08
                break
    return m


def _materials():
    m = {}
    # --- runway: weathered asphalt with longitudinal streak + rubber gloss variation
    m["runway"] = PM._grain_mat(
        "valley_runway", "#2e3238", rough=0.78, spec=0.28, var=0.22, nscale=0.45,
        nstretch=(0.13, 0.60, 1.0), bump_scale=6.0, bump_stretch=(2.0, 18.0, 2.0),
        bump_strength=0.32, bump_dist=0.018, rough_var=(0.48, 0.94), seed=2.2)
    m["skid"] = PM._grain_mat(
        "valley_skid_rubber", "#15171a", rough=0.42, spec=0.32, var=0.20, nscale=0.8,
        nstretch=(0.2, 2.0, 1.0), bump_scale=14.0, bump_strength=0.18, bump_dist=0.01,
        rough_var=(0.34, 0.58), seed=3.1)
    m["taxi_yellow"] = PM._grain_mat(
        "valley_taxi_yellow", "#d4ae2e", rough=0.80, spec=0.22, var=0.18, nscale=0.9,
        bump_scale=22.0, bump_strength=0.25, bump_dist=0.01, rough_var=(0.66, 0.90), seed=4.4)
    # --- old runway: aged cracked concrete (Voronoi cracks + moss patches + strong bump)
    mo, nt, b = PM._rebuild("valley_old_runway")
    base = hexcol("#5f605b")
    mo.diffuse_color = base
    b.inputs["Roughness"].default_value = 0.86
    for k, v in (("Specular IOR Level", 0.18), ("Metallic", 0.0)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    nz = PM._noise(nt, scale=0.35, detail=4.0, rough=0.62)
    tone = PM._tone_ramp(nt, base, 0.24, pos=(0.25, 0.75), source=nz.outputs["Fac"])
    moss_nz = PM._noise(nt, scale=0.16, detail=3.0, rough=0.6, loc=(5.1, 2.3, 0.7))
    moss = PM._gray_ramp(nt, 0.0, 1.0, pos=(0.52, 0.82), source=moss_nz.outputs["Fac"])
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type, mixc.blend_type = "RGBA", "MIX"
    nt.links.new(moss.outputs["Color"], mixc.inputs[0])
    nt.links.new(tone.outputs["Color"], mixc.inputs[6])
    mixc.inputs[7].default_value = (0.24, 0.29, 0.20, 1.0)
    nt.links.new(mixc.outputs[2], b.inputs["Base Color"])
    try:
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        vo.feature = "DISTANCE_TO_EDGE"
        vo.inputs["Scale"].default_value = 0.42
        cr = nt.nodes.new("ShaderNodeMapRange")
        cr.inputs["From Min"].default_value = 0.0
        cr.inputs["From Max"].default_value = 0.035
        cr.inputs["To Min"].default_value = 1.0
        cr.inputs["To Max"].default_value = 0.0
        nt.links.new(vo.outputs["Distance"], cr.inputs["Value"])
        crack_sock = cr.outputs["Result"]
    except Exception:
        crack_sock = nz.outputs["Fac"]
    cg = PM._color_ramp(nt, (0.10, 0.10, 0.10), (1.0, 1.0, 1.0), pos=(0.0, 0.35), source=crack_sock)
    src = b.inputs["Base Color"].links[0].from_socket
    nt.links.remove(b.inputs["Base Color"].links[0])
    PM._mul_color(nt, b, src, cg.outputs["Color"])
    bn = PM._noise(nt, scale=9.0, detail=3.0, rough=0.6, loc=(1.7, 0.3, 0.0))
    addh = nt.nodes.new("ShaderNodeMath")
    addh.operation = "ADD"
    nt.links.new(bn.outputs["Fac"], addh.inputs[0])
    nt.links.new(crack_sock, addh.inputs[1])
    PM._to_normal(nt, b, addh.outputs[0], 0.55, 0.03)
    PM._rough_var(nt, b, 0.62, 0.96, scale=0.7)
    m["old_runway"] = mo
    m["old_mark"] = PM._grain_mat(
        "valley_old_mark", "#d6d0bf", rough=0.92, spec=0.12, var=0.26, nscale=0.7,
        bump_scale=20.0, bump_strength=0.30, bump_dist=0.012, seed=5.2)
    # --- apron: concrete slabs with expansion-joint grid
    ma, nt, b = PM._rebuild("valley_apron")
    base = hexcol("#969289")
    ma.diffuse_color = base
    b.inputs["Roughness"].default_value = 0.86
    for k, v in (("Specular IOR Level", 0.14), ("Metallic", 0.0)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    nz = PM._noise(nt, scale=0.30, detail=4.0, rough=0.62)
    tone = PM._tone_ramp(nt, base, 0.16, pos=(0.28, 0.72), source=nz.outputs["Fac"])
    br = PM._paver_brick(nt, width=4.2, row=4.2, mortar=0.018)
    grout = PM._gray_ramp(nt, 0.55, 1.0, pos=(0.0, 0.30), source=br.outputs["Color"])
    PM._mul_color(nt, b, tone.outputs["Color"], grout.outputs["Color"])
    bn = PM._noise(nt, scale=18.0, detail=2.0, rough=0.55)
    hh = nt.nodes.new("ShaderNodeMath")
    hh.operation = "ADD"
    nt.links.new(bn.outputs["Fac"], hh.inputs[0])
    nt.links.new(br.outputs["Color"], hh.inputs[1])
    PM._to_normal(nt, b, hh.outputs[0], 0.38, 0.020)
    PM._rough_var(nt, b, 0.72, 0.95, scale=0.8)
    m["apron"] = ma
    m["grass"] = tex_mat("valley_air_grass", "grass", tile=7.0, tint="#60884f", tint_mix=0.38,
                         bright=1.04, rough=0.95, normal=0.45)
    PM._augment_tex_mat(m["grass"], tone_amt=0.18, tone_scale=0.25, rough_range=(0.86, 0.98),
                        bump_scale=18.0, bump_strength=0.22, bump_dist=0.014)
    # --- architecture
    mb = tex_mat("valley_brick_terracotta", "brick", tile=2.4, tint="#a8563c", tint_mix=0.38,
                 bright=1.0, rough=0.86, normal=0.7)
    PM._augment_tex_mat(mb, tone_amt=0.12, tone_scale=0.35, rough_range=(0.78, 0.94),
                        bump_scale=24.0, bump_strength=0.24, bump_dist=0.016)
    m["brick"] = mb
    m["concrete"] = PM._grain_mat(
        "valley_concrete_tower", "#cfcbc2", rough=0.84, spec=0.14, var=0.10, nscale=0.6,
        bump_scale=14.0, bump_strength=0.24, bump_dist=0.016, rough_var=(0.72, 0.95), seed=6.0)
    m["cream"] = PM._grain_mat(
        "valley_old_cream", "#d5c7a4", rough=0.86, spec=0.12, var=0.16, nscale=0.7,
        bump_scale=14.0, bump_strength=0.24, bump_dist=0.016, rough_var=(0.76, 0.94), seed=7.3)
    m["steel_roof"] = _metal(PM._grain_mat(
        "valley_steel_roof", "#7b848c", rough=0.34, spec=0.50, var=0.12, nscale=0.6,
        bump_scale=8.0, bump_strength=0.12, bump_dist=0.008, rough_var=(0.26, 0.44), seed=8.1), 0.65, 0.2)
    m["steel_dark"] = _metal(PM._grain_mat(
        "valley_steel_dark", "#363b42", rough=0.46, spec=0.45, var=0.10, nscale=0.8,
        bump_scale=20.0, bump_strength=0.20, bump_dist=0.010, rough_var=(0.36, 0.58), seed=9.4), 0.55)
    # ribbed corrugated tin: metallic, sine ribs, rust patches
    mt, nt, b = PM._rebuild("valley_corrugated_tin")
    mt.diffuse_color = hexcol("#7d8990")
    b.inputs["Roughness"].default_value = 0.50
    for k, v in (("Specular IOR Level", 0.50), ("Metallic", 0.75)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    nz = PM._noise(nt, scale=0.55, detail=3.0, rough=0.6)
    tone = PM._tone_ramp(nt, hexcol("#7d8990"), 0.18, pos=(0.28, 0.72), source=nz.outputs["Fac"])
    rust_nz = PM._noise(nt, scale=0.22, detail=4.0, rough=0.65, loc=(3.3, 1.1, 0.4))
    rust = PM._color_ramp(nt, (1, 1, 1), (1, 1, 1), pos=(0.62, 0.86), source=rust_nz.outputs["Fac"])
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type, mixc.blend_type = "RGBA", "MIX"
    nt.links.new(rust.outputs["Color"], mixc.inputs[0])
    nt.links.new(tone.outputs["Color"], mixc.inputs[6])
    mixc.inputs[7].default_value = (0.26, 0.14, 0.07, 1.0)
    nt.links.new(mixc.outputs[2], b.inputs["Base Color"])
    rib = PM._sine(nt, "X", 0.42)
    rn = PM._noise(nt, scale=12.0, detail=2.0, rough=0.55)
    hh = nt.nodes.new("ShaderNodeMath")
    hh.operation = "MULTIPLY_ADD"
    nt.links.new(rib, hh.inputs[0])
    hh.inputs[1].default_value = 0.65
    nt.links.new(rn.outputs["Fac"], hh.inputs[2])
    PM._to_normal(nt, b, hh.outputs[0], 0.55, 0.035)
    PM._rough_var(nt, b, 0.38, 0.68, scale=0.9)
    m["tin"] = mt
    # glass curtain / tower cab: dark sky-reflective, low roughness, flat
    mg, nt, b = PM._rebuild("valley_glass_cab")
    mg.diffuse_color = hexcol("#1b2c3a")
    b.inputs["Roughness"].default_value = 0.09
    for k, v in (("Specular IOR Level", 0.95), ("Metallic", 0.0)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    sky = PM._color_ramp(nt, hexcol("#1b2c3a")[:3], (0.30, 0.46, 0.60), pos=(0.15, 0.95), source=lw.outputs["Facing"])
    nt.links.new(sky.outputs["Color"], b.inputs["Base Color"])
    PM._rough_var(nt, b, 0.06, 0.16, scale=0.5)
    if "Alpha" in b.inputs:
        b.inputs["Alpha"].default_value = 0.55
    mg.use_backface_culling = False
    try:
        mg.surface_render_method = "BLENDED"
    except Exception:
        try:
            mg.blend_method = "BLEND"
        except Exception:
            pass
    m["glass"] = mg
    m["mark"] = PM._grain_mat(
        "valley_mark", "#e7e3d6", rough=0.82, spec=0.22, var=0.10, nscale=1.2,
        bump_scale=24.0, bump_strength=0.18, bump_dist=0.008, seed=10.2)
    # --- aircraft / metals
    m["body"] = _metal(PM._grain_mat(
        "valley_plane_body", "#e6e6e2", rough=0.34, spec=0.55, var=0.06, nscale=0.5,
        bump_scale=10.0, bump_strength=0.18, bump_dist=0.008, rough_var=(0.28, 0.45), seed=11.0), 0.10, 0.65)
    m["stripe"] = _metal(PM._grain_mat(
        "valley_plane_stripe", "#2e5f9e", rough=0.34, spec=0.55, var=0.08, nscale=0.6,
        bump_scale=10.0, bump_strength=0.16, bump_dist=0.008, rough_var=(0.28, 0.45), seed=12.2), 0.10, 0.65)
    m["red"] = _metal(PM._grain_mat(
        "valley_plane_red", "#b3392f", rough=0.36, spec=0.55, var=0.08, nscale=0.6,
        bump_scale=10.0, bump_strength=0.16, bump_dist=0.008, seed=13.1), 0.10, 0.65)
    m["dark"] = _metal(PM._grain_mat(
        "valley_plane_dark", "#4a4f55", rough=0.40, spec=0.45, var=0.10, nscale=0.8,
        bump_scale=12.0, bump_strength=0.18, bump_dist=0.010, seed=14.0), 0.25)
    m["prop"] = PM._grain_mat(
        "valley_prop_blade", "#24272c", rough=0.42, spec=0.50, var=0.10, nscale=1.0,
        bump_scale=22.0, bump_strength=0.20, bump_dist=0.008, seed=15.5)
    m["tire"] = PM._grain_mat(
        "valley_tire_rubber", "#18191c", rough=0.88, spec=0.20, var=0.12, nscale=1.2,
        bump_scale=26.0, bump_strength=0.25, bump_dist=0.010, seed=16.8)
    m["sock_orange"] = PM._cloth("valley_windsock_orange", "#e2681f", rough=0.86, two_sided=True,
                                 weave=18.0, var_w=0.10, var_t=0.12, seed=17.2)
    m["sock_white"] = PM._cloth("valley_windsock_white", "#efe9df", rough=0.86, two_sided=True,
                                weave=18.0, var_w=0.10, var_t=0.12, seed=18.4)
    # --- emissives (no lights)
    m["win_lit"] = _emit("valley_win_lit", "#ffca7a", 1.6)
    m["tower_glow"] = _emit("valley_tower_glow", "#cfe0a0", 1.3)
    m["lamp"] = _emit("valley_lamp_apron", "#ffe0ad", 2.8)
    m["edge"] = _emit("valley_rwy_edge", "#eef6ff", 3.4)
    m["amber"] = _emit("valley_rwy_amber", "#ffaa33", 3.6)
    m["beacon"] = _emit("valley_rwy_beacon", "#ff3322", 4.5)
    return m


# ------------------------------------------------------------------ Template geometry helpers

def _tq(t, matl, pts):
    mi = t._mat(matl)
    o = len(t._verts)
    t._verts.extend(pts)
    t._faces.append(tuple(range(o, o + len(pts))))
    t._fidx.append(mi)
    t._fuvs.append(t._face_box_uvs(pts))


def _rot3(p, rx, ry, rz):
    x, y, z = p
    if rx:
        c, s = math.cos(rx), math.sin(rx)
        y, z = y * c - z * s, y * s + z * c
    if ry:
        c, s = math.cos(ry), math.sin(ry)
        x, z = x * c + z * s, -x * s + z * c
    if rz:
        c, s = math.cos(rz), math.sin(rz)
        x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def _trbox(t, matl, center, size, rx=0.0, ry=0.0, rz=0.0):
    """Arbitrarily rotated box (radians) appended to a Template."""
    cx, cy, cz = center
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    pts = []
    for (x, y, z) in ((-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                      (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)):
        rx_, ry_, rz_ = _rot3((x, y, z), rx, ry, rz)
        pts.append((cx + rx_, cy + ry_, cz + rz_))
    mi = t._mat(matl)
    o = len(t._verts)
    t._verts.extend(pts)
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        t._faces.append(tuple(o + i for i in f))
        t._fidx.append(mi)
        t._fuvs.append(t._face_box_uvs([pts[i] for i in f]))


def _trod(t, matl, p0, p1, w, h=None):
    """Oriented rectangular rod between two points (struts, legs, rails)."""
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    sl = math.hypot(dy, dx)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux, uy, uz = dy * sz - dz * sy, dz * sx - dx * sz, dx * sy - dy * sx
    sw, hw = w * 0.5, h * 0.5
    pts = []
    for (px, py, pz) in (p0, p1):
        for (a, c) in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            pts.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    mi = t._mat(matl)
    o = len(t._verts)
    t._verts.extend(pts)
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        t._faces.append(tuple(o + i for i in f))
        t._fidx.append(mi)
        t._fuvs.append(t._face_box_uvs([pts[i] for i in f]))


def _tlathe(t, matl, profile, center=(0.0, 0.0, 0.0), axis="z", segs=16, caps=True, smooth=True):
    """Revolve (radius, axial) profile around `axis` at `center`; shared ring verts so smooth shading works."""
    cx, cy, cz = center

    def xf(p):
        x, y, z = p
        if axis == "y":     # local z (axial) -> world +y, proper rotation about x
            return (x + cx, z + cy, -y + cz)
        if axis == "x":     # local z (axial) -> world +x, proper rotation about y
            return (z + cx, y + cy, -x + cz)
        return (x + cx, y + cy, z + cz)

    mi = t._mat(matl)
    f0 = len(t._faces)
    rings = []
    for (r, a) in profile:
        if r <= 1e-4:
            idx = len(t._verts)
            t._verts.append(xf((0.0, 0.0, a)))
            rings.append([idx])
        else:
            ids = []
            for i in range(segs):
                idx = len(t._verts)
                t._verts.append(xf((r * math.cos(_TAU * i / segs),
                                    r * math.sin(_TAU * i / segs), a)))
                ids.append(idx)
            rings.append(ids)

    def add(face):
        t._faces.append(tuple(face))
        t._fidx.append(mi)
        t._fuvs.append(t._face_box_uvs([t._verts[i] for i in face]))

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1 and len(r1) == segs:
            for i in range(segs):
                add((r0[0], r1[(i + 1) % segs], r1[i]))
        elif len(r0) == segs and len(r1) == 1:
            for i in range(segs):
                add((r0[i], r0[(i + 1) % segs], r1[0]))
        elif len(r0) == segs and len(r1) == segs:
            for i in range(segs):
                j = (i + 1) % segs
                add((r0[i], r0[j], r1[j], r1[i]))
    if caps:
        if len(rings[0]) == segs:
            add(tuple(reversed(rings[0])))
        if len(rings[-1]) == segs:
            add(tuple(rings[-1]))
    f1 = len(t._faces)
    if smooth:
        if not hasattr(t, "_smooth"):
            t._smooth = []
        t._smooth.append((f0, f1))
    return f1


def _apply_smooth(t):
    me = t.mesh()
    for (f0, f1) in getattr(t, "_smooth", ()):
        for i in range(f0, min(f1, len(me.polygons))):
            me.polygons[i].use_smooth = True
    me.update()


def _place(t, x, y, z, yaw=0.0, scale=1.0, name=None, shadow=True):
    ob = t.place(x, y, yaw=yaw, z=z, scale=scale, name=name)
    if not shadow:
        try:
            ob.visible_shadow = False
        except Exception:
            pass
    return ob


# ------------------------------------------------------------------ shared templates: ATR-72, prop, Cessna

def _wing_half(t, matl, side, x0, x1, yle0, yte0, yle1, yte1, zb, zt):
    """Tapered wing/fin panel; `side` +1/-1 mirrors X and flips winding."""
    def P(x, y, z):
        return (side * x, y, z)
    A0, D0 = P(x0, yte0, zb), P(x0, yle0, zb)
    B0, C0 = P(x1, yte1, zb), P(x1, yle1, zb)
    A1, D1 = P(x0, yte0, zt), P(x0, yle0, zt)
    B1, C1 = P(x1, yte1, zt), P(x1, yle1, zt)
    if side > 0:
        faces = ((A1, B1, C1, D1), (A0, D0, C0, B0), (D0, D1, C1, C0),
                 (A0, B0, B1, A1), (B0, C0, C1, B1))
    else:
        faces = tuple(tuple(reversed(f)) for f in (
            (A1, B1, C1, D1), (A0, D0, C0, B0), (D0, D1, C1, C0),
            (A0, B0, B1, A1), (B0, C0, C1, B1)))
    for f in faces:
        _tq(t, matl, f)


def _atr_template(m):
    t = Template("valley_atr72")
    ZC = 2.95
    prof = [(-8.3, 0.10), (-8.05, 0.44), (-7.45, 0.80), (-6.3, 1.03), (-4.4, 1.15), (-1.5, 1.20),
            (2.0, 1.20), (4.8, 1.12), (6.4, 0.94), (7.4, 0.68), (8.0, 0.38), (8.25, 0.10)]
    _tlathe(t, m["body"], [(r, y) for (y, r) in prof], center=(0, 0, ZC), axis="y", segs=20)
    # blue/red livery bands around fuselage
    for (y0, y1, matl) in ((0.9, 1.7, m["stripe"]), (1.7, 2.15, m["red"])):
        _tlathe(t, matl, [(1.206, y0), (1.206, y1)], center=(0, 0, ZC), axis="y", segs=20, caps=False)
    # passenger window band + individual panes
    for s in (-1, 1):
        _trbox(t, m["glass"], (s * 1.155, -0.3, 3.28), (0.06, 8.4, 0.44))
        for i in range(11):
            _trbox(t, m["glass"], (s * 1.195, -4.15 + i * 0.76, 3.28), (0.05, 0.46, 0.32))
    # cockpit windshield
    _trbox(t, m["glass"], (0.0, 7.28, 3.38), (1.05, 0.42, 0.55), rx=math.radians(-28))
    for s in (-1, 1):
        _trbox(t, m["glass"], (s * 0.68, 6.72, 3.42), (0.42, 1.05, 0.50), rz=s * math.radians(-24))
    # high wing + winglets
    for s in (-1, 1):
        _wing_half(t, m["body"], s, 0.95, 10.6, 2.55, -0.45, 1.75, 0.55, 4.02, 4.30)
        _trbox(t, m["stripe"], (s * 10.68, 1.15, 4.78), (0.14, 1.05, 1.25), ry=s * math.radians(-28))
    # T-tail vertical fin, livery stripes, horizontal stabilizer
    def fin(matl, xh, yr0, yr1, z0, yt0, yt1, z1):
        _tprism8_box(t, matl, [
            (-xh, yr1, z0), (xh, yr1, z0), (xh, yr0, z0), (-xh, yr0, z0),
            (-xh, yt1, z1), (xh, yt1, z1), (xh, yt0, z1), (-xh, yt0, z1)])
    fin(m["body"], 0.17, -5.5, -8.15, 4.0, -7.05, -8.5, 7.25)
    fin(m["stripe"], 0.185, -6.02, -8.29, 5.05, -6.98, -8.34, 5.85)
    fin(m["red"], 0.186, -6.18, -8.32, 5.85, -7.02, -8.36, 6.25)
    for s in (-1, 1):
        _wing_half(t, m["body"], s, 0.0, 3.25, -6.95, -8.35, -7.55, -8.55, 7.02, 7.20)
    # twin turboprop nacelles
    nprof = [(-1.9, 0.16), (-1.6, 0.38), (-0.9, 0.52), (0.9, 0.56), (1.9, 0.44), (2.3, 0.26)]
    for s in (-1, 1):
        _tlathe(t, m["body"], [(r, y) for (y, r) in nprof], center=(s * 4.35, 0.2, 3.32),
                axis="y", segs=14)
        _tlathe(t, m["dark"], [(0.34, -2.05), (0.34, -1.86)], center=(s * 4.35, 0.2, 3.32),
                axis="y", segs=12)
    # tricycle landing gear (wheels touch z=0)
    def wheel(cx, cy, r, w):
        _tlathe(t, m["tire"], [(0.02, -w * 0.5), (r * 0.92, -w * 0.42), (r, -w * 0.2),
                               (r, w * 0.2), (r * 0.92, w * 0.42), (0.02, w * 0.5)],
                center=(cx, cy, r), axis="x", segs=14)
        _tlathe(t, m["dark"], [(0.03, -w * 0.56), (r * 0.46, -w * 0.56), (r * 0.46, w * 0.56),
                               (0.03, w * 0.56)], center=(cx, cy, r), axis="x", segs=10)
    for s in (-1, 1):
        _trod(t, m["steel_dark"], (s * 0.55, -1.55, 1.85), (s * 1.65, -1.55, 0.42), 0.16, 0.20)
        _trod(t, m["steel_dark"], (s * 0.35, -1.55, 1.85), (s * 1.10, -1.55, 0.44), 0.10, 0.14)
        wheel(s * 1.72, -1.55, 0.42, 0.32)
    _trod(t, m["steel_dark"], (0.0, 5.45, 1.78), (0.0, 5.45, 0.32), 0.14, 0.18)
    wheel(0.0, 5.45, 0.30, 0.22)
    _apply_smooth(t)
    return t


def _tprism8_box(t, matl, pts, mats=None):
    """8 corners in box order (bottom CCW viewed from +z: 0(-,-) 1(+,-) 2(+,+) 3(-,+), then top 4..7)."""
    faces = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    for k, f in enumerate(faces):
        _tq(t, mats[k] if mats else matl, [pts[i] for i in f])


def _prop_template(m):
    t = Template("valley_atr_prop")
    _tlathe(t, m["dark"], [(0.02, -0.42), (0.20, -0.34), (0.26, -0.05), (0.22, 0.30), (0.05, 0.55)],
            center=(0, 0, 0), axis="y", segs=12)
    for k in range(6):
        a = _TAU * k / 6.0
        _trbox(t, m["prop"], (0.86 * math.cos(a), 0.0, 0.86 * math.sin(a)),
               (1.38, 0.07, 0.24), ry=-a)
        _trbox(t, m["stripe"], (1.43 * math.cos(a), 0.0, 1.43 * math.sin(a)),
               (0.16, 0.075, 0.25), ry=-a)
    _apply_smooth(t)
    return t


def _cessna_template(m):
    t = Template("valley_cessna_bush")
    ZC = 1.95
    prof = [(-5.3, 0.08), (-5.1, 0.28), (-4.6, 0.50), (-3.4, 0.72), (-1.0, 0.86), (1.6, 0.86),
            (3.2, 0.74), (4.4, 0.52), (4.95, 0.30), (5.15, 0.08)]
    _tlathe(t, m["body"], [(r, y) for (y, r) in prof], center=(0, 0, ZC), axis="y", segs=16)
    _tlathe(t, m["red"], [(0.875, -0.6), (0.875, 0.0)], center=(0, 0, ZC), axis="y", segs=16, caps=False)
    _tlathe(t, m["stripe"], [(0.876, 0.0), (0.876, 0.45)], center=(0, 0, ZC), axis="y", segs=16, caps=False)
    # cockpit side glazing + windshield
    for s in (-1, 1):
        _trbox(t, m["glass"], (s * 0.83, 1.45, 2.28), (0.07, 2.0, 0.62))
        _trbox(t, m["glass"], (s * 0.72, 2.55, 2.30), (0.07, 1.1, 0.58), rz=s * math.radians(-22))
    _trbox(t, m["glass"], (0.0, 3.05, 2.38), (0.95, 0.36, 0.62), rx=math.radians(-30))
    # high wing + struts
    for s in (-1, 1):
        _wing_half(t, m["body"], s, 0.55, 5.6, 0.55, -0.75, 0.35, -0.55, 2.72, 2.92)
        _trod(t, m["steel_dark"], (s * 0.72, 0.35, 1.62), (s * 2.65, 0.30, 2.72), 0.07, 0.09)
        _trod(t, m["steel_dark"], (s * 0.72, 0.35, 1.62), (s * 2.65, -0.45, 2.72), 0.05, 0.06)
    # nose spinner + fixed two-blade propeller
    _tlathe(t, m["red"], [(0.32, 0.0), (0.30, 0.12), (0.22, 0.32), (0.12, 0.52), (0.02, 0.66)],
            center=(0.0, 5.0, ZC), axis="y", segs=10)
    _trbox(t, m["prop"], (0.0, 5.32, ZC), (0.13, 0.05, 2.35))
    for s in (-1, 1):
        _trbox(t, m["stripe"], (0.0, 5.32, ZC + s * 1.03), (0.145, 0.055, 0.28))
    # tail fin + tailplane
    _tprism8_box(t, m["body"], [
        (-0.09, -4.85, 2.32), (0.09, -4.85, 2.32), (0.09, -3.25, 2.32), (-0.09, -3.25, 2.32),
        (-0.07, -5.15, 4.42), (0.07, -5.15, 4.42), (0.07, -4.35, 4.42), (-0.07, -4.35, 4.42)])
    _tprism8_box(t, m["red"], [
        (-0.095, -4.72, 3.45), (0.095, -4.72, 3.45), (0.095, -3.95, 3.45), (-0.095, -3.95, 3.45),
        (-0.085, -4.94, 3.85), (0.085, -4.94, 3.85), (0.085, -4.42, 3.85), (-0.085, -4.42, 3.85)])
    for s in (-1, 1):
        _wing_half(t, m["body"], s, 0.0, 1.95, -4.0, -5.0, -4.45, -5.05, 2.42, 2.55)
    # fixed gear with wheel pants + tailwheel
    for s in (-1, 1):
        _trod(t, m["steel_dark"], (s * 0.55, 0.9, 1.35), (s * 1.15, 0.9, 0.36), 0.08, 0.10)
        _tlathe(t, m["tire"], [(0.02, -0.11), (0.30, -0.11), (0.30, 0.11), (0.02, 0.11)],
                center=(s * 1.18, 0.9, 0.30), axis="x", segs=12)
        _trbox(t, m["body"], (s * 1.18, 0.9, 0.44), (0.24, 0.86, 0.36))
    _trod(t, m["steel_dark"], (0.0, -4.55, 1.45), (0.0, -4.75, 0.16), 0.06, 0.07)
    _tlathe(t, m["tire"], [(0.02, -0.06), (0.16, -0.06), (0.16, 0.06), (0.02, 0.06)],
            center=(0.0, -4.75, 0.16), axis="x", segs=10)
    _apply_smooth(t)
    return t


def _windsock_template(m):
    t = Template("valley_windsock_cone")
    # origin at mast attachment; cone streams along +X with 5 alternating stripes
    n = 5
    x0, x1 = 0.0, 3.2
    r0, r1 = 0.50, 0.16
    segs = 10
    for k in range(n):
        xa = x0 + (x1 - x0) * k / n
        xb = x0 + (x1 - x0) * (k + 1) / n
        ra = r0 + (r1 - r0) * k / n
        rb = r0 + (r1 - r0) * (k + 1) / n
        matl = m["sock_orange"] if k % 2 == 0 else m["sock_white"]
        for i in range(segs):
            a0, a1 = _TAU * i / segs, _TAU * (i + 1) / segs
            p = ((xa, ra * math.cos(a0), ra * math.sin(a0)), (xa, ra * math.cos(a1), ra * math.sin(a1)),
                 (xb, rb * math.cos(a1), rb * math.sin(a1)), (xb, rb * math.cos(a0), rb * math.sin(a0)))
            _tq(t, matl, p)
    return t


# ------------------------------------------------------------------ POX building templates

def _hangar_template(m):
    t = Template("valley_hangar")
    tin, steel, dark, conc = m["tin"], m["steel_dark"], m["dark"], m["concrete"]
    _trbox(t, conc, (0, 0, 0.12), (27.0, 19.0, 0.24))
    _trbox(t, tin, (-12.85, 0, 1.82), (0.30, 18.0, 3.16))
    _trbox(t, tin, (12.85, 0, 1.82), (0.30, 18.0, 3.16))
    _trbox(t, tin, (0, -8.85, 1.82), (25.4, 0.30, 3.16))
    _trbox(t, tin, (-11.95, 8.85, 1.82), (2.1, 0.30, 3.16))
    _trbox(t, tin, (11.95, 8.85, 1.82), (2.1, 0.30, 3.16))
    # circular-segment arched corrugated roof (12 segments) + inner dark ceiling
    n = 12
    xs = [-13.0 + 26.0 * i / n for i in range(n + 1)]
    zs = [3.4 + 4.6 * math.sqrt(max(0.0, 1.0 - (x / 13.0) ** 2)) for x in xs]
    for i in range(n):
        x0, x1, z0, z1 = xs[i], xs[i + 1], zs[i], zs[i + 1]
        _tq(t, tin, [(x0, -9.0, z0), (x1, -9.0, z1), (x1, 9.0, z1), (x0, 9.0, z0)])
        _tq(t, dark, [(x0, 9.0, z0 - 0.16), (x1, 9.0, z1 - 0.16), (x1, -9.0, z1 - 0.16), (x0, -9.0, z0 - 0.16)])
        # arched gable infill above side walls on front (+y) and back (-y)
        _tq(t, tin, [(x0, 8.85, 3.4), (x0, 8.85, z0), (x1, 8.85, z1), (x1, 8.85, 3.4)])
        _tq(t, tin, [(x0, -8.85, z0), (x0, -8.85, 3.4), (x1, -8.85, 3.4), (x1, -8.85, z1)])
    # open-bay shadow recess + steel portal frame on the +y face
    _trbox(t, dark, (0, 8.95, 3.02), (21.0, 0.12, 5.56))
    _trbox(t, steel, (-10.65, 9.06, 3.05), (0.38, 0.45, 5.6))
    _trbox(t, steel, (10.65, 9.06, 3.05), (0.38, 0.45, 5.6))
    _trbox(t, steel, (0, 9.06, 5.72), (21.7, 0.45, 0.36))
    # steel-truss arch ribs
    for y in (-8.7, -4.35, 0.0, 4.35, 8.7):
        pts = [(x, y, z - 0.14) for x, z in zip(xs, zs)]
        for a, b in zip(pts, pts[1:]):
            _trod(t, steel, a, b, 0.18, 0.22)
    # sliding ribbed doors + overhead track rails
    for (px, w) in ((-7.4, 5.6), (9.4, 5.6)):
        _trbox(t, tin, (px, 9.22, 3.0), (w, 0.18, 5.2))
        for rz in (1.1, 2.5, 3.9):
            _trbox(t, steel, (px, 9.34, rz), (w, 0.08, 0.14))
    for zz in (5.78, 6.02):
        _trbox(t, steel, (0, 9.32, zz), (27.6, 0.14, 0.12))
    # rooftop ventilator ridges
    for vy in (-5.2, 0.0, 5.2):
        _trbox(t, steel, (0.0, vy, 8.42), (1.25, 2.3, 0.55))
        _trbox(t, conc, (0.0, vy, 8.76), (1.45, 2.5, 0.16))
    return t


def _terminal_template(m):
    t = Template("valley_terminal")
    brick, glass, steel, dark, conc = m["brick"], m["glass"], m["steel_roof"], m["steel_dark"], m["concrete"]
    # brick core block
    _trbox(t, brick, (0.0, -1.7, 4.42), (45.0, 8.2, 8.35))
    _trbox(t, conc, (0.0, -1.5, 0.12), (46.5, 11.6, 0.24))
    # terracotta piers along airside facade
    xs_p = [-21.5 + i * (43.0 / 7.0) for i in range(8)]
    for px in xs_p:
        _trbox(t, brick, (px, 5.2, 4.35), (1.15, 2.0, 8.4))
        _trbox(t, conc, (px, 5.2, 0.35), (1.45, 2.3, 0.5))
    # tilted curtain-wall glass bays with mullion ribs + interior warm cards
    bayw = (43.0 / 7.0) - 1.15
    tilt = -math.atan2(1.25, 8.2)
    for i in range(7):
        cx = -21.5 + (i + 0.5) * (43.0 / 7.0)
        _trbox(t, glass, (cx, 5.95, 4.35), (bayw, 0.12, 8.4), rx=tilt)
        for sx in (-bayw * 0.26, bayw * 0.26):
            _trbox(t, steel, (cx + sx, 5.99, 4.35), (0.10, 0.17, 8.4), rx=tilt)
        for dz in (-2.9, 0.0, 2.9):
            _trbox(t, steel, (cx, 5.95 + dz * 0.152, 4.35 + dz), (bayw, 0.15, 0.12), rx=tilt)
        if i in (0, 1, 3, 5, 6):
            _trbox(t, m["win_lit"], (cx, 4.45, 4.4), (bayw - 0.7, 0.08, 5.2))
    # sweeping cantilevered steel roof (parabolic sweep, airside overhang to y=+10.8)
    ys = [-9.5 + 20.3 * i / 8.0 for i in range(9)]
    rz = [9.25 - 0.010 * (y - 0.4) ** 2 for y in ys]
    for i in range(8):
        y0, y1, z0, z1 = ys[i], ys[i + 1], rz[i], rz[i + 1]
        _tq(t, steel, [(-24.5, y0, z0), (24.5, y0, z0), (24.5, y1, z1), (-24.5, y1, z1)])
        _tq(t, dark, [(-24.5, y1, z1 - 0.22), (24.5, y1, z1 - 0.22), (24.5, y0, z0 - 0.22), (-24.5, y0, z0 - 0.22)])
        _tq(t, steel, [(-24.5, y0, z0), (-24.5, y1, z1), (-24.5, y1, z1 - 0.22), (-24.5, y0, z0 - 0.22)])
        _tq(t, steel, [(24.5, y0, z0 - 0.22), (24.5, y1, z1 - 0.22), (24.5, y1, z1), (24.5, y0, z0)])
    _trbox(t, steel, (0.0, 10.8, rz[-1] - 0.11), (49.0, 0.28, 0.34))
    _trbox(t, steel, (0.0, -9.5, rz[0] - 0.11), (49.0, 0.28, 0.34))
    # recessed landside arrival canopy + columns + lit entrance
    _trbox(t, steel, (0.0, -9.2, 3.90), (36.0, 6.4, 0.32))
    _trbox(t, dark, (0.0, -9.2, 3.70), (35.4, 5.8, 0.10))
    for cx in (-16.0, -5.5, 5.5, 16.0):
        _trbox(t, conc, (cx, -11.9, 1.95), (0.55, 0.55, 3.55))
    _trbox(t, dark, (0.0, -5.86, 2.20), (30.0, 0.16, 2.6))
    for lx in (-9.0, 0.0, 9.0):
        _trbox(t, m["win_lit"], (lx, -5.75, 2.15), (4.2, 0.08, 2.15))
    return t


def _tower_template(m):
    t = Template("valley_tower")
    conc, steel, dark, glass = m["concrete"], m["steel_roof"], m["steel_dark"], m["glass"]
    _tlathe(t, conc, [(0.02, 0.0), (6.0, 0.0), (6.0, 0.55), (0.02, 0.55)], segs=16, smooth=False)
    _tlathe(t, conc, [(4.4, 0.55), (4.3, 0.9), (3.35, 21.4), (3.3, 21.5)], segs=8, smooth=False)
    # recessed stairwell slits on four alternate faces
    for k in (0, 2, 4, 6):
        a = math.radians(22.5 + k * 45.0)
        for sz in (7.0, 12.0, 17.0):
            r = 4.3 - (sz - 0.9) * (0.95 / 20.5) + 0.01
            _trbox(t, dark, (r * math.cos(a), r * math.sin(a), sz), (0.55, 0.22, 3.0), rz=a + math.pi * 0.5)
    # cantilevered observation deck + railing
    _tlathe(t, conc, [(0.02, 21.5), (5.5, 21.5), (5.75, 21.72), (5.75, 22.1), (0.02, 22.1)], segs=8,
            smooth=False)
    ring = [(5.35 * math.cos(_TAU * k / 8.0), 5.35 * math.sin(_TAU * k / 8.0)) for k in range(8)]
    for k in range(8):
        px, py = ring[k]
        _trbox(t, steel, (px, py, 22.58), (0.11, 0.11, 0.96), rz=_TAU * k / 8.0)
        qx, qy = ring[(k + 1) % 8]
        _trod(t, steel, (px, py, 23.06), (qx, qy, 23.06), 0.09, 0.09)
        _trod(t, steel, (px, py, 22.62), (qx, qy, 22.62), 0.07, 0.07)
    # flared tilted 360 glass cab + mullions + instrument glow core
    _tlathe(t, glass, [(3.35, 22.1), (4.75, 25.45)], segs=8, caps=False)
    _tlathe(t, steel, [(3.36, 22.02), (3.55, 22.02), (3.55, 22.32), (3.36, 22.32)], segs=8)
    for k in range(8):
        a = _TAU * k / 8.0
        _trod(t, steel, (3.36 * math.cos(a), 3.36 * math.sin(a), 22.1),
              (4.78 * math.cos(a), 4.78 * math.sin(a), 25.5), 0.15, 0.16)
    _tlathe(t, m["tower_glow"], [(0.02, 22.15), (2.55, 22.15), (2.55, 25.25), (0.02, 25.25)], segs=16)
    _tlathe(t, steel, [(0.02, 25.4), (5.4, 25.4), (5.6, 25.64), (5.6, 26.0), (0.02, 26.0)], segs=8,
            smooth=False)
    _trbox(t, dark, (0.0, -1.7, 26.42), (2.3, 1.7, 0.84))
    _trod(t, steel, (1.5, -1.1, 26.0), (1.5, -1.1, 30.05), 0.14, 0.14)
    _apply_smooth(t)
    return t


def _radar_template(m):
    t = Template("valley_radar")
    steel, dish = m["steel_dark"], m["steel_roof"]
    _tlathe(t, steel, [(0.95, 0.0), (0.95, 0.32), (0.55, 0.5), (0.55, 1.15), (0.72, 1.26)], segs=12)
    _trbox(t, steel, (0.0, 0.18, 1.42), (0.42, 0.42, 0.62))
    _tlathe(t, dish, [(0.02, 0.0), (0.62, 0.10), (1.18, 0.38), (1.62, 0.74)],
            center=(0.0, 0.25, 1.58), axis="y", segs=16, caps=False)
    _trod(t, steel, (0.0, 1.0, 1.58), (0.0, 1.95, 1.58), 0.09, 0.09)
    _trbox(t, steel, (0.0, 1.98, 1.58), (0.26, 0.24, 0.26))
    _apply_smooth(t)
    return t


def _beacon_template(m):
    t = Template("valley_beacon")
    _tlathe(t, m["beacon"], [(0.02, -0.36), (0.28, -0.30), (0.36, 0.0), (0.28, 0.30), (0.02, 0.36)],
            segs=10)
    _apply_smooth(t)
    return t


def _jetbridge_template(m):
    t = Template("valley_jetbridge")
    tin, steel, dark, conc, glass = m["tin"], m["steel_dark"], m["dark"], m["concrete"], m["glass"]
    # rotunda tower (base fixed to terminal facade)
    _tlathe(t, conc, [(0.02, 0.0), (1.85, 0.0), (1.85, 2.85), (0.02, 2.85)], segs=14, smooth=False)
    _tlathe(t, tin, [(0.02, 2.85), (1.85, 2.85), (1.85, 4.75), (1.55, 4.95), (0.02, 4.95)], segs=14)
    # accordion tunnel (ribbed segments) along +Y, cab floor ~2.6 m
    ty0, ty1 = 1.1, 16.9
    tcy, tlen = (ty0 + ty1) * 0.5, ty1 - ty0
    _trbox(t, tin, (0.0, tcy, 3.55), (2.2, tlen, 1.86))
    _trbox(t, dark, (0.0, tcy, 2.64), (2.04, tlen, 0.10))
    _trbox(t, steel, (0.0, tcy, 4.50), (0.32, tlen, 0.14))
    for i in range(12):
        _trbox(t, steel, (0.0, 1.60 + i * 1.25, 3.55), (2.44, 0.24, 2.06))
    # end cab with glazing
    _trbox(t, dark, (0.0, 18.05, 2.30), (2.8, 2.0, 0.20))
    _trbox(t, tin, (0.0, 18.05, 3.52), (3.0, 2.3, 2.24))
    _trbox(t, glass, (0.0, 19.24, 3.82), (2.3, 0.08, 0.72))
    for sx in (-1.52, 1.52):
        _trbox(t, glass, (sx, 18.10, 3.82), (0.08, 1.7, 0.72))
    # mid support column
    _trbox(t, conc, (0.0, 8.8, 1.32), (0.62, 0.62, 2.64))
    # twin wheel bogies (wheels touch z=0)
    for sx in (-1, 1):
        _trbox(t, steel, (sx * 1.02, 15.4, 1.52), (0.22, 0.22, 2.20))
        _trbox(t, steel, (sx * 1.30, 15.4, 0.55), (0.36, 1.65, 0.30))
        for wy in (14.85, 15.95):
            _tlathe(t, m["tire"], [(0.02, -0.16), (0.34, -0.16), (0.42, -0.08), (0.42, 0.08),
                                   (0.34, 0.16), (0.02, 0.16)],
                    center=(sx * 1.46, wy, 0.42), axis="x", segs=14)
            _tlathe(t, dark, [(0.02, -0.18), (0.17, -0.18), (0.17, 0.18), (0.02, 0.18)],
                    center=(sx * 1.46, wy, 0.42), axis="x", segs=10)
    _apply_smooth(t)
    return t


def _post_template(m):
    t = Template("valley_fence_post")
    t.box((0.0, 0.0, 1.3), (0.14, 0.14, 2.6), m["steel_dark"])
    t.box((0.0, 0.0, 2.64), (0.20, 0.20, 0.09), m["steel_dark"])
    return t


def _bead_template(name, matl, size=0.30):
    t = Template(name)
    t.box((0.0, 0.0, 0.0), (size, size, size * 0.85), matl)
    return t


def _seven_seg(B, matl, ch, cx, cy, z, w, h, t):
    # segment glyphs: T,B,M horizontal, UL/UR/LL/LR vertical
    use = {
        "0": ("T", "B", "UL", "UR", "LL", "LR"),
        "1": ("UR", "LR"),
        "2": ("T", "UR", "M", "LL", "B"),
        "3": ("T", "UR", "M", "LR", "B"),
    }[ch]
    x0, x1 = cx - w * 0.5, cx + w * 0.5
    y0, y1 = cy - h * 0.5, cy + h * 0.5
    ym0, ym1 = cy - t * 0.5, cy + t * 0.5
    for s in use:
        if s == "T":
            r = (x0, y1 - t, x1, y1)
        elif s == "B":
            r = (x0, y0, x1, y0 + t)
        elif s == "M":
            r = (x0, ym0, x1, ym1)
        elif s == "UL":
            r = (x0, ym1, x0 + t, y1 - t)
        elif s == "UR":
            r = (x1 - t, ym1, x1, y1 - t)
        elif s == "LL":
            r = (x0, y0 + t, x0 + t, ym0)
        else:
            r = (x1 - t, y0 + t, x1, ym0)
        K.quad(B, matl, r[0], r[1], r[2], r[3], z)


def _build_pox(B, m, post_t):
    z_pad, z_conn, z_taxi = 0.054, 0.0608, 0.062
    z_apron, z_rwy, z_skid, z_mark = 0.064, 0.066, 0.068, 0.070
    K.quad(B, m["grass"], *L.AIRPORT, z_pad)
    K.quad(B, m["apron"], *L.APRON, z_apron)
    # hangar taxilane apron + terminal forecourt/landside plaza
    K.quad(B, m["apron"], 868.0, -114.5, 950.0, -76.0, z_apron)
    K.quad(B, m["apron"], 894.0, -76.0, 946.0, -60.0, z_apron)
    # runway, taxiway, connectors
    rx0, ry0, rx1, ry1 = L.RUNWAY
    rcx = (rx0 + rx1) * 0.5
    K.quad(B, m["runway"], *L.RUNWAY, z_rwy)
    K.quad(B, m["runway"], *L.TAXIWAY, z_taxi)
    K.quad(B, m["runway"], 811.4, -170.0, 818.6, -158.0, z_conn)
    K.quad(B, m["runway"], 811.4, -70.0, 818.6, -58.0, z_conn)

    # --- rubber touchdown skid marks
    for (sy, n) in ((-244.0, 5), (-46.0, 5)):
        for i in range(n):
            sx = rcx + (i - (n - 1) * 0.5) * 1.15
            ln = 26.0 + (i % 3) * 5.0
            off = 0.0 if sy < -100 else -ln
            K.quad(B, m["skid"], sx - 0.42, sy + off, sx + 0.42, sy + off + ln, z_skid)
    # --- runway markings
    for i in range(8):
        kx = 783.4 + i * 2.7
        K.quad(B, m["mark"], kx, ry0 + 4.0, kx + 1.5, ry0 + 16.0, z_mark)
        K.quad(B, m["mark"], kx, ry1 - 16.0, kx + 1.5, ry1 - 4.0, z_mark)
    # side stripes
    for sx0 in (rx0 + 0.5, rx1 - 1.3):
        K.quad(B, m["mark"], sx0, ry0 + 20.0, sx0 + 0.8, ry1 - 20.0, z_mark)
    # designations "12" / "30"
    _seven_seg(B, m["mark"], "1", rcx - 2.0, -231.0, z_mark, 2.7, 7.6, 0.85)
    _seven_seg(B, m["mark"], "2", rcx + 2.0, -231.0, z_mark, 2.7, 7.6, 0.85)
    _seven_seg(B, m["mark"], "3", rcx - 2.0, -35.0, z_mark, 2.7, 7.6, 0.85)
    _seven_seg(B, m["mark"], "0", rcx + 2.0, -35.0, z_mark, 2.7, 7.6, 0.85)
    # touchdown bars + aiming-point blocks
    for yc in (-222.0, -212.0, -50.0, -40.0):
        for bx in (786.2, 800.4):
            K.quad(B, m["mark"], bx, yc - 2.4, bx + 3.4, yc + 2.4, z_mark)
    for (ay0, ay1) in ((-206.0, -186.0), (-76.0, -56.0)):
        K.quad(B, m["mark"], 785.5, ay0, 790.5, ay1, z_mark)
        K.quad(B, m["mark"], 799.5, ay0, 804.5, ay1, z_mark)
    # centreline dashes
    for i in range(6):
        dy0 = -180.0 + i * 18.0
        K.quad(B, m["mark"], rcx - 0.6, dy0, rcx + 0.6, dy0 + 10.0, z_mark)
    # taxiway yellow centerline, connectors, hold-short bars, apron lead-in
    K.quad(B, m["taxi_yellow"], 824.75, -197.0, 825.25, -23.0, 0.065)
    K.quad(B, m["taxi_yellow"], 811.8, -164.2, 818.8, -163.8, 0.064)
    K.quad(B, m["taxi_yellow"], 811.8, -64.2, 818.8, -63.8, 0.064)
    for hy in (-63.9, -61.9):
        K.quad(B, m["taxi_yellow"], 819.4, hy - 0.25, 830.6, hy + 0.25, 0.065)
    K.quad(B, m["taxi_yellow"], 832.0, -36.3, 862.0, -35.7, 0.066)
    K.quad(B, m["taxi_yellow"], 862.3, -35.9, 862.9, -24.7, 0.066)
    # parking stand stop bars at nose gears
    for (bgx, bgy) in ((862.6, -24.7), (904.6, -29.6)):
        K.quad(B, m["taxi_yellow"], bgx - 1.6, bgy - 0.18, bgx + 1.6, bgy + 0.18, 0.066)

    # --- perimeter security mesh fence (posts instanced, rails inside AIRPORT)
    ax0, ay0, ax1, ay1 = L.AIRPORT
    fx0, fy0, fx1, fy1 = ax0 + 3.0, ay0 + 3.0, ax1 - 3.0, ay1 - 3.0
    stations = []
    # south + north (skip gate gap x 891..923 on north side) + west + east
    xs_e = fx0 + 1.0
    while xs_e < fx1 - 0.5:
        stations.append((xs_e, fy0))
        if not (891.0 < xs_e < 923.0):
            stations.append((xs_e, fy1))
        xs_e += 6.0
    ys_e = fy0 + 6.0
    while ys_e < fy1 - 0.5:
        stations.append((fx0, ys_e))
        stations.append((fx1, ys_e))
        ys_e += 6.0
    for i, (sx, sy) in enumerate(stations):
        _place(post_t, sx, sy, z_pad, name="valley_fence_post_%03d" % i)
    for zz in (0.45, 1.65, 2.58):
        B.box((0.5 * (fx0 + fx1), fy0, z_pad + zz), (fx1 - fx0, 0.07, 0.07), m["steel_dark"])
        B.box((fx0, 0.5 * (fy0 + fy1), z_pad + zz), (0.07, fy1 - fy0, 0.07), m["steel_dark"])
        B.box((fx1, 0.5 * (fy0 + fy1), z_pad + zz), (0.07, fy1 - fy0, 0.07), m["steel_dark"])
        B.box((0.5 * (fx0 + 891.0), fy1, z_pad + zz), (891.0 - fx0, 0.07, 0.07), m["steel_dark"])
        B.box((0.5 * (923.0 + fx1), fy1, z_pad + zz), (fx1 - 923.0, 0.07, 0.07), m["steel_dark"])
    for gx in (891.0, 923.0):
        B.box((gx, fy1, z_pad + 1.5), (0.42, 0.42, 3.0), m["concrete"])

    # --- runway / taxiway / approach / PAPI emissive beads (instanced, no shadow)
    bead = _bead_template("valley_rwy_bead", m["edge"])
    bead_a = _bead_template("valley_rwy_bead_papi", m["amber"])
    beads = []
    for sy in (-254.0 + i * 12.0 for i in range(21)):
        beads.append((rx0 - 1.6, sy, m["edge"]))
        beads.append((rx1 + 1.6, sy, m["edge"]))
    for tx in (785.0, 790.0, 800.0, 805.0):
        beads.append((tx, ry0 - 4.0, m["edge"]))
        beads.append((tx, ry1 + 4.0, m["edge"]))
    for (tx, ty) in ((rcx, ry0 - 6.0), (rcx, ry0 - 9.5), (rcx, -268.5), (rcx - 2.6, -264.0), (rcx + 2.6, -264.0)):
        beads.append((tx, ty, m["edge"]))
    for py in (-206.0, -203.2, -200.4, -197.6, -57.6, -54.8, -52.0, -49.2):
        beads.append((rx1 + 3.4, py, m["amber"]))
    for i in range(12):
        ty = -190.0 + i * 14.0
        beads.append((817.2, ty, m["amber"]) if i % 2 == 0 else (832.8, ty, m["amber"]))
    for i, (bx, by, bm) in enumerate(beads):
        tpl = bead if bm is m["edge"] else bead_a
        _place(tpl, bx, by, z_pad + 0.16, name="valley_rwy_bead_%03d" % i, shadow=False)

    # --- apron light-mast poles (emissive heads only, zero lights)
    lamp_t = Template("valley_lamp_head")
    lamp_t.box((0.0, 0.0, 0.0), (0.95, 0.42, 0.22), m["lamp"])
    for i, (mx, my) in enumerate(((840.0, -52.0), (958.0, -52.0), (878.0, -90.0), (944.0, -68.0))):
        B.box((mx, my, z_apron + 6.0), (0.28, 0.28, 12.0), m["steel_dark"])
        B.box((mx, my, z_apron + 12.1), (1.7, 0.22, 0.16), m["steel_dark"])
        _place(lamp_t, mx, my, z_apron + 12.0, name="valley_apron_lamp_%d" % i, shadow=False)

    # --- windsock (822,-8): mast + striped cone swaying in the wind
    wx, wy = 824.0, -8.0
    B.box((wx, wy, z_pad + 3.25), (0.22, 0.22, 6.5), m["steel_dark"])
    B.box((wx, wy, z_pad + 0.25), (0.7, 0.7, 0.5), m["concrete"])
    sock_t = _windsock_template(m)
    sock = _place(sock_t, wx + 0.2, wy, z_pad + 6.15, name="valley_windsock")
    lifelib.register(sock, "sway", amp=16.0, freq=0.38, axis="z", gust=0.65, seed=21)

    # --- terminal + jet bridges
    term_t = _terminal_template(m)
    _place(term_t, 920.0, -62.0, z_apron, name="valley_terminal_pox")
    jb_t = _jetbridge_template(m)
    _place(jb_t, 908.0, -57.0, z_apron, name="valley_jetbridge_a")
    _place(jb_t, 931.0, -57.0, z_apron, name="valley_jetbridge_b")

    # --- control tower + spinning radar + pulsing beacon
    wx, wy = L.TOWER
    tower_t = _tower_template(m)
    _place(tower_t, wx, wy, z_apron, name="valley_control_tower")
    radar_t = _radar_template(m)
    # offset on the 5.6 m roof so the 1.95 m dish sweep clears the beacon mast + roof box
    radar = _place(radar_t, wx - 1.8, wy + 1.8, z_apron + 26.0, name="valley_tower_radar")
    lifelib.register(radar, "spin", speed=24.0, axis="z")
    beacon_t = _beacon_template(m)
    beacon = _place(beacon_t, wx + 1.5, wy - 1.1, z_apron + 30.25, name="valley_tower_beacon",
                    shadow=False)
    lifelib.register(beacon, "pulse", amp=0.55, freq=0.5)

    # --- arched hangars (Template x2)
    hang_t = _hangar_template(m)
    for i, (hx, hy) in enumerate(L.HANGARS):
        _place(hang_t, hx, hy, z_apron, name="valley_hangar_%d" % i)

    # --- ATR-72 aircraft (Template x3) + spinning prop discs (shared prop Template x6)
    atr_t = _atr_template(m)
    prop_t = _prop_template(m)
    planes = ((864.0, -30.0, z_apron, 15.0, 1.0), (904.0, -34.0, z_apron, -8.0, 0.82),
              (795.0, -214.0, z_rwy, 0.0, 0.90))
    for pi, (px, py, pz, yaw, sc) in enumerate(planes):
        _place(atr_t, px, py, pz, yaw=yaw, scale=sc, name="valley_atr_%d" % pi)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for si, sx in enumerate((-4.35, 4.35)):
            lx, ly, lz = sx * sc, 2.65 * sc, 3.32 * sc
            ox, oy = px + lx * c - ly * s, py + lx * s + ly * c
            prop = _place(prop_t, ox, oy, pz + lz, yaw=yaw, scale=sc,
                          name="valley_atr_%d_prop_%d" % (pi, si))
            lifelib.register(prop, "spin", speed=780.0 + pi * 60.0 + si * 23.0, axis="y",
                             phase=0.7 + pi * 1.3 + si * 2.1)


# ------------------------------------------------------------------ Old Pokhara Airport

def _old_terminal_template(m):
    t = Template("valley_old_terminal")
    cream, tin, steel, dark, glass = m["cream"], m["tin"], m["steel_dark"], m["dark"], m["glass"]
    # plinth + cream stucco hall
    _trbox(t, m["concrete"], (0.0, 0.0, 0.16), (24.7, 12.7, 0.32))
    _trbox(t, cream, (0.0, 0.0, 2.70), (24.0, 12.0, 4.8))
    # gable end walls
    for sx in (-12.0, 12.0):
        if sx > 0:
            _tq(t, cream, [(sx, 6.0, 5.1), (sx, 0.0, 7.15), (sx, -6.0, 5.1)])
        else:
            _tq(t, cream, [(sx, -6.0, 5.1), (sx, 0.0, 7.15), (sx, 6.0, 5.1)])
    # pitched corrugated tin roof (two slopes) + ridge cap
    _trbox(t, tin, (0.0, -3.35, 6.12), (25.2, 7.1, 0.22), rx=0.322)
    _trbox(t, tin, (0.0, 3.35, 6.12), (25.2, 7.1, 0.22), rx=-0.322)
    _trbox(t, steel, (0.0, 0.0, 7.26), (25.5, 0.55, 0.26))
    # front (south) sliding hangar bay + ribbed door + track
    _trbox(t, dark, (-4.6, -6.06, 2.25), (10.2, 0.16, 4.1))
    _trbox(t, steel, (-9.8, -6.18, 2.25), (0.32, 0.36, 4.2))
    _trbox(t, steel, (0.6, -6.18, 2.25), (0.32, 0.36, 4.2))
    _trbox(t, steel, (-4.6, -6.18, 4.42), (10.9, 0.36, 0.34))
    _trbox(t, tin, (2.2, -6.34, 2.3), (5.4, 0.16, 3.95))
    for rz in (0.9, 2.3, 3.7):
        _trbox(t, steel, (2.2, -6.44, rz), (5.4, 0.08, 0.13))
    # terminal windows + lit doorway on front-right
    for wx_ in (6.2, 8.2, 10.2):
        _trbox(t, glass, (wx_, -6.04, 2.85), (1.35, 0.10, 1.25))
    _trbox(t, dark, (7.2, -6.05, 1.45), (1.7, 0.12, 2.5))
    _trbox(t, m["win_lit"], (10.2, -6.02, 2.85), (1.1, 0.06, 1.0))
    _trbox(t, m["win_lit"], (6.2, -6.02, 2.85), (1.1, 0.06, 1.0))
    # rooftop control porch (cab with glass band + tin roof + antenna)
    _trbox(t, cream, (8.8, -1.4, 6.02), (3.5, 3.5, 2.1))
    _trbox(t, dark, (8.8, -1.4, 7.38), (3.72, 3.72, 1.05))
    _trbox(t, glass, (8.8, -3.28, 7.38), (3.5, 0.10, 1.0))
    _trbox(t, glass, (8.8, 0.48, 7.38), (3.5, 0.10, 1.0))
    _trbox(t, glass, (7.02, -1.4, 7.38), (0.10, 3.5, 1.0))
    _trbox(t, glass, (10.58, -1.4, 7.38), (0.10, 3.5, 1.0))
    _trbox(t, tin, (8.8, -1.4, 8.06), (4.15, 4.15, 0.26))
    _trod(t, steel, (9.9, -1.9, 8.2), (9.9, -1.9, 9.8), 0.08, 0.08)
    # side lean-to shed + vent stack
    _trbox(t, cream, (-10.8, 0.0, 2.0), (3.2, 8.0, 3.8))
    _trbox(t, tin, (-10.8, 0.0, 4.02), (3.8, 8.6, 0.20), rx=0.0, ry=0.0)
    _trbox(t, steel, (2.5, 2.5, 7.9), (0.55, 0.55, 1.4))
    return t


def _build_old(B, m, post_t):
    z_pad, z_apron, z_rwy, z_mark = 0.052, 0.058, 0.060, 0.064
    K.quad(B, m["grass"], *L.OLD_AIRPORT, z_pad)
    K.quad(B, m["apron"], 498.0, -156.0, 576.0, -128.0, z_apron)
    K.quad(B, m["apron"], 512.0, -128.0, 526.0, -124.0, 0.057)
    ox0, oy0, ox1, oy1 = L.OLD_RUNWAY
    K.quad(B, m["old_runway"], *L.OLD_RUNWAY, z_rwy)
    ocy = (oy0 + oy1) * 0.5
    # weathered centreline dashes
    lens = (8.0, 7.0, 8.0, 6.2, 7.6, 8.0, 6.6, 7.4, 8.0, 6.4)
    for i, ln in enumerate(lens):
        dx0 = 449.0 + i * 14.0
        K.quad(B, m["old_mark"], dx0, ocy - 0.6, dx0 + ln, ocy + 0.6, z_mark)
        if i % 3 == 1:
            K.quad(B, m["old_mark"], dx0 + ln * 0.42, ocy - 0.9, dx0 + ln * 0.56, ocy + 0.9, z_mark)
    # faded threshold bars at both ends
    for bx0 in (ox0 + 6.0, ox1 - 22.0):
        for k in range(4):
            K.quad(B, m["old_mark"], bx0 + k * 4.0, ocy - 5.5, bx0 + k * 4.0 + 2.2, ocy + 5.5, z_mark)
    # perimeter chain-link posts + top/mid wires (gap at east gate y -148..-136)
    ax0, ay0, ax1, ay1 = L.OLD_AIRPORT
    fx0, fy0, fx1, fy1 = ax0 + 3.0, ay0 + 3.0, ax1 - 3.0, ay1 - 3.0
    pts = []
    x = fx0
    while x <= fx1:
        pts.append((x, fy0))
        pts.append((x, fy1))
        x += 8.0
    y = fy0 + 8.0
    while y < fy1 - 1.0:
        if not (-148.0 < y < -136.0):
            pts.append((fx1, y))
        pts.append((fx0, y))
        y += 8.0
    for i, (sx, sy) in enumerate(pts):
        _place(post_t, sx, sy, z_pad, scale=0.85, name="valley_old_fence_post_%03d" % i)
    for zz in (0.35, 1.25, 2.2):
        B.box((0.5 * (fx0 + fx1), fy0, z_pad + zz), (fx1 - fx0, 0.06, 0.06), m["steel_dark"])
        B.box((fx0, 0.5 * (fy0 + fy1), z_pad + zz), (0.06, fy1 - fy0, 0.06), m["steel_dark"])
        B.box((fx1, 0.5 * (fy0 - 148.0), z_pad + zz), (0.06, -148.0 - fy0, 0.06), m["steel_dark"])
        B.box((fx1, 0.5 * (-136.0 + fy1), z_pad + zz), (0.06, fy1 + 136.0, 0.06), m["steel_dark"])
        B.box((0.5 * (fx0 + fx1), fy1, z_pad + zz), (fx1 - fx0, 0.06, 0.06), m["steel_dark"])
    # cream-and-tin terminal/hangar with control porch
    old_t = _old_terminal_template(m)
    _place(old_t, 516.0, -142.0, z_pad, name="valley_old_terminal")
    # detailed high-wing bush plane parked on concrete
    cess_t = _cessna_template(m)
    _place(cess_t, 546.0, -142.0, z_apron, yaw=18.0, scale=0.85, name="valley_old_cessna")


def build(M):
    m = _materials()
    B = Batch("valley_airport")
    post_t = _post_template(m)
    _build_pox(B, m, post_t)
    _build_old(B, m, post_t)
    B.build()
