"""Real-3D east lakes (Begnas & Rupa), terraced paddy fields, Kahun Danda trees, and shore boulders.

Owns only `valley_lakes.py`. Builds into the two shared batches `valley_lakes` and
`valley_greenery` plus instanced `townkit.Template` objects for foliage, reeds, and boats.
"""
import math
import random

import bpy

from sets import Batch, hexcol
from townkit import Template
import lifelib
import pokhara_props as PP

from . import valley_kit as K, valley_layout as L
from .materials import _rebuild, _grain_mat

_RECT_PAD = 4.0
_FIELDS = (
    (1045.0, 10.0, 68.0, 38.0),
    (725.0, 160.0, 50.0, 36.0),
    (1040.0, 325.0, 76.0, 44.0),
    (1255.0, 36.0, 82.0, 46.0),
    (745.0, 330.0, 56.0, 40.0),
    (1245.0, 340.0, 64.0, 38.0),
)
_PIER_ANGLES = ((-1.45, 0.55), (-1.50, 2.70))
_LAKE_Z = 0.082


def blocked(x, y):
    """Return True if (x, y) falls on a padded road, landmark, river, or east lake."""
    rects = (
        L.CITY_SLAB,
        L.BUS_PARK,
        L.OLD_AIRPORT,
        L.AIRPORT,
        L.HIGHWAY_BAGLUNG,
        L.HIGHWAY_SYANGJA,
        L.AVENUE,
        *L.HIGHWAY_KATHMANDU,
    )
    if any(L.in_rect(x, y, r, pad=_RECT_PAD) for r in rects):
        return True
    if L.in_east_lake(x, y, pad=4.0):
        return True
    if L.in_river(x, y, pad=L.RIVER_BANK_W + 6.0):
        return True
    bx, by, brx, bry, _ = L.BINDHYABASINI
    if L.in_ellipse(x, y, bx, by, brx + 8.0, bry + 8.0):
        return True
    kx, ky, krx, kry, _ = L.KAHUN_DANDA
    if L.in_ellipse(x, y, kx, ky, krx + 6.0, kry + 6.0):
        return True
    px, py, pr = L.PRITHVI_CHOWK
    if L.in_ellipse(x, y, px, py, pr + 6.0, pr + 6.0):
        return True
    return False


def _rect_blocked(x0, y0, x1, y1, step=4.0):
    nx = max(2, int(math.ceil((x1 - x0) / step)))
    ny = max(2, int(math.ceil((y1 - y0) / step)))
    for ix in range(nx + 1):
        x = x0 + (x1 - x0) * (ix / nx)
        for iy in range(ny + 1):
            y = y0 + (y1 - y0) * (iy / ny)
            if blocked(x, y):
                return True
    return False


# ------------------------------------------------------------------ materials


def _inp(node, name, value):
    try:
        node.inputs[name].default_value = value
        return True
    except KeyError:
        return False


