"""Ground planes, road, sidewalks, kerbs, markings, wear patches and wet puddles."""
import math

from sets import Batch, plane, mat, hexcol
from . import palette
from .materials import _bsdf, _noise, _gray_ramp, _mul_color, _rebuild


def _mix(a, b, t, mul=1.0):
    A = [int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    B = [int(b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(min(255, int((x + (y - x) * t) * mul)) for x, y in zip(A, B))


def _h(i, s=0.0):
    v = math.sin(i * 12.9898 + s * 78.233) * 43758.5453
    return v - math.floor(v)


def _poly(B, pts, material):
    vs, fs = B.parts.setdefault(material, ([], []))
    o = len(vs)
    vs.extend(pts)
    fs.append(tuple(o + i for i in range(len(pts))))


def _quad(B, x0, y0, x1, y1, z, material):
    _poly(B, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], material)


def _blob(B, material, cx, cy, z, rx, ry, yaw, phase, n=9, wob=0.2):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + wob * math.sin(2 * a + phase) + wob * 0.55 * math.cos(3 * a - phase)
        x, y = rx * r * math.cos(a), ry * r * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c, z))
    _poly(B, pts, material)


def _lift_road(m):
    """Lift the shared asphalt a touch and break it up with large wet/dry stains (in place, once)."""
    if "ground_lifted" in m:
        return
    m["ground_lifted"] = True
    nt = m.node_tree
    b = _bsdf(m)
    try:
        links = b.inputs["Base Color"].links
        if not links:
            return
        src = links[0].from_socket
        nt.links.remove(links[0])
        nz = _noise(nt, scale=0.24, detail=3.0, rough=0.6)
        ramp = _gray_ramp(nt, 0.94, 1.46, pos=(0.30, 0.72), source=nz.outputs["Fac"])
        _mul_color(nt, b, src, ramp.outputs["Color"])
    except (KeyError, IndexError):
        pass