def _mix_rgba(nt, fac_socket, col_a, col_b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    nt.links.new(fac_socket, n.inputs[0])
    n.inputs[6].default_value = col_a if isinstance(col_a, tuple) else hexcol(col_a)
    n.inputs[7].default_value = col_b if isinstance(col_b, tuple) else hexcol(col_b)
    return n.outputs[2]


def _lake_mat():
    """Deep reflective lake with distance-attenuated roughness (D8: 0.07 near -> 0.30 sky)."""
    m, nt, b = _rebuild("valley_lake", two_sided=False)
    m.diffuse_color = hexcol("#123b4c")
    _inp(b, "Metallic", 0.0)
    _inp(b, "IOR", 1.333)
    _inp(b, "Specular IOR Level", 0.90)

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 0.045
    n_big.inputs["Detail"].default_value = 4.0
    n_big.inputs["Roughness"].default_value = 0.55
    nt.links.new(pos, n_big.inputs["Vector"])

    # Deep-to-shallow water tone + sky fresnel lift (replaces old flat glint disc).
    water = _mix_rgba(nt, n_big.outputs["Fac"], "#07161f", "#246880")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    fres_map = nt.nodes.new("ShaderNodeMapRange")
    fres_map.clamp = True
    nt.links.new(lw.outputs["Facing"], fres_map.inputs[0])
    fres_map.inputs[1].default_value = 0.25
    fres_map.inputs[2].default_value = 1.0
    fres_map.inputs[3].default_value = 0.0
    fres_map.inputs[4].default_value = 0.55
    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    nt.links.new(fres_map.outputs[0], sky_mix.inputs[0])
    nt.links.new(water, sky_mix.inputs[6])
    sky_mix.inputs[7].default_value = hexcol("#7f9fbe")
    nt.links.new(sky_mix.outputs[2], b.inputs["Base Color"])

    # Distance-adaptive roughness: camera view distance drives near glass -> far satin sheen.
    cd = nt.nodes.new("ShaderNodeCameraData")
    vdist = None
    for nm in ("View Distance", "View Z Depth"):
        try:
            vdist = cd.outputs[nm]
            break
        except KeyError:
            pass
    if vdist is None:
        for out in cd.outputs:
            if "Distance" in out.name or "Depth" in out.name:
                vdist = out
                break
    r_mix = nt.nodes.new("ShaderNodeMapRange")
    r_mix.clamp = True
    r_mix.interpolation_type = "SMOOTHSTEP"
    if vdist is not None:
        nt.links.new(vdist, r_mix.inputs[0])
        r_mix.inputs[1].default_value = 110.0
        r_mix.inputs[2].default_value = 450.0
        r_mix.inputs[3].default_value = 0.07
        r_mix.inputs[4].default_value = 0.30
    else:
        r_mix.inputs[1].default_value = 0.0
        r_mix.inputs[2].default_value = 1.0
        r_mix.inputs[3].default_value = 0.07
        r_mix.inputs[4].default_value = 0.30
    r_var = nt.nodes.new("ShaderNodeMapRange")
    r_var.clamp = True
    nt.links.new(n_big.outputs["Fac"], r_var.inputs[0])
    r_var.inputs[1].default_value = 0.30
    r_var.inputs[2].default_value = 0.70
    r_var.inputs[3].default_value = -0.014
    r_var.inputs[4].default_value = 0.014
    r_add = nt.nodes.new("ShaderNodeMath")
    r_add.operation = "ADD"
    nt.links.new(r_mix.outputs[0], r_add.inputs[0])
    nt.links.new(r_var.outputs[0], r_add.inputs[1])
    r_clamp = nt.nodes.new("ShaderNodeMath")
    r_clamp.operation = "MAXIMUM"
    nt.links.new(r_add.outputs[0], r_clamp.inputs[0])
    r_clamp.inputs[1].default_value = 0.02
    nt.links.new(r_clamp.outputs[0], b.inputs["Roughness"])

    # Two gentle ripple noise layers, bump attenuated 0.35x beyond ~400 m.
    n_rip = nt.nodes.new("ShaderNodeTexNoise")
    n_rip.inputs["Scale"].default_value = 0.55
    n_rip.inputs["Detail"].default_value = 3.0
    n_rip.inputs["Roughness"].default_value = 0.55
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.45, 1.0, 1.0)
    nt.links.new(pos, mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_rip.inputs["Vector"])
    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 2.4
    n_fine.inputs["Detail"].default_value = 2.0
    n_fine.inputs["Roughness"].default_value = 0.55
    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (1.0, 0.5, 1.0)
    nt.links.new(pos, mp2.inputs["Vector"])
    nt.links.new(mp2.outputs["Vector"], n_fine.inputs["Vector"])
    h_add = nt.nodes.new("ShaderNodeMath")
    h_add.operation = "ADD"
    nt.links.new(n_rip.outputs["Fac"], h_add.inputs[0])
    nt.links.new(n_fine.outputs["Fac"], h_add.inputs[1])
    b_mix = nt.nodes.new("ShaderNodeMapRange")
    b_mix.clamp = True
    if vdist is not None:
        nt.links.new(vdist, b_mix.inputs[0])
        b_mix.inputs[1].default_value = 120.0
        b_mix.inputs[2].default_value = 450.0
        b_mix.inputs[3].default_value = 0.32
        b_mix.inputs[4].default_value = 0.112
    else:
        b_mix.inputs[1].default_value = 0.0
        b_mix.inputs[2].default_value = 1.0
        b_mix.inputs[3].default_value = 0.32
        b_mix.inputs[4].default_value = 0.112
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.10
    nt.links.new(b_mix.outputs[0], bump.inputs["Strength"])
    nt.links.new(h_add.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _sand_mat():
    """Wet dark gravel at the waterline (rough 0.35) drying to pale sand above z~0.12."""
    m, nt, b = _rebuild("valley_sand", two_sided=False)
    m.diffuse_color = hexcol("#8f8672")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    wet = nt.nodes.new("ShaderNodeMapRange")
    wet.clamp = True
    nt.links.new(sep.outputs[2], wet.inputs[0])
    wet.inputs[1].default_value = 0.04
    wet.inputs[2].default_value = 0.14
    wet.inputs[3].default_value = 0.0
    wet.inputs[4].default_value = 1.0
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.8
    nz.inputs["Detail"].default_value = 3.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    col = _mix_rgba(nt, wet.outputs[0], "#6f6757", "#b7a988")
    # base colour = mix(wet-dark, dry-sand, wet) * noise grayscale breakup
    gray = nt.nodes.new("ShaderNodeMapRange")
    gray.clamp = True
    nt.links.new(nz.outputs["Fac"], gray.inputs[0])
    gray.inputs[1].default_value = 0.25
    gray.inputs[2].default_value = 0.75
    gray.inputs[3].default_value = 0.86
    gray.inputs[4].default_value = 1.12
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(col, mul.inputs[6])
    nt.links.new(gray.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    nt.links.new(wet.outputs[0], r_map.inputs[0])
    r_map.inputs[1].default_value = 0.0
    r_map.inputs[2].default_value = 1.0
    r_map.inputs[3].default_value = 0.35
    r_map.inputs[4].default_value = 0.78
    nt.links.new(r_map.outputs[0], b.inputs["Roughness"])
    _inp(b, "Specular IOR Level", 0.28)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _materials(M):
    M["lake"] = _lake_mat()
    M["sand"] = _sand_mat()
    M["stone"] = _grain_mat(
        "valley_stone", "#8c8578", rough=0.86, spec=0.14, var=0.20, nscale=0.9,
        bump_scale=14.0, bump_strength=0.40, bump_dist=0.02, two_sided=True,
        seed=0.7, rough_var=(0.72, 0.95),
    )
    for key, name, col, rough, seed in (
        ("timber", "valley_timber", "#5a3a20", 0.72, 1.3),
        ("timber_dark", "valley_timber_dark", "#382512", 0.76, 2.1),
    ):
        M[key] = _grain_mat(
            name, col, rough=rough, spec=0.21, var=0.28, nscale=1.0,
            nstretch=(22.0, 22.0, 1.5), bump_scale=1.0,
            bump_stretch=(60.0, 60.0, 2.0), bump_strength=0.60, bump_dist=0.02,
            rough_var=(rough - 0.14, rough + 0.12), seed=seed, ramp_pos=(0.38, 0.64),
        )
    for key, col, seed in (
        ("field_a", "#7d8f52", 0.4),
        ("field_b", "#9a9a56", 1.9),
        ("field_c", "#6a8750", 3.3),
    ):
        M[key] = _grain_mat(
            "valley_" + key, col, rough=0.26, spec=0.55, var=0.22, nscale=0.8,
            bump_scale=6.0, bump_strength=0.30, bump_dist=0.025,
            rough_var=(0.22, 0.34), seed=seed, ramp_pos=(0.30, 0.70),
        )
    M["moss"] = _grain_mat(
        "valley_moss", "#3e512f", rough=0.92, spec=0.10, var=0.24, nscale=1.8,
        bump_scale=12.0, bump_strength=0.35, bump_dist=0.03, two_sided=True,
        seed=2.4, rough_var=(0.84, 0.98),
    )
    fol = {}
    for key in ("bark", "leaf_dark", "leaf_mid", "leaf_sun", "pine_a", "pine_b",
                "grass_root", "grass_straw", "reed"):
        col, rough, spec, nvar, nscale, two_sided = PP.PALETTE[key]
        fol[key] = PP._cached_mat("valley_fol_" + key, col, rough, spec, nvar, nscale, two_sided)
    M["fol"] = fol
    return fol


# ------------------------------------------------------------------ geometry helpers


def _add(B, matl, verts, faces):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _quad(B, matl, p0, p1, p2, p3):
    _add(B, matl, [p0, p1, p2, p3], [(0, 1, 2, 3)])


def _prism(B, matl, cx, cy, r, z0, z1, sides=6, yaw=0.0):
    vs = []
    for z in (z0, z1):
        for k in range(sides):
            a = yaw + 2.0 * math.pi * k / sides
            vs.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    fs = []
    for k in range(sides):
        j = (k + 1) % sides
        fs.append((k, j, sides + j, sides + k))
    fs.append(tuple(reversed(range(sides))))
    fs.append(tuple(sides + k for k in range(sides)))
    _add(B, matl, vs, fs)


# ------------------------------------------------------------------ water & piers


def _lake_k(a, ph):
    return (1.0 + 0.050 * math.sin(3.0 * a + ph) + 0.032 * math.cos(2.0 * a - ph)
            + 0.016 * math.sin(5.0 * a + 1.7 * ph + 0.9) + 0.009 * math.cos(7.0 * a - 1.1 * ph))


def _lake_disc(B, matl, cx, cy, rx, ry, z, ph, n=48):
    vs = [(cx, cy, z)]
    for i in range(n):
        a = 2.0 * math.pi * i / n
        k = _lake_k(a, ph)
        vs.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), z))
    fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    _add(B, matl, vs, fs)


def _lake_pt(lake, frac, ang):
    cx, cy, rx, ry, ph = lake
    k = _lake_k(ang, ph)
    return (cx + rx * k * frac * math.cos(ang), cy + ry * k * frac * math.sin(ang))


def _pier(B, M, lake, ang, seed):
    p0 = _lake_pt(lake, 1.06, ang)
    p1 = _lake_pt(lake, 0.70, ang)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    yaw = math.degrees(math.atan2(dy, dx))
    timber, dark = M["timber"], M["timber_dark"]

    # Plank deck
    n_plank = max(12, int(round(ln / 0.46)))
    for i in range(n_plank):
        t = (i + 0.5) / n_plank
        cx = p0[0] + ux * ln * t
        cy = p0[1] + uy * ln * t
        B.box((cx, cy, 0.43), (0.42, 2.55, 0.10), timber if i % 5 else dark, yaw=yaw)
    # Longitudinal stringers
    mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
    for off in (-0.95, 0.95):
        B.box((mx + nx * off, my + ny * off, 0.33), (ln, 0.16, 0.20), dark, yaw=yaw)
    # Pilings and mooring bollards
    n_bay = max(3, int(round(ln / 3.2)))
    for i in range(n_bay + 1):
        t = i / n_bay
        for off in (-1.12, 1.12):
            px = p0[0] + ux * ln * t + nx * off
            py = p0[1] + uy * ln * t + ny * off
            _prism(B, dark, px, py, 0.16, -0.62, 0.38, sides=6, yaw=seed + i)
            if i in (0, n_bay):
                _prism(B, timber, px, py, 0.13, 0.38, 0.92, sides=6, yaw=seed * 0.7 + i)
    return {"p0": p0, "p1": p1, "dir": (ux, uy), "len": ln, "mid": (mx, my)}