def _puddle_mat():
    """Glossy near-black water: dark base, high spec, subtle sky-tinted fresnel rim + faint ripple."""
    m, nt, b = _rebuild("pct_puddle_wet", two_sided=True)
    dark = hexcol("#07090d")
    sky = hexcol(_mix(palette.SKY_UPPER_TINT, "#0b0e13", 0.5))
    m.diffuse_color = dark
    try:
        b.inputs["Specular IOR Level"].default_value = 1.0
    except KeyError:
        pass
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    rp = nt.nodes.new("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].position, e[1].position = 0.25, 0.85
    e[0].color = dark
    e[1].color = sky
    nt.links.new(lw.outputs["Facing"], rp.inputs[0])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    nz = _noise(nt, scale=1.6, detail=2.0, rough=0.55)
    mp = nt.nodes.new("ShaderNodeMath")
    mp.operation = "MULTIPLY_ADD"
    nt.links.new(nz.outputs["Fac"], mp.inputs[0])
    mp.inputs[1].default_value = 0.05
    mp.inputs[2].default_value = 0.015
    nt.links.new(mp.outputs[0], b.inputs["Roughness"])
    return m


def build(k):
    _lift_road(k["road"])
    plane("pct_ground", -90, -60, 90, 40, 0.0, k["grass"])
    plane("pct_road", -90, -6, 90, 6, 0.02, k["road"])
    plane("pct_walk_n", -90, -15, 90, -6, 0.03, k["walk"])
    plane("pct_walk_s", -90, 6, 90, 15, 0.03, k["walk"])

    # kerbs
    Bk = Batch("pct_kerbs")
    for ky in (-6.0, 6.0):
        Bk.box((0, ky, 0.075), (180, 0.26, 0.15), k["walk"])
    Bk.build()

    # road markings + broken wear patches + wet puddles + gutters + sidewalk joints
    Bm = Batch("pct_road_marks")
    mark = k["mark"]
    mark_dim = mat("pct_road_mark_dim", _mix(palette.MARK_TINT, palette.MARK_TINT, 0, 0.86), 0.88)
    for i, dx in enumerate(range(-30, 31, 4)):
        ln = (1.8, 1.5, 1.8, 1.62, 1.8, 1.46, 1.8, 1.68)[i % 8]
        Bm.box((dx + (0.08 if i % 5 == 3 else 0.0), 0, 0.034), (ln, 0.16, 0.012),
               mark_dim if i in (2, 5, 11) else mark)
    for cz2 in range(-5, 6, 2):
        Bm.box((6, cz2, 0.034), (0.62, 1.4, 0.012), mark)

    # irregular patchy wear/stains scattered across the road (no uniform wheel-track bars)
    wear_a = mat("pct_road_wear", _mix(palette.WEAR_TINT, palette.ROAD_TINT, 0.45), 0.9, spec=0.4)
    wear_b = mat("pct_road_wear_soft", _mix(palette.WEAR_TINT, palette.ROAD_TINT, 0.3), 0.9, spec=0.4)
    wear_c = mat("pct_road_wear_light", _mix(palette.ROAD_TINT, palette.WALK_TINT, 0.22, 0.92), 0.9, spec=0.4)
    stain = mat("pct_road_damp_stain", _mix(palette.ROAD_TINT, "#0c1118", 0.3, 0.95), 0.42, spec=0.55)
    for i in range(34):
        s = i * 1.37 + 4.0
        cx = -36 + 72 * _h(s, 1)
        cy = -5.0 + 10.0 * _h(s, 2)
        tone = _h(s, 3)
        if i % 5 == 0:
            _blob(Bm, stain, cx, cy, 0.0225, 1.6 + 2.6 * _h(s, 4), 0.5 + 0.9 * _h(s, 5),
                  (_h(s, 6) - 0.5) * 24, _h(s, 7) * 6.28, n=10, wob=0.34)
        _blob(Bm, wear_a if tone > 0.62 else (wear_b if tone > 0.3 else wear_c), cx, cy, 0.023,
              0.45 + 1.15 * _h(s, 4), 0.22 + 0.45 * _h(s, 5), (_h(s, 6) - 0.5) * 40,
              _h(s, 7) * 6.28, n=9, wob=0.36)

    # single-face wobbly puddles: glossy near-black water over layered damp halos (no blue fill)
    pud = _puddle_mat()
    halo_in = mat("pct_puddle_halo_in", _mix(palette.ROAD_TINT, "#0c1118", 0.5, 0.95), 0.26, spec=0.75)
    halo_out = mat("pct_puddle_halo_out", _mix(palette.ROAD_TINT, "#0c1118", 0.22, 0.98), 0.52, spec=0.4)
    for px, py, yaw, rx, ry, ph in ((-13.6, 2.8, 8, 1.45, 0.70, 0.4),
                                   (-4.6, -2.6, -14, 1.15, 0.56, 1.8),
                                   (3.6, 3.1, 12, 1.35, 0.60, 3.1),
                                   (10.8, -2.8, -10, 1.25, 0.58, 4.4),
                                   (15.2, 3.2, 16, 1.05, 0.50, 5.2),
                                   (-18.8, -3.0, -22, 1.00, 0.48, 2.6)):
        _blob(Bm, halo_out, px, py, 0.0225, rx * 1.34, ry * 1.40, yaw, ph + 0.9, n=11, wob=0.26)
        _blob(Bm, halo_in, px, py, 0.0236, rx * 1.14, ry * 1.18, yaw, ph + 0.4, n=11, wob=0.24)
        _blob(Bm, pud, px, py, 0.0245, rx, ry, yaw, ph, n=11, wob=0.28)

    # damp sheen blotches on both sidewalks (subtle, slightly glossier than the pavers)
    damp_a = mat("pct_walk_damp", _mix(palette.WALK_TINT, "#4a463f", 0.16), 0.34, spec=0.55)
    damp_b = mat("pct_walk_damp_soft", _mix(palette.WALK_TINT, "#4a463f", 0.08), 0.48, spec=0.45)
    for i in range(14):
        s = i * 2.11 + 9.0
        side = -1 if i % 2 else 1
        cx = -34 + 68 * _h(s, 1)
        cy = side * (7.2 + 5.8 * _h(s, 2))
        _blob(Bm, damp_a if _h(s, 3) > 0.5 else damp_b, cx, cy, 0.0335,
              1.1 + 1.8 * _h(s, 4), 0.5 + 0.9 * _h(s, 5), (_h(s, 6) - 0.5) * 30,
              _h(s, 7) * 6.28, n=10, wob=0.3)

    # 0.25 m gutter strip on the road side of both kerbs (kerb inner edge at |y| = 5.87)
    gutter = mat("pct_gutter", _mix(palette.STONE_TINT, palette.WALK_TINT, 0.35, 0.62), 0.9)
    _quad(Bm, -90, -5.87, 90, -5.62, 0.0235, gutter)
    _quad(Bm, -90, 5.62, 90, 5.87, 0.0235, gutter)

    # thin darker slab grooves every 2.5 m across both sidewalks
    joint = mat("pct_walk_joint", _mix(palette.WALK_TINT, "#3a3833", 0.6), 0.92)
    for j in range(-36, 37):
        x = j * 2.5
        _quad(Bm, x - 0.025, -14.9, x + 0.025, -6.14, 0.0315, joint)
        _quad(Bm, x - 0.025, 6.14, x + 0.025, 14.9, 0.0315, joint)
    Bm.build()