def _seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    c = vx * vx + vy * vy
    if c < 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / c))
    return math.hypot(px - (ax + vx * t), py - (ay + vy * t))


# ------------------------------------------------------------------ terraces & boulders


def _terrace_field(B, M, cx, cy, w, d, seed, land_z):
    n = 4 if min(w, d) >= 42.0 else 3
    nx = 8
    hw, hd = w * 0.47, d * 0.47
    stone = M["stone"]
    fmats = (M["field_a"], M["field_b"], M["field_c"])
    zs = [land_z + 0.06 + 0.30 * k for k in range(n)]
    zg = land_z - 0.02

    def boundary(k, u):
        if k <= 0:
            v = -1.0
        elif k >= n:
            v = 1.0
        else:
            c = 0.115 * math.sin(2.1 * u + seed) + 0.05 * math.sin(4.3 * u - 0.7 * seed)
            v = -1.0 + 2.0 * k / n + c * math.sin(math.pi * k / n)
        return (cx + u * hw, cy + v * hd, v)

    for k in range(n):
        zt = zs[k]
        top = fmats[(k + int(seed)) % 3]
        for i in range(nx):
            u0, u1 = -1.0 + 2.0 * i / nx, -1.0 + 2.0 * (i + 1) / nx
            a, b = boundary(k, u0), boundary(k, u1)
            c, dd = boundary(k + 1, u1), boundary(k + 1, u0)
            _quad(B, top, (a[0], a[1], zt), (b[0], b[1], zt),
                  (c[0], c[1], zt), (dd[0], dd[1], zt))
            # Outer side walls on field left/right edges
            for idx in (0, nx):
                ue = -1.0 if idx == 0 else 1.0
                pa, pb = boundary(k, ue), boundary(k + 1, ue)
                _quad(B, stone, (pa[0], pa[1], zg), (pb[0], pb[1], zg),
                      (pb[0], pb[1], zt), (pa[0], pa[1], zt))
            if k > 0:
                zlo = zs[k - 1]
                a2, b2 = boundary(k, u0), boundary(k, u1)
                _quad(B, stone, (a2[0], a2[1], zlo), (b2[0], b2[1], zlo),
                      (b2[0], b2[1], zt), (a2[0], a2[1], zt))
                # Thin stone bund cap along the contour
                _quad(B, stone, (a2[0], a2[1], zt + 0.025), (b2[0], b2[1], zt + 0.025),
                      (b2[0], b2[1] + 0.24, zt + 0.025), (a2[0], a2[1] + 0.24, zt + 0.025))
        if k == 0:
            a, b = boundary(0, -1.0), boundary(0, 1.0)
            _quad(B, stone, (a[0], a[1], zg), (b[0], b[1], zg),
                  (b[0], b[1], zt), (a[0], a[1], zt))
        if k == n - 1:
            a, b = boundary(n, -1.0), boundary(n, 1.0)
            _quad(B, stone, (a[0], a[1], zg), (b[0], b[1], zg),
                  (b[0], b[1], zt), (a[0], a[1], zt))


def _boulder(B, M, x, y, z0, rx, ry, rz, rng):
    seg = 7
    yaw0 = rng.uniform(0.0, 2.0 * math.pi)
    prof = ((0.0, 0.54), (0.28, 0.95), (0.62, 1.0), (0.88, 0.62))
    rings = []
    for zf, rf in prof:
        ring = []
        for k in range(seg):
            a = yaw0 + 2.0 * math.pi * k / seg + rng.uniform(-0.16, 0.16)
            r = rf * rng.uniform(0.82, 1.12)
            ring.append((x + rx * r * math.cos(a), y + ry * r * math.sin(a),
                         z0 + rz * (zf + rng.uniform(-0.07, 0.07))))
        rings.append(ring)
    bot = (x + rng.uniform(-0.08, 0.08) * rx, y + rng.uniform(-0.08, 0.08) * ry, z0 - 0.08 * rz)
    top = (x + rng.uniform(-0.10, 0.10) * rx, y + rng.uniform(-0.10, 0.10) * ry, z0 + rz)
    stone, moss = M["stone"], M["moss"]
    # Bottom fan (downward) + lower bands wet moss; upper bands limestone.
    _add(B, moss, [bot] + rings[0],
         [(0, 1 + (k + 1) % seg, 1 + k) for k in range(seg)])
    for ri in range(len(rings) - 1):
        matl = moss if ri == 0 else stone
        lo, hi = rings[ri], rings[ri + 1]
        vs = lo + hi
        fs = []
        for k in range(seg):
            j = (k + 1) % seg
            fs.append((k, j, seg + j, seg + k))
        _add(B, matl, vs, fs)
    _add(B, stone, rings[-1] + [top],
         [(k, (k + 1) % seg, seg) for k in range(seg)])


# ------------------------------------------------------------------ templates & foliage


def _tpl_add(tp, matl, verts, faces):
    mi = tp._mat(matl)
    o = len(tp._verts)
    tp._verts.extend(verts)
    for f in faces:
        tp._faces.append(tuple(o + i for i in f))
        tp._fidx.append(mi)
        tp._fuvs.append(Template._face_box_uvs([verts[i] for i in f]))


def _batch_template(name, B, decimate=None):
    tp = Template(name)
    for matl, (vs, fs) in B.parts.items():
        _tpl_add(tp, matl, vs, fs)
    me = tp.mesh()
    if decimate and decimate < 0.999:
        tmp = bpy.data.objects.new(name + "_tmp", me)
        bpy.context.scene.collection.objects.link(tmp)
        md = tmp.modifiers.new("dec", "DECIMATE")
        md.decimate_type = "COLLAPSE"
        md.ratio = decimate
        try:
            md.use_collapse_triangulate = True
        except Exception:
            pass
        dg = bpy.context.evaluated_depsgraph_get()
        dm = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        bpy.data.objects.remove(tmp, do_unlink=True)
        tp._mesh = None
        bpy.data.meshes.remove(me)
        dm.name = name
        tp._mesh = dm
    return tp


def _bamboo_clump(B, FM, seed):
    rng = random.Random(seed)
    culm = FM["reed"]
    leaf_a, leaf_b = FM["leaf_mid"], FM["leaf_sun"]
    for i in range(5):
        a = 2.0 * math.pi * i / 5.0 + rng.uniform(-0.35, 0.35)
        h = rng.uniform(4.6, 6.4)
        lean = rng.uniform(0.16, 0.34)
        ox, oy = math.cos(a) * rng.uniform(0.12, 0.34), math.sin(a) * rng.uniform(0.12, 0.34)
        pts, radii = [], []
        for j in range(5):
            t = j / 4.0
            dist = h * t * math.sin(lean * (0.35 + 0.65 * t))
            z = h * t * math.cos(lean * 0.5 * t)
            pts.append((ox + math.cos(a) * dist, oy + math.sin(a) * dist, z))
            radii.append(0.062 * (1.0 - 0.72 * t))
        PP._add_tube(B, culm, pts, radii, sides=4, cap_bot=True, cap_top=True)
        # Wispy leaf sprays at upper nodes
        for j in (2, 3, 4):
            bx, by, bz = pts[j]
            n_leaf = 5 if j == 4 else 4
            for _ in range(n_leaf):
                yaw = a + rng.uniform(-1.1, 1.1)
                ln = rng.uniform(0.55, 0.95)
                wd = rng.uniform(0.11, 0.18)
                dx, dy = math.cos(yaw), math.sin(yaw)
                px, py = -dy, dx
                droop = rng.uniform(0.18, 0.38)
                base = (bx, by, bz + rng.uniform(-0.15, 0.12))
                mid = (bx + dx * ln * 0.5, by + dy * ln * 0.5,
                       base[2] + droop * ln * 0.35 + rng.uniform(-0.06, 0.06))
                tip = (bx + dx * ln, by + dy * ln, base[2] - droop * ln * 0.55)
                _add(B, leaf_a if (j + _) % 2 else leaf_b,
                     [base, (mid[0] + px * wd * 0.5, mid[1] + py * wd * 0.5, mid[2]),
                      tip, (mid[0] - px * wd * 0.5, mid[1] - py * wd * 0.5, mid[2])],
                     [(0, 1, 2), (0, 2, 3)])


def _boat_template(M):
    tp = Template("valley_boat")
    paint = M["flag_red"]
    timber, dark = M["timber"], M["timber_dark"]
    _ST = (
        (-1.85, 0.36, -0.04, 0.70),
        (-1.45, 0.58, -0.10, 0.66),
        (-0.85, 0.75, -0.14, 0.63),
        (-0.15, 0.79, -0.15, 0.62),
        (0.55, 0.75, -0.14, 0.64),
        (1.20, 0.62, -0.11, 0.69),
        (1.75, 0.40, -0.05, 0.78),
        (2.20, 0.16, 0.02, 0.88),
        (2.34, 0.04, 0.07, 0.94),
    )
    vb = (0.0, 0.28, 0.52, 0.76, 1.0)

    def hull_pt(sgn, st, v, inset=0.0, zoff=0.0):
        y, half, keel, sheer = st
        h = max(0.02, half - inset)
        x = sgn * h * (math.sin(v * math.pi * 0.5) ** 0.8)
        z = keel + (sheer - keel) * (v ** 1.25) + zoff
        return (x, y, z)

    for sgn in (1.0, -1.0):
        for si in range(len(vb) - 1):
            v0, v1 = vb[si], vb[si + 1]
            outer_mat = paint if si >= 2 else dark
            inner_mat = timber
            for j in range(len(_ST) - 1):
                a = hull_pt(sgn, _ST[j], v0)
                b = hull_pt(sgn, _ST[j + 1], v0)
                c = hull_pt(sgn, _ST[j + 1], v1)
                d = hull_pt(sgn, _ST[j], v1)
                f = (0, 1, 2, 3) if sgn > 0 else (0, 3, 2, 1)
                _tpl_add(tp, outer_mat, [a, b, c, d], [f])
                ai = hull_pt(sgn, _ST[j], v0, 0.055, -0.04)
                bi = hull_pt(sgn, _ST[j + 1], v0, 0.055, -0.04)
                ci = hull_pt(sgn, _ST[j + 1], v1, 0.055, -0.04)
                di = hull_pt(sgn, _ST[j], v1, 0.055, -0.04)
                fi = (0, 3, 2, 1) if sgn > 0 else (0, 1, 2, 3)
                _tpl_add(tp, inner_mat, [ai, bi, ci, di], [fi])
    # Gunwale rails (boxes along stations), transom, thwarts, and oars
    for sgn in (1.0, -1.0):
        for j in range(len(_ST) - 1):
            y0, h0, _, s0 = _ST[j]
            y1, h1, _, s1 = _ST[j + 1]
            ym, hm, sm = (y0 + y1) * 0.5, (h0 + h1) * 0.5, (s0 + s1) * 0.5
            tp.box((sgn * (hm - 0.04), ym, sm + 0.02), (0.12, y1 - y0 + 0.04, 0.09), timber)
    tp.box((0.0, -1.83, 0.33), (0.74, 0.08, 0.46), dark)
    for y, hw, zt in ((-0.72, 0.60, 0.47), (0.10, 0.63, 0.46), (0.95, 0.56, 0.49)):
        tp.box((0.0, y, zt), (hw * 2.0, 0.30, 0.06), timber)
    for sgn, yaw in ((1.0, 8.0), (-1.0, -8.0)):
        r = math.radians(yaw)
        sx, sy = sgn * 0.30, 0.15
        tp.box((sx, sy, 0.70), (0.07, 2.10, 0.07), timber, yaw=yaw)
        bx = sx + math.sin(r) * 1.06
        by = sy + math.cos(r) * 1.06
        tp.box((bx, by, 0.69), (0.26, 0.64, 0.035), dark, yaw=yaw)
    return tp, paint


def _in_fields(x, y, pad=2.0):
    for cx, cy, w, d in _FIELDS:
        if abs(x - cx) <= w * 0.5 + pad and abs(y - cy) <= d * 0.5 + pad:
            return True
    return False


def _near_lake(x, y, mult=1.55):
    for cx, cy, rx, ry, _ in (L.BEGNAS, L.RUPA):
        if ((x - cx) / (rx * mult)) ** 2 + ((y - cy) / (ry * mult)) ** 2 <= 1.0:
            return True
    return False


def _shore_pt(lake, a, pad):
    cx, cy, rx, ry, ph = lake
    k = _lake_k(a, ph)
    return (cx + (rx * k + pad) * math.cos(a), cy + (ry * k + pad) * math.sin(a))


# ------------------------------------------------------------------ build


def build(M):
    land_z = L.LAND_EAST[4]
    FM = _materials(M)
    lakes = (L.BEGNAS, L.RUPA)

    # ---- lakes, margins, piers ----
    Bl = Batch("valley_lakes")
    for lake in lakes:
        cx, cy, rx, ry, ph = lake
        _lake_disc(Bl, M["sand"], cx, cy, rx + L.LAKE_SAND_PAD, ry + L.LAKE_SAND_PAD, 0.058, ph)
        _lake_disc(Bl, M["sand"], cx, cy, rx + 1.8, ry + 1.8, 0.070, ph)
        _lake_disc(Bl, M["lake"], cx, cy, rx, ry, _LAKE_Z, ph)
    piers = {}
    for li, lake in enumerate(lakes):
        piers[li] = []
        for j, ang in enumerate(_PIER_ANGLES[li]):
            piers[li].append(_pier(Bl, M, lake, ang, li * 2 + j))
    Bl.build()

    # ---- terraces and shoreline boulders ----
    Bg = Batch("valley_greenery")
    for i, (cx, cy, w, d) in enumerate(_FIELDS):
        x0, y0, x1, y1 = cx - w / 2.0, cy - d / 2.0, cx + w / 2.0, cy + d / 2.0
        if _rect_blocked(x0, y0, x1, y1):
            continue
        _terrace_field(Bg, M, cx, cy, w, d, 0.6 + i * 1.37, land_z)

    rng_b = random.Random(7331)
    for i in range(22):
        y = -18.0 - i * 22.0 + rng_b.uniform(-5.0, 5.0)
        x = 362.5 + rng_b.uniform(-1.0, 2.2)
        _boulder(Bg, M, x, y, 0.03, rng_b.uniform(1.8, 3.8), rng_b.uniform(1.6, 3.4),
                 rng_b.uniform(1.0, 2.6), rng_b)
    Bg.build()

    # ---- instanced foliage & boat templates ----
    Bp = Batch("tpl_pine")
    PP.pine_tree(Bp, FM, 0.0, 0.0, 0.0, scale=1.0, seed=3)
    pine_tp = _batch_template("valley_pine", Bp, decimate=0.38)

    Bb = Batch("tpl_broad")
    PP.broadleaf_tree(Bb, FM, 0.0, 0.0, 0.0, scale=1.0, seed=7)
    broad_tp = _batch_template("valley_broadleaf", Bb, decimate=0.38)

    Bm = Batch("tpl_bamboo")
    _bamboo_clump(Bm, FM, 11)
    bamboo_tp = _batch_template("valley_bamboo", Bm)

    Br = Batch("tpl_reeds")
    PP.reeds(Br, FM, 0.0, 0.0, 0.0, count=13, height=1.18, seed=5)
    reed_tp = _batch_template("valley_reeds", Br)

    boat_tp, paint_mat = _boat_template(M)
    paint_slot = list(boat_tp._mats).index(paint_mat)

    # ---- open valley tree scatter (236) ----
    rng = random.Random(404)
    general = []
    placed, attempts = 0, 0
    while placed < 236 and attempts < 6000:
        attempts += 1
        x = rng.uniform(366.0, L.EAST_HILLS_MIN_X - 4.0)
        y = rng.uniform(-500.0, 415.0)
        if blocked(x, y) or _in_fields(x, y, 3.0):
            continue
        r = rng.random()
        if r < 0.55:
            tp, sc = pine_tp, rng.uniform(0.72, 1.15)
        elif r < 0.85:
            tp, sc = broad_tp, rng.uniform(0.70, 1.05)
        else:
            if not _near_lake(x, y):
                tp, sc = (pine_tp, rng.uniform(0.72, 1.15)) if r < 0.925 else (broad_tp, rng.uniform(0.70, 1.05))
            else:
                tp, sc = bamboo_tp, rng.uniform(0.80, 1.15)
        ob = tp.place(x, y, yaw=rng.uniform(0.0, 360.0), z=land_z - 0.02, scale=sc,
                      name="valley_tree_%03d" % placed)
        general.append(ob)
        placed += 1

    # ---- shoreline trees (24, sway) + reeds (36) ----
    rng_s = random.Random(808)
    shore_tp = (pine_tp, broad_tp, bamboo_tp)
    sway_n = 0
    for li, lake in enumerate(lakes):
        cx, cy, rx, ry, ph = lake
        count = 0
        tries = 0
        while count < 12 and tries < 200:
            tries += 1
            a = 2.0 * math.pi * (count + rng_s.uniform(0.1, 0.9)) / 12.0 + li * 0.31
            px, py = _shore_pt(lake, a, L.LAKE_SAND_PAD + rng_s.uniform(3.5, 8.0))
            if blocked(px, py) or _in_fields(px, py, 2.0):
                continue
            if any(_seg_dist(px, py, p["p0"][0], p["p0"][1], p["p1"][0], p["p1"][1]) < 3.5
                   for p in piers[li]):
                continue
            tp = shore_tp[(count + li) % 3]
            ob = tp.place(px, py, yaw=rng_s.uniform(0.0, 360.0), z=land_z - 0.02,
                          scale=rng_s.uniform(0.78, 1.10),
                          name="valley_shore_tree_%02d" % (li * 12 + count))
            lifelib.register(ob, "sway", amp=round(rng_s.uniform(1.2, 2.2), 2),
                             freq=round(rng_s.uniform(0.28, 0.40), 3), seed=sway_n)
            sway_n += 1
            count += 1
        count = 0
        tries = 0
        while count < 18 and tries < 200:
            tries += 1
            a = 2.0 * math.pi * (count + rng_s.uniform(0.15, 0.85)) / 18.0 + li * 0.57
            px, py = _lake_pt(lake, rng_s.uniform(1.015, 1.055), a)
            if any(_seg_dist(px, py, p["p0"][0], p["p0"][1], p["p1"][0], p["p1"][1]) < 3.2
                   for p in piers[li]):
                continue
            reed_tp.place(px, py, yaw=rng_s.uniform(0.0, 360.0), z=0.025,
                          scale=rng_s.uniform(0.85, 1.20),
                          name="valley_reeds_%02d" % (li * 18 + count))
            count += 1

    # ---- Kahun Danda slope scatter (45) ----
    rng_k = random.Random(919)
    kx, ky, krx, kry, kh = L.KAHUN_DANDA
    placed, attempts = 0, 0
    while placed < 45 and attempts < 900:
        attempts += 1
        a = rng_k.uniform(0.0, 2.0 * math.pi)
        t = rng_k.uniform(0.20, 0.86)
        wob = 1.0 + 0.055 * math.sin(3.0 * a + 2.3) + 0.035 * math.cos(2.0 * a - 2.3)
        x = kx + krx * t * wob * math.cos(a)
        y = ky + kry * t * wob * math.sin(a)
        z = kh * 0.5 * (1.0 + math.cos(math.pi * t))
        r = rng_k.random()
        if r < 0.62:
            tp, sc = pine_tp, rng_k.uniform(0.62, 0.95)
        elif r < 0.92:
            tp, sc = broad_tp, rng_k.uniform(0.60, 0.90)
        else:
            tp, sc = bamboo_tp, rng_k.uniform(0.62, 0.88)
        tp.place(x, y, yaw=rng_k.uniform(0.0, 360.0), z=z - 0.20 * sc, scale=sc,
                 name="valley_kahun_tree_%02d" % placed)
        placed += 1

    # ---- boats: 2 mid-lake bob per lake + 1 moored per lake = 6 total ----
    liveries = (M["flag_red"], M["flag_gold"], M["flag_blue"], M["flag_green"])
    rng_bt = random.Random(515)
    mid_slots = ((-0.24, 0.10, 24.0), (0.26, -0.14, -38.0))
    boat_i = 0
    for li, lake in enumerate(lakes):
        cx, cy, rx, ry, ph = lake
        for dx, dy, yaw in mid_slots:
            ob = boat_tp.place(cx + dx * rx, cy + dy * ry, yaw=yaw + li * 12.0,
                               z=_LAKE_Z, scale=1.0, name="valley_boat_mid_%d" % boat_i)
            col = liveries[boat_i % 4]
            if col is not paint_mat:
                ob.material_slots[paint_slot].link = "OBJECT"
                ob.material_slots[paint_slot].material = col
            lifelib.register(ob, "bob", amp_z=0.05, amp_roll=3.2, amp_pitch=1.8,
                             freq=0.42, seed=boat_i)
            boat_i += 1
        p = piers[li][0]
        ux, uy = p["dir"]
        nx, ny = -uy, ux
        px = p["p0"][0] + ux * p["len"] * 0.55 + nx * 2.05
        py = p["p0"][1] + uy * p["len"] * 0.55 + ny * 2.05
        yaw = math.degrees(math.atan2(uy, ux)) - 90.0
        ob = boat_tp.place(px, py, yaw=yaw, z=_LAKE_Z, scale=1.0,
                           name="valley_boat_moor_%d" % li)
        col = liveries[boat_i % 4]
        if col is not paint_mat:
            ob.material_slots[paint_slot].link = "OBJECT"
            ob.material_slots[paint_slot].material = col
        boat_i += 1
