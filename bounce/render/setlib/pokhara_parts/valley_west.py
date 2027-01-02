"""Real-3D west Phewa Lake landmarks for the outer Pokhara valley.

Covers Sarangkot (ridged hill, summit viewing deck + observation tower, hillside
tea stalls, stair trail, instanced trees, paragliders on figure-8 cruise routes),
the World Peace Pagoda peninsula (contoured shore, terrace, shanti_stupa,
monastery, flag garlands, landing + moored boat) and Pumdikot (contoured shore,
curved steps, sculpted seated Mahadev, circumambulation deck, lamp bollards,
east-foot shrine).

Pure-Python section at the top (hill surface `hill_z`, mesh generators, glider
figure-8 routes, bounds/skirt config) has no bpy dependency so layout, skirt,
route and sightline checks run in plain Python. All bpy imports are lazy inside
functions so `import valley_west` works without Blender.
"""
import math
import random

try:
    from . import valley_layout as L
except ImportError:  # pure-Python test import with pokhara_parts/ on sys.path
    import valley_layout as L

_TAU = 2.0 * math.pi

# ------------------------------------------------------------------ pure-Python layout & terrain

SKIRT_Z = -2.2
HILL_RINGS = 56
HILL_SEG = 112

# Deterministic value-noise + ridged multi-octave fbm (no bpy, no random state).
def _hash2(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + int(seed) * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return (n & 0xFFFFFF) / 16777216.0


def _vnoise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def _ridged(x, y, seed):
    total = norm = 0.0
    amp, freq = 0.5, 1.0
    for o in range(4):
        n = _vnoise(x * freq, y * freq, seed + o * 17)
        total += (1.0 - abs(2.0 * n - 1.0)) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.03
    return total / norm


HILLS = {
    "sarangkot": dict(cx=-382.0, cy=58.0, rx=96.0, ry=76.0, h=68.0, z0=0.0, seed=11,
                      ridge=0.24, t0=0.105, t1=0.36,
                      shoulder=(-412.0, 84.0, 44.0, 32.0, 12.0)),
    "peace": dict(cx=-560.0, cy=-150.0, rx=62.0, ry=50.0, h=28.0, z0=0.058, seed=23,
                  ridge=0.22, t0=0.105, t1=0.36),
    "pumdikot": dict(cx=-238.0, cy=-255.0, rx=58.0, ry=46.0, h=34.0, z0=0.058, seed=37,
                     ridge=0.22, t0=0.105, t1=0.36),
}

PENINSULAS = {
    "peace": dict(cx=-560.0, cy=-150.0, rx=96.0, ry=78.0, grx=88.0, gry=70.0,
                  phase=0.4, seed=64),
    "pumdikot": dict(cx=-238.0, cy=-255.0, rx=78.0, ry=64.0, grx=70.0, gry=56.0,
                     phase=1.7, seed=91),
}


def hill_z(name, x, y):
    """Exact ridged hill surface height used for hill meshes and every placement."""
    s = HILLS[name]
    dx = (x - s["cx"]) / s["rx"]
    dy = (y - s["cy"]) / s["ry"]
    t = math.hypot(dx, dy)
    if t >= 1.0 - 1e-9:
        return s["z0"]
    p = 0.5 * (1.0 + math.cos(math.pi * t))
    rn = _ridged(x * 0.035, y * 0.035, s["seed"])
    u = min(1.0, max(0.0, (t - s["t0"]) / (s["t1"] - s["t0"])))
    flat = u * u * (3.0 - 2.0 * u)
    z = p * (1.0 - s["ridge"] * flat * (1.0 - rn))
    sh = s.get("shoulder")
    if sh:
        sx, sy, srx, sry, shh = sh
        st = math.hypot((x - sx) / srx, (y - sy) / sry)
        if st < 1.0:
            z += (shh / s["h"]) * 0.5 * (1.0 + math.cos(math.pi * st)) * p
    return s["z0"] + s["h"] * min(1.0, z)


def hill_mesh(name, rings=HILL_RINGS, seg=HILL_SEG, skirt_z=SKIRT_Z):
    """Ridged hill mesh: centre fan + rings quads + deep skirt ring. Returns (verts, faces)."""
    s = HILLS[name]
    cx, cy, rx, ry = s["cx"], s["cy"], s["rx"], s["ry"]
    vs = [(cx, cy, s["z0"] + s["h"])]
    for k in range(1, rings + 1):
        t = k / rings
        for i in range(seg):
            a = _TAU * i / seg
            x = cx + rx * t * math.cos(a)
            y = cy + ry * t * math.sin(a)
            z = s["z0"] if k == rings else hill_z(name, x, y)
            vs.append((x, y, z))
    fs = []
    for i in range(seg):
        fs.append((0, 1 + i, 1 + (i + 1) % seg))
    for k in range(1, rings):
        a0 = 1 + (k - 1) * seg
        b0 = a0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            fs.append((a0 + i, b0 + i, b0 + j, a0 + j))
    a0 = 1 + (rings - 1) * seg
    b0 = len(vs)
    for i in range(seg):
        x, y, _z = vs[a0 + i]
        vs.append((x, y, skirt_z))
    for i in range(seg):
        j = (i + 1) % seg
        fs.append((a0 + i, b0 + i, b0 + j, a0 + j))
    return vs, fs


def _contour_ring(cx, cy, rx, ry, phase, wob, scale, z, n=48):
    pts = []
    for i in range(n):
        a = _TAU * i / n
        f = 1.0 + wob * (0.62 * math.sin(3.0 * a + phase) + 0.38 * math.cos(2.0 * a - phase))
        s = min(0.99, scale * f)  # clamped so geometry never leaves layout bounds
        pts.append((cx + rx * s * math.cos(a), cy + ry * s * math.sin(a), z))
    return pts


def peninsula_mesh(name, n=48, skirt_z=SKIRT_Z):
    """Contoured sand beach + raised grass plateau + underwater skirt. Returns dict of (verts, faces)."""
    s = PENINSULAS[name]
    cx, cy, rx, ry, grx, gry = s["cx"], s["cy"], s["rx"], s["ry"], s["grx"], s["gry"]
    ph = s["phase"]
    rim = _contour_ring(cx, cy, rx, ry, ph, 0.040, 0.985, 0.030, n)
    edge = _contour_ring(cx, cy, grx, gry, ph, 0.045, 0.985, 0.078, n)
    # sand beach band rim -> grass edge
    sv = list(rim) + list(edge)
    sf = []
    for i in range(n):
        j = (i + 1) % n
        sf.append((i, j, n + j, n + i))
    # underwater skirt rim -> bottom
    o = len(sv)
    for (x, y, _z) in rim:
        sv.append((x, y, skirt_z))
    for i in range(n):
        j = (i + 1) % n
        sf.append((i, o + i, o + j, j))
    # grass plateau fan
    gv = [(cx, cy, 0.086)] + list(edge)
    gf = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    return dict(sand=(sv, sf), grass=(gv, gf), rim=rim, edge=edge)


# ------------------------------------------------------------------ Paraglider figure-8 routes

GLIDER_BOX = (-354.0, -34.0, -294.0, 16.0)
GLIDER_Z_RANGE = (42.0, 68.0)

# (colour pair, centre x, centre y, amp_x, amp_y, base_z, z_amp, speed, phase, points)
_GLIDER_CFG = (
    (("red", "gold"), -326.0, -10.0, 20.0, 17.0, 50.5, 3.6, 6.4, 0.00),
    (("blue", "white"), -322.0, -8.5, 21.5, 18.5, 57.5, 3.2, 6.9, 0.17),
    (("teal", "gold"), -330.0, -12.0, 18.0, 16.0, 64.0, 3.0, 6.0, 0.36),
    (("orange", "white"), -318.0, -6.5, 21.0, 17.5, 45.5, 3.0, 5.7, 0.58),
)


def glider_points(cfg_index, n=48):
    """World polyline of a closed horizontal figure-8 (lemniscate) route at altitude."""
    _cols, cx, cy, ax, ay, bz, za, _spd, ph = _GLIDER_CFG[cfg_index]
    pts = []
    for i in range(n):
        t = _TAU * i / n
        x = cx + ax * math.sin(2.0 * t + ph)
        y = cy + ay * math.sin(t)
        z = bz + za * math.sin(2.0 * t + 0.7 + ph)
        pts.append((x, y, z))
    return pts


GLIDERS = tuple(
    dict(colors=_GLIDER_CFG[i][0], speed=_GLIDER_CFG[i][7], phase=_GLIDER_CFG[i][8],
         points=glider_points(i), seed=i)
    for i in range(len(_GLIDER_CFG))
)


def max_hill_z_in_rect(x0, y0, x1, y1, step=2.0):
    """Highest terrain height (any hill) sampled in an axis-aligned rectangle."""
    zmax = 0.058
    nx = int((x1 - x0) / step) + 1
    ny = int((y1 - y0) / step) + 1
    for ix in range(nx + 1):
        x = x0 + min(x1 - x0, ix * step)
        for iy in range(ny + 1):
            y = y0 + min(y1 - y0, iy * step)
            for nm in HILLS:
                z = hill_z(nm, x, y)
                if z > zmax:
                    zmax = z
    return zmax


# ------------------------------------------------------------------ landmark placement constants

SARANGKOT_DECK_Z = HILLS["sarangkot"]["z0"] + HILLS["sarangkot"]["h"] + 0.30
SARANGKOT_LOW_Z = SARANGKOT_DECK_Z - 1.0
SARANGKOT_LOW_R = 9.4
SARANGKOT_DECK_R = 7.8
SARANGKOT_TOWER = (-379.5, 56.0)
SARANGKOT_TEA = ((-396.0, 62.5, -90.0), (-368.5, 58.5, 90.0))
SARANGKOT_FLAG_POLE = (-386.2, 58.0)
SARANGKOT_WINDSOCKS = ((-392.5, 42.5), (-396.5, 45.5))
SARANGKOT_MEADOW = (-391.0, 43.8)
SARANGKOT_TRAIL_Y0 = HILLS["sarangkot"]["cy"] - 12.3
SARANGKOT_TRAIL_LEN = 54.0

PEACE_CX, PEACE_CY = HILLS["peace"]["cx"], HILLS["peace"]["cy"]
PEACE_TOP_Z = HILLS["peace"]["z0"] + HILLS["peace"]["h"]
PEACE_STUPA_Z = PEACE_TOP_Z - 0.01
PEACE_STUPA_SCALE = 0.76
PEACE_MONASTERY = (-492.0, -134.0)
PEACE_LANDING = (-468.5, -132.5)
PEACE_BOAT = (-466.2, -128.4)

PUMDIKOT_CX, PUMDIKOT_CY = HILLS["pumdikot"]["cx"], HILLS["pumdikot"]["cy"]
PUMDIKOT_TOP_Z = HILLS["pumdikot"]["z0"] + HILLS["pumdikot"]["h"]
PUMDIKOT_DECK_Z = PUMDIKOT_TOP_Z + 0.15
PUMDIKOT_SHRINE = (-184.0, -232.0)
PUMDIKOT_LANDING = (-166.0, -254.0)
PUMDIKOT_STATUE_R = 11.8


def sarangkot_trail_x(u):
    cx = HILLS["sarangkot"]["cx"]
    return cx + 13.0 * math.sin(u * math.pi * 4.0) * (0.30 + 0.70 * math.sin(u * math.pi) ** 0.6)


def sarangkot_trail(n=140):
    """Curved zig-zag stone trail descending the south slope: list of (x, y, z)."""
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        y = SARANGKOT_TRAIL_Y0 - SARANGKOT_TRAIL_LEN * u
        x = sarangkot_trail_x(u)
        out.append((x, y, hill_z("sarangkot", x, y) + 0.12))
    return out


PUMDIKOT_PATH_X1 = PUMDIKOT_CX + 30.0


def pumdikot_path_xy(t):
    x0, y0 = PUMDIKOT_LANDING
    x1, y1 = PUMDIKOT_PATH_X1, PUMDIKOT_CY
    x = x0 + (x1 - x0) * t
    y = y0 + (y1 - y0) * t + 9.0 * math.sin(math.pi * t) + 1.6 * math.sin(2.0 * math.pi * t)
    return x, y


def pumdikot_path_z(x, y):
    return max(0.14, hill_z("pumdikot", x, y) + 0.10)


def pumdikot_path(n=64):
    """Curved hillside path from the east landing up to the foot of the drum stair."""
    out = []
    for i in range(n):
        t = (i + 0.5) / n
        x, y = pumdikot_path_xy(t)
        out.append((x, y, pumdikot_path_z(x, y)))
    return out


def pumdikot_drum_steps(n=36, top_z=PUMDIKOT_DECK_Z, bottom_z=None):
    """Straight east stair flight from hill foot up to the circumambulation deck rim."""
    x_top = PUMDIKOT_CX + PUMDIKOT_STATUE_R  # east rim
    x_bot = PUMDIKOT_PATH_X1
    if bottom_z is None:
        bottom_z = pumdikot_path_z(x_bot, PUMDIKOT_CY)
    out = []
    for i in range(n):
        f = i / (n - 1)
        x = x_bot + (x_top - x_bot) * f
        z = bottom_z + (top_z - bottom_z) * f
        out.append((x, PUMDIKOT_CY, z))
    return out


PUMDIKOT_STAIRS = pumdikot_path() + pumdikot_drum_steps()


# ------------------------------------------------------------------ tree / rock scatter (pure config)

def _ellipse_ok(x, y, cx, cy, rx, ry, pad=0.0):
    return ((x - cx) / (rx + pad)) ** 2 + ((y - cy) / (ry + pad)) ** 2 <= 1.0


def scatter_forest(kind, count, seed, exclude_boxes=(), exclude_circles=(), clearing=None):
    """Deterministic tree placements [(x, y, z, variant, scale, yaw)] inside allowed peninsula/hill."""
    rng = random.Random(seed)
    out = []
    tries = 0
    while len(out) < count and tries < count * 80:
        tries += 1
        if kind == "sarangkot":
            cx, cy = HILLS["sarangkot"]["cx"], HILLS["sarangkot"]["cy"]
            rx, ry = HILLS["sarangkot"]["rx"] * 0.86, HILLS["sarangkot"]["ry"] * 0.86
            ang = rng.uniform(0.0, _TAU)
            rad = math.sqrt(rng.uniform(0.005, 1.0))
            x, y = cx + rx * rad * math.cos(ang), cy + ry * rad * math.sin(ang)
            if math.hypot(x - cx, y - cy) < 13.8:
                continue
            # keep the zig-zag stair trail corridor clear
            if SARANGKOT_TRAIL_Y0 - SARANGKOT_TRAIL_LEN <= y <= SARANGKOT_TRAIL_Y0:
                u = (SARANGKOT_TRAIL_Y0 - y) / SARANGKOT_TRAIL_LEN
                if abs(x - sarangkot_trail_x(u)) < 4.2:
                    continue
            z = hill_z(kind, x, y)
        else:
            s = PENINSULAS[kind]
            cx, cy, grx, gry = s["cx"], s["cy"], s["grx"] * 0.93, s["gry"] * 0.93
            ang = rng.uniform(0.0, _TAU)
            rad = math.sqrt(rng.uniform(0.01, 1.0))
            x, y = cx + grx * rad * math.cos(ang), cy + gry * rad * math.sin(ang)
            t = math.hypot((x - HILLS[kind]["cx"]) / HILLS[kind]["rx"],
                           (y - HILLS[kind]["cy"]) / HILLS[kind]["ry"])
            if t < 0.30:  # keep summit/drum clear
                continue
            z = hill_z(kind, x, y) if t < 1.0 else 0.078
            if kind == "peace":
                if math.hypot(x - PEACE_CX, y - PEACE_CY) < 18.0:
                    continue
                if math.hypot(x - PEACE_MONASTERY[0], y - PEACE_MONASTERY[1]) < 14.0:
                    continue
                if abs(x - PEACE_LANDING[0]) < 8.0 and abs(y - PEACE_LANDING[1]) < 8.0:
                    continue
                # keep the four cardinal stair flights clear
                if math.hypot(x - PEACE_CX, y - PEACE_CY) < 29.0 and (
                        abs(x - PEACE_CX) < 4.6 or abs(y - PEACE_CY) < 4.6):
                    continue
            else:
                if math.hypot(x - PUMDIKOT_SHRINE[0], y - PUMDIKOT_SHRINE[1]) < 8.5:
                    continue
                if abs(x - PUMDIKOT_LANDING[0]) < 6.0 and abs(y - PUMDIKOT_LANDING[1]) < 5.0:
                    continue
                # keep the east stair corridor and curved landing path clear
                if abs(y - PUMDIKOT_CY) < 4.5 and x > PUMDIKOT_CX + 10.0:
                    continue
                near_path = False
                for i in range(24):
                    tx, ty = pumdikot_path_xy(i / 24.0)
                    if math.hypot(x - tx, y - ty) < 4.0:
                        near_path = True
                        break
                if near_path:
                    continue
        if clearing and math.hypot(x - clearing[0], y - clearing[1]) < clearing[2]:
            continue
        if any(x0 <= x <= x1 and y0 <= y <= y1 for (x0, y0, x1, y1) in exclude_boxes):
            continue
        if any(math.hypot(x - ex, y - ey) < er for (ex, ey, er) in exclude_circles):
            continue
        if any(math.hypot(x - ox, y - oy) < 3.2 for (ox, oy, _z, _v, _s, _y) in out):
            continue
        variant = rng.randrange(5)  # 0..2 pines, 3..4 broadleaf
        if kind == "sarangkot" and rng.random() < 0.72:
            variant = rng.randrange(3)
        elif kind == "peace" and rng.random() < 0.45:
            variant = 3 + rng.randrange(2)
        out.append((x, y, z - 0.10, variant, rng.uniform(0.9, 1.45), rng.uniform(0.0, 360.0)))
    return out


SARANGKOT_TREES = scatter_forest(
    "sarangkot", 78, 401,
    exclude_circles=((HILLS["sarangkot"]["cx"], HILLS["sarangkot"]["cy"], 12.2),
                     (SARANGKOT_TEA[0][0], SARANGKOT_TEA[0][1], 6.0),
                     (SARANGKOT_TEA[1][0], SARANGKOT_TEA[1][1], 6.0)),
    clearing=(SARANGKOT_MEADOW[0], SARANGKOT_MEADOW[1], 10.5),
)
PEACE_TREES = scatter_forest("peace", 38, 502)
PUMDIKOT_TREES = scatter_forest("pumdikot", 34, 603)

# tree template layout: 0..2 pine seeds, 3..4 broadleaf seeds
TREE_TEMPLATES = (
    ("pine", 11), ("pine", 23), ("pine", 37), ("broadleaf", 41), ("broadleaf", 59),
)


# ------------------------------------------------------------------ materials (lazy bpy, valley_* only)

_PROP_KEYS = (
    "bark", "leaf_dark", "leaf_mid", "leaf_sun", "pine_a", "pine_b",
    "canvas_blue", "canvas_red", "canvas_teal", "canvas_white",
    "cow_dark", "cow_tan", "cow_white", "flower_y", "glass_dark", "marigold",
    "rubber_dark", "sign_cream", "vest_orange", "vest_red",
    "brass", "brick", "darkwood", "diya_glow", "flame", "gold", "gold_bright",
    "lightstone", "metal_dark", "moss_stone", "rope", "slate",
    "stupa_shade", "stupa_white", "wood", "bulb_warm",
)


def _materials(M):
    """Create/cache all west-valley materials. New keys only; never overwrites M entries."""
    import bpy
    from sets import EMIT_GAIN, emit_mat, mat
    from . import materials as PM
    import pokhara_props

    def cached(name):
        return bpy.data.materials.get(name)

    def grain(name, color, rough=0.85, spec=0.25, var=0.14, nscale=1.6, **kw):
        m = cached(name)
        if m is None:
            m = PM._grain_mat(name, color, rough=rough, spec=spec, var=var, nscale=nscale, **kw)
        return m

    def wood(name, color, rough=0.72):
        m = cached(name)
        if m is None:
            m = PM._wood_mat(name, color, rough=rough)
        return m

    def cloth(name, color, rough=0.88, two_sided=True, weave=16.0, var=0.12, seed=0.0):
        m = cached(name)
        if m is None:
            m = PM._cloth(name, color, rough=rough, two_sided=two_sided, weave=weave,
                          var_w=var, var_t=var * 1.25, seed=seed)
        return m

    def metal(m, value):
        b = PM._bsdf(m)
        if b is not None and "Metallic" in b.inputs:
            b.inputs["Metallic"].default_value = value
        return m

    def lit(name, color, rough=0.5, spec=0.4, emit=1.0, metallic=0.0):
        m = cached(name)
        if m is not None:
            return m
        m = mat(name, color, rough, emit=emit, spec=spec)
        if metallic:
            metal(m, metallic)
        return m

    def hill_mat():
        name = "valley_w_hill"
        m = cached(name)
        if m is not None:
            return m
        m, nt, b = PM._rebuild(name)
        m.diffuse_color = PM.hexcol("#3e5a3f") if hasattr(PM, "hexcol") else (0.06, 0.1, 0.06, 1)
        b.inputs["Roughness"].default_value = 0.94
        b.inputs["Specular IOR Level"].default_value = 0.08
        nz = PM._noise(nt, scale=0.055, detail=5.0, rough=0.62)
        grass = PM._tone_ramp(nt, (0.055, 0.115, 0.06, 1.0), 0.30, pos=(0.25, 0.75),
                              source=nz.outputs["Fac"])
        rock_nz = PM._noise(nt, scale=0.10, detail=4.0, rough=0.60, loc=(4.2, 1.7, 0.5))
        rock = PM._tone_ramp(nt, (0.115, 0.108, 0.095, 1.0), 0.26, pos=(0.28, 0.72),
                             source=rock_nz.outputs["Fac"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        slope = nt.nodes.new("ShaderNodeMapRange")
        slope.inputs["From Min"].default_value = 0.58
        slope.inputs["From Max"].default_value = 0.88
        slope.inputs["To Min"].default_value = 1.0
        slope.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], slope.inputs["Value"])
        patch = nt.nodes.new("ShaderNodeMapRange")
        patch.inputs["From Min"].default_value = 0.42
        patch.inputs["From Max"].default_value = 0.70
        nt.links.new(rock_nz.outputs["Fac"], patch.inputs["Value"])
        pmul = nt.nodes.new("ShaderNodeMath")
        pmul.operation = "MULTIPLY"
        nt.links.new(patch.outputs["Result"], pmul.inputs[0])
        pmul.inputs[1].default_value = 0.42
        pmax = nt.nodes.new("ShaderNodeMath")
        pmax.operation = "MAXIMUM"
        nt.links.new(slope.outputs["Result"], pmax.inputs[0])
        nt.links.new(pmul.outputs[0], pmax.inputs[1])
        mixc = nt.nodes.new("ShaderNodeMix")
        mixc.data_type, mixc.blend_type = "RGBA", "MIX"
        nt.links.new(pmax.outputs[0], mixc.inputs[0])
        nt.links.new(grass.outputs["Color"], mixc.inputs[6])
        nt.links.new(rock.outputs["Color"], mixc.inputs[7])
        nt.links.new(mixc.outputs[2], b.inputs["Base Color"])
        bn = PM._noise(nt, scale=0.35, detail=3.0, rough=0.6, loc=(1.1, 2.3, 0.4))
        PM._to_normal(nt, b, bn.outputs["Fac"], 0.85, 0.45)
        PM._rough_var(nt, b, 0.82, 0.98, scale=0.4)
        dn = PM._noise(nt, scale=0.16, detail=5.0, rough=0.62, loc=(3.1, 5.7, 0.9))
        from . import valley_kit as _vk
        _vk.apply_displacement(m, dn.outputs["Fac"], scale=0.9, midlevel=0.30)
        return m

    D = {
        "hill": hill_mat(),
        "rock": grain("valley_w_rock", "#646057", rough=0.92, spec=0.16, var=0.28, nscale=0.45,
                      bump_scale=1.4, bump_strength=0.8, bump_dist=0.18, seed=2.1),
        "strata": grain("valley_w_strata", "#514c44", rough=0.94, spec=0.12, var=0.24, nscale=0.8,
                        nstretch=(1.0, 1.0, 5.0), bump_scale=3.0, bump_strength=0.6,
                        bump_dist=0.10, seed=3.4),
        "sand": grain("valley_w_sand", "#b6a888", rough=0.92, spec=0.14, var=0.18, nscale=1.2,
                      bump_scale=16.0, bump_strength=0.35, bump_dist=0.025, seed=4.2),
        "shingle": grain("valley_w_shingle", "#857f73", rough=0.90, spec=0.18, var=0.22, nscale=2.0,
                         bump_scale=14.0, bump_strength=0.45, bump_dist=0.03, seed=5.5),
        "stone": grain("valley_w_stone", "#8f887a", rough=0.90, spec=0.20, var=0.20, nscale=1.8,
                       bump_scale=12.0, bump_strength=0.45, bump_dist=0.03, seed=6.1),
        "stone_dark": grain("valley_w_stone_dark", "#5c5950", rough=0.92, spec=0.18, var=0.20,
                            nscale=1.8, bump_scale=12.0, bump_strength=0.50, bump_dist=0.03, seed=7.3),
        "plinth": grain("valley_w_plinth", "#c6bda9", rough=0.88, spec=0.18, var=0.10, nscale=1.6,
                        bump_scale=14.0, bump_strength=0.30, bump_dist=0.02, seed=8.2),
        "white": grain("valley_w_white", "#eae4d6", rough=0.82, spec=0.22, var=0.05, nscale=1.6,
                       bump_scale=20.0, bump_strength=0.22, bump_dist=0.015, seed=9.4),
        "cream": grain("valley_w_cream", "#d9cbaa", rough=0.86, spec=0.20, var=0.10, nscale=1.6,
                       bump_scale=18.0, bump_strength=0.25, bump_dist=0.015, seed=10.3),
        "wall_red": grain("valley_w_wall_red", "#8a3b2c", rough=0.88, spec=0.18, var=0.12,
                          nscale=1.8, bump_scale=16.0, bump_strength=0.28, bump_dist=0.02, seed=11.1),
        "roof_red": grain("valley_w_roof_red", "#8f2f27", rough=0.72, spec=0.30, var=0.16,
                          nscale=2.2, bump_scale=9.0, bump_strength=0.45, bump_dist=0.025,
                          two_sided=True, seed=12.2),
        "roof_slate": grain("valley_w_roof_slate", "#4c5560", rough=0.78, spec=0.28, var=0.14,
                            nscale=2.2, bump_scale=9.0, bump_strength=0.40, bump_dist=0.025,
                            two_sided=True, seed=13.1),
        "roof_tin": metal(grain(
            "valley_w_roof_tin", "#7d8790", rough=0.52, spec=0.44, var=0.18, nscale=3.2,
            nstretch=(1.0, 12.0, 1.0), bump_scale=2.0, bump_stretch=(1.0, 26.0, 1.0),
            bump_strength=0.62, bump_dist=0.03, seed=14.3), 0.50),
        "roof_gold": metal(grain("valley_w_roof_gold", "#c79a3a", rough=0.40, spec=0.70, var=0.10,
                                 nscale=2.0, bump_scale=14.0, bump_strength=0.20, bump_dist=0.02,
                                 two_sided=True, seed=15.2), 0.80),
        "timber": wood("valley_w_timber", "#6b4a2e", rough=0.72),
        "timber_dark": wood("valley_w_timber_dark", "#3d2a1b", rough=0.74),
        "gold": metal(grain("valley_w_gold", "#dfab3d", rough=0.26, spec=0.80, var=0.05,
                            nscale=2.4, bump_scale=18.0, bump_strength=0.12, bump_dist=0.01,
                            seed=16.0), 0.92),
        "gold_bright": metal(grain("valley_w_gold_bright", "#f4c95a", rough=0.22, spec=0.85,
                                   var=0.03, nscale=2.4, bump_scale=18.0, bump_strength=0.10,
                                   bump_dist=0.01, seed=17.1), 0.92),
        "brass": metal(grain("valley_w_brass", "#b8862f", rough=0.32, spec=0.72, var=0.08,
                             nscale=2.4, bump_scale=18.0, bump_strength=0.14, bump_dist=0.01,
                             seed=18.4), 0.85),
        "metal_dark": metal(grain("valley_w_metal_dark", "#2c3038", rough=0.48, spec=0.52,
                                  var=0.10, nscale=2.0, bump_scale=20.0, bump_strength=0.18,
                                  bump_dist=0.01, seed=19.2), 0.55),
        "statue": grain("valley_w_statue", "#3f4246", rough=0.82, spec=0.34, var=0.07, nscale=0.8,
                        bump_scale=6.0, bump_strength=0.16, bump_dist=0.02, seed=20.5),
        "lamp": lit("valley_w_lamp", "#ffc07a", rough=0.38, spec=0.35, emit=3.0),
        "win_lit": lit("valley_w_win_lit", "#ffca7a", rough=0.4, spec=0.3, emit=1.5),
        "win_dark": grain("valley_w_win_dark", "#1d2a36", rough=0.22, spec=0.65, var=0.05,
                          nscale=3.0, bump_scale=18.0, bump_strength=0.08, bump_dist=0.01, seed=21.3),
        "rope": grain("valley_w_rope", "#8a7752", rough=0.90, spec=0.12, var=0.12, nscale=3.0,
                      bump_scale=24.0, bump_strength=0.25, bump_dist=0.01, seed=22.1),
        "flag_red": cloth("valley_w_flag_red", "#b8322a", seed=31.0),
        "flag_blue": cloth("valley_w_flag_blue", "#2f5d9a", seed=32.0),
        "flag_white": cloth("valley_w_flag_white", "#e8e2d0", seed=33.0),
        "flag_green": cloth("valley_w_flag_green", "#3c7a46", seed=34.0),
        "flag_yellow": cloth("valley_w_flag_yellow", "#d9a62e", seed=35.0),
        "flag_orange": cloth("valley_w_flag_orange", "#d97a2b", seed=36.0),
        "sock_orange": cloth("valley_w_sock_orange", "#e2681f", rough=0.86, weave=18.0, seed=37.0),
        "sock_white": cloth("valley_w_sock_white", "#efe9df", rough=0.86, weave=18.0, seed=38.0),
    }
    # existing shared valley materials named by the plan (never modified or re-cached)
    D["wall_wood"] = M.get("wall_wood", D["cream"])
    D["tin"] = M.get("roof_tin", D["roof_tin"])
    for k, m in D.items():
        if k in ("wall_wood", "tin"):
            continue
        M["w_" + k] = m

    PMOD = {}
    for idx, key in enumerate(_PROP_KEYS):
        name = "valley_wp_" + key
        m = cached(name)
        if m is None:
            ent = pokhara_props.PALETTE.get(key)
            emit = 0.0
            if ent is not None:
                col, rough, spec, nvar, nscale, two_sided = ent
            else:
                col, rough, spec, nvar, nscale, two_sided, emit = pokhara_props.PROP_PALETTE[key]
            is_metal = key in ("gold", "gold_bright", "brass")
            if emit > 0.0 and not is_metal:
                m = emit_mat(name, col, emit)
            elif key.startswith("canvas"):
                m = PM._cloth(name, col, rough=rough, two_sided=True, weave=16.0,
                              var_w=nvar, var_t=nvar * 1.25, seed=idx * 0.71 + 1.0)
            else:
                m = PM._grain_mat(name, col, rough=rough, spec=spec, var=nvar, nscale=nscale,
                                  nstretch=None, bump_scale=18.0, bump_strength=0.26,
                                  bump_dist=0.02, two_sided=two_sided, seed=idx * 0.73 + 0.4)
                if is_metal:
                    metal(m, 0.92 if key == "gold_bright" else 0.80)
                    bs = PM._bsdf(m)
                    if bs is not None and emit > 0.0:
                        try:
                            bs.inputs["Emission Color"].default_value = __import__("sets").hexcol(col)
                            bs.inputs["Emission Strength"].default_value = emit * EMIT_GAIN
                        except KeyError:
                            pass
        PMOD[key] = m
        M["w_p_" + key] = m
    D["lightstone"] = PMOD["lightstone"]
    return D, PMOD


# ------------------------------------------------------------------ mesh helpers (lazy bpy via Batch/Template)

def _part(B, matl, verts, faces):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _quad(B, matl, p0, p1, p2, p3):
    _part(B, matl, [p0, p1, p2, p3], [(0, 1, 2, 3)])


def _rod(B, matl, p0, p1, w, h=None):
    """Oriented rectangular rod/prism between two 3D points."""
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
    vs = []
    for (px, py, pz) in (p0, p1):
        for (a, c) in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    fs = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    _part(B, matl, vs, fs)


def _rot_xy(x, y, cx, cy, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ox, oy = x - cx, y - cy
    return cx + ox * c - oy * s, cy + ox * s + oy * c


def _tri(B, matl, p0, p1, p2):
    _part(B, matl, [p0, p1, p2], [(0, 1, 2)])


def _build_smooth(parts, name):
    """Build smooth-shaded object(s) from dict mat -> (verts, faces), recalculating normals."""
    import bpy
    import bmesh
    obs = []
    for matl, (vs, fs) in parts.items():
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs, [], fs)
        me.materials.append(matl)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    return obs


def _batch_to_template(name, B):
    from townkit import Template
    t = Template(name)
    for matl, (vs, fs) in B.parts.items():
        mi = t._mat(matl)
        o = len(t._verts)
        t._verts.extend(vs)
        for f in fs:
            t._faces.append(tuple(o + i for i in f))
            t._fidx.append(mi)
            t._fuvs.append(t._face_box_uvs([vs[i] for i in f]))
    return t


def _place(t, x, y, z, yaw=0.0, scale=1.0, name=None, shadow=True):
    ob = t.place(x, y, yaw=yaw, z=z, scale=scale, name=name)
    if not shadow:
        try:
            ob.visible_shadow = False
        except Exception:
            pass
    return ob


def _raw_template(name, matl, verts, faces):
    from townkit import Template
    t = Template(name)
    mi = t._mat(matl)
    for f in faces:
        pts = [verts[i] for i in f]
        o = len(t._verts)
        t._verts.extend(pts)
        t._faces.append(tuple(range(o, o + len(pts))))
        t._fidx.append(mi)
        t._fuvs.append(t._face_box_uvs(pts))
    return t


# ------------------------------------------------------------------ smooth sculpt / mesh primitives (pure math)

def _addp(parts, matl, verts, faces):
    vs, fs = parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _ellipsoid_p(parts, matl, c, rx, ry, rz, segs=12, rings=6, yaw=0.0, pitch=0.0, roll=0.0):
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    cx, cy, cz = c

    def xf(x, y, z):
        x, y, z = x * rx, y * ry, z * rz
        y, z = y * cp - z * sp, y * sp + z * cp
        x, z = x * cr + z * sr, -x * sr + z * cr
        return (cx + x * cy_ - y * sy_, cy + x * sy_ + y * cy_, cz + z)

    vs = [xf(0.0, 0.0, 1.0)]
    for j in range(1, rings):
        phi = math.pi * j / rings
        z = math.cos(phi)
        r = math.sin(phi)
        for i in range(segs):
            a = _TAU * i / segs
            vs.append(xf(r * math.cos(a), r * math.sin(a), z))
    bot = len(vs)
    vs.append(xf(0.0, 0.0, -1.0))
    fs = []
    for i in range(segs):
        fs.append((0, 1 + i, 1 + (i + 1) % segs))
    for j in range(rings - 2):
        a0 = 1 + j * segs
        b0 = a0 + segs
        for i in range(segs):
            k = (i + 1) % segs
            fs.append((a0 + i, b0 + i, b0 + k, a0 + k))
    a0 = 1 + (rings - 2) * segs
    for i in range(segs):
        fs.append((a0 + i, bot, a0 + (i + 1) % segs))
    _addp(parts, matl, vs, fs)


def _lathe_p(parts, matl, profile, center=(0.0, 0.0, 0.0), segs=16):
    """Revolve (radius, z) profile around local Z at center."""
    cx, cy, cz = center
    rings = []
    for (r, z) in profile:
        if r <= 1e-5:
            rings.append([(cx, cy, cz + z)])
        else:
            rings.append([(cx + r * math.cos(_TAU * i / segs),
                           cy + r * math.sin(_TAU * i / segs), cz + z) for i in range(segs)])
    vs, fs = [], []
    idx = []
    for ring in rings:
        base = len(vs)
        vs.extend(ring)
        idx.append((base, len(ring)))
    for k in range(len(rings) - 1):
        (b0, n0), (b1, n1) = idx[k], idx[k + 1]
        if n0 == 1 and n1 == segs:
            for i in range(segs):
                fs.append((b0, b1 + (i + 1) % segs, b1 + i))
        elif n0 == segs and n1 == 1:
            for i in range(segs):
                fs.append((b0 + i, b0 + (i + 1) % segs, b1))
        elif n0 == segs and n1 == segs:
            for i in range(segs):
                j = (i + 1) % segs
                fs.append((b0 + i, b0 + j, b1 + j, b1 + i))
    _addp(parts, matl, vs, fs)


def _loft_p(parts, matl, rings, segs=16):
    """Vertical elliptical loft rings: (z, rx, ry, y_off)."""
    vs = []
    for (z, rx, ry, yo) in rings:
        for i in range(segs):
            a = _TAU * i / segs
            vs.append((rx * math.cos(a), yo + ry * math.sin(a), z))
    fs = []
    for k in range(len(rings) - 1):
        a0 = k * segs
        b0 = a0 + segs
        for i in range(segs):
            j = (i + 1) % segs
            fs.append((a0 + i, a0 + j, b0 + j, b0 + i))
    z0, _rx, _ry, yo0 = rings[0]
    z1, _rx, _ry, yo1 = rings[-1]
    c0 = len(vs)
    vs.append((0.0, yo0, z0))
    c1 = len(vs)
    vs.append((0.0, yo1, z1))
    for i in range(segs):
        j = (i + 1) % segs
        fs.append((c0, j, i))
        top0 = (len(rings) - 1) * segs
        fs.append((c1, top0 + i, top0 + j))
    _addp(parts, matl, vs, fs)


def _path_tube_p(parts, matl, pts, radii, segs=8, caps=True):
    """Smooth tube along a 3D polyline with per-point radii."""
    n = len(pts)
    vs = []
    frames = []
    for i in range(n):
        if i == 0:
            tx, ty, tz = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2]
        elif i == n - 1:
            tx, ty, tz = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1], pts[-1][2] - pts[-2][2]
        else:
            tx, ty, tz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1], pts[i + 1][2] - pts[i - 1][2]
        ln = math.sqrt(tx * tx + ty * ty + tz * tz)
        if ln < 1e-8:
            tx, ty, tz = 0.0, 0.0, 1.0
        else:
            tx, ty, tz = tx / ln, ty / ln, tz / ln
        rx_, ry_, rz_ = (0.0, 0.0, 1.0) if abs(tz) < 0.92 else (0.0, 1.0, 0.0)
        sx = ty * rz_ - tz * ry_
        sy = tz * rx_ - tx * rz_
        sz = tx * ry_ - ty * rx_
        sl = math.sqrt(sx * sx + sy * sy + sz * sz) or 1.0
        sx, sy, sz = sx / sl, sy / sl, sz / sl
        ux = sy * tz - sz * ty
        uy = sz * tx - sx * tz
        uz = sx * ty - sy * tx
        frames.append((sx, sy, sz, ux, uy, uz))
    for i, (px, py, pz) in enumerate(pts):
        r = radii[i] if i < len(radii) else radii[-1]
        sx, sy, sz, ux, uy, uz = frames[i]
        for k in range(segs):
            a = _TAU * k / segs
            ca, sa = math.cos(a) * r, math.sin(a) * r
            vs.append((px + sx * ca + ux * sa, py + sy * ca + uy * sa, pz + sz * ca + uz * sa))
    fs = []
    for i in range(n - 1):
        a0 = i * segs
        b0 = a0 + segs
        for k in range(segs):
            j = (k + 1) % segs
            fs.append((a0 + k, b0 + k, b0 + j, a0 + j))
    if caps:
        c0 = len(vs)
        vs.append(pts[0])
        c1 = len(vs)
        vs.append(pts[-1])
        for k in range(segs):
            j = (k + 1) % segs
            fs.append((c0, k, j))
            last = (n - 1) * segs
            fs.append((c1, last + j, last + k))
    _addp(parts, matl, vs, fs)


def _bezier_pts(s, e, w, n=7):
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = (1.0 - t) ** 2
        b = 2.0 * (1.0 - t) * t
        c = t ** 2
        out.append((a * s[0] + b * e[0] + c * w[0],
                    a * s[1] + b * e[1] + c * w[1],
                    a * s[2] + b * e[2] + c * w[2]))
    return out


def _arm_p(parts, matl, s, e, w, radii=(0.78, 0.54, 0.36), segs=8):
    pts = _bezier_pts(s, e, w, 7)
    rs = [radii[0], radii[0] * 0.92 + radii[1] * 0.08, radii[0] * 0.55 + radii[1] * 0.45,
          radii[1], radii[1] * 0.55 + radii[2] * 0.45, radii[1] * 0.2 + radii[2] * 0.8, radii[2]]
    _path_tube_p(parts, matl, pts, rs, segs=segs, caps=True)
    _ellipsoid_p(parts, matl, s, radii[0] * 1.04, radii[0] * 0.95, radii[0] * 0.98, segs=10, rings=5)
    _ellipsoid_p(parts, matl, e, radii[1] * 1.08, radii[1] * 1.02, radii[1] * 1.05, segs=10, rings=5)
    _ellipsoid_p(parts, matl, w, radii[2] * 1.12, radii[2] * 1.12, radii[2] * 1.15, segs=10, rings=5)


def _mahadev_parts(parts, D):
    """Sculpted seated Mahadev (local +Y = front, z=0 at deck top). Returns overall top local z."""
    S = D["statue"]
    G = D["gold"]
    GB = D["gold_bright"]
    ST = D["stone"]

    # --- two-tier pedestal + multi-petal lotus seat
    _lathe_p(parts, ST, [(0.0, 0.0), (6.0, 0.0), (6.0, 0.28), (5.65, 0.36), (5.65, 0.62),
                         (5.15, 0.72), (5.15, 0.86), (0.0, 0.86)], segs=28)
    _path_tube_p(parts, G, [(4.75 * math.cos(_TAU * i / 28), 4.75 * math.sin(_TAU * i / 28), 0.92)
                            for i in range(29)], [0.11] * 29, segs=6, caps=False)
    _lathe_p(parts, S, [(0.0, 0.86), (4.65, 0.86), (4.2, 1.08), (0.0, 1.08)], segs=24)
    for ring, (cnt, rad, zc, rx, ry, rz, pitch, off) in enumerate((
        (16, 4.05, 1.32, 0.64, 1.55, 0.34, 0.44, 0.0),
        (16, 3.18, 1.62, 0.58, 1.34, 0.32, 0.60, math.pi / 16.0),
    )):
        for k in range(cnt):
            a = off + _TAU * k / cnt
            yaw = a - math.pi * 0.5
            _ellipsoid_p(parts, S, (rad * math.cos(a), rad * math.sin(a), zc),
                         rx, ry, rz, segs=8, rings=5, yaw=yaw, pitch=pitch)
    _lathe_p(parts, S, [(0.0, 1.38), (3.75, 1.38), (3.55, 1.70), (2.9, 1.90), (0.0, 1.90)], segs=20)

    # --- crossed legs, dhoti drape, feet, belt
    _ellipsoid_p(parts, S, (0.0, 0.0, 2.82), 1.95, 1.48, 1.05, segs=14, rings=6)
    for sgn in (-1.0, 1.0):
        _ellipsoid_p(parts, S, (sgn * 2.12, 0.72, 2.50), 1.36, 1.52, 1.00, segs=12, rings=6)
        _path_tube_p(parts, S, [(sgn * 1.15, 0.05, 2.85), (sgn * 1.9, 0.55, 2.62), (sgn * 2.15, 0.95, 2.45)],
                     [0.92, 0.84, 0.72], segs=10)
        _path_tube_p(parts, S, [(sgn * 1.95, 0.86, 2.40), (sgn * 1.15, 1.62, 2.28),
                                (sgn * 0.15, 1.86, 2.22), (-sgn * 0.55, 1.94, 2.20)],
                     [0.68, 0.60, 0.52, 0.44], segs=8)
        _ellipsoid_p(parts, S, (-sgn * 0.58, 2.02, 2.26), 0.76, 0.46, 0.38, segs=10, rings=5,
                     yaw=0.3, pitch=-0.15)
    _ellipsoid_p(parts, S, (0.0, 1.32, 2.48), 2.18, 0.70, 1.12, segs=14, rings=6)
    for px_ in (-0.75, -0.25, 0.25, 0.75):
        _path_tube_p(parts, S, [(px_ * 0.65, 1.05, 3.30), (px_, 1.70, 2.60), (px_ * 1.1, 1.86, 1.98)],
                     [0.15, 0.14, 0.09], segs=6)
    _path_tube_p(parts, G, [(1.72 * math.cos(_TAU * i / 22), 0.05 + 1.18 * math.sin(_TAU * i / 22), 3.52)
                            for i in range(23)], [0.14] * 23, segs=6, caps=False)
    _ellipsoid_p(parts, GB, (0.0, 1.24, 3.52), 0.42, 0.22, 0.34, segs=10, rings=5)

    # --- torso loft, chest, neck, head
    _loft_p(parts, S, [(3.25, 1.74, 1.18, -0.04), (3.85, 1.45, 1.04, 0.0),
                       (4.75, 1.58, 1.12, 0.05), (5.70, 1.94, 1.30, 0.10),
                       (6.70, 2.34, 1.48, 0.12), (7.45, 2.42, 1.32, 0.06),
                       (7.92, 1.78, 1.06, 0.0)], segs=18)
    for sgn in (-1.0, 1.0):
        _ellipsoid_p(parts, S, (sgn * 0.98, 1.32, 6.55), 0.95, 0.46, 0.74, segs=10, rings=5)
    _path_tube_p(parts, S, [(0.0, 0.06, 7.78), (0.0, 0.12, 8.34), (0.0, 0.16, 8.78)],
                 [0.72, 0.66, 0.62], segs=12)
    _ellipsoid_p(parts, S, (0.0, 0.18, 9.48), 0.98, 0.98, 1.18, segs=16, rings=8)
    _ellipsoid_p(parts, S, (0.0, 0.42, 8.94), 0.76, 0.68, 0.62, segs=12, rings=6)
    _ellipsoid_p(parts, S, (0.0, 1.10, 9.42), 0.19, 0.27, 0.42, segs=8, rings=5)
    _ellipsoid_p(parts, S, (0.0, 1.06, 9.02), 0.31, 0.13, 0.11, segs=8, rings=4)
    for sgn in (-1.0, 1.0):
        _ellipsoid_p(parts, S, (sgn * 0.98, 0.15, 9.40), 0.16, 0.25, 0.60, segs=8, rings=5)
        _ellipsoid_p(parts, S, (sgn * 1.10, 0.16, 8.74), 0.23, 0.16, 0.44, segs=8, rings=5)
        _ellipsoid_p(parts, S, (sgn * 0.40, 0.94, 9.74), 0.26, 0.10, 0.075, segs=8, rings=4)
    _ellipsoid_p(parts, GB, (0.0, 1.08, 9.96), 0.10, 0.07, 0.28, segs=8, rings=4)

    # --- jatamukuta crown + gold bands + crescent moon
    _ellipsoid_p(parts, S, (0.0, 0.04, 10.34), 1.08, 1.05, 0.94, segs=14, rings=6)
    _lathe_p(parts, S, [(0.0, 10.50), (1.06, 10.50), (1.12, 10.82), (0.96, 11.22),
                        (1.01, 11.68), (0.81, 12.16), (0.85, 12.52), (0.64, 12.94),
                        (0.65, 13.22), (0.43, 13.52), (0.23, 13.76), (0.09, 13.90),
                        (0.0, 13.96)], segs=16)
    _path_tube_p(parts, G, [(0.98 * math.cos(_TAU * i / 20), 0.98 * math.sin(_TAU * i / 20), 10.98)
                            for i in range(21)], [0.085] * 21, segs=6, caps=False)
    _path_tube_p(parts, G, [(0.86 * math.cos(_TAU * i / 20), 0.86 * math.sin(_TAU * i / 20), 11.98)
                            for i in range(21)], [0.07] * 21, segs=6, caps=False)
    _path_tube_p(parts, GB, [(-0.62, 1.03, 12.86), (-0.52, 1.03, 12.48), (-0.27, 1.03, 12.22),
                             (0.0, 1.03, 12.14), (0.27, 1.03, 12.22), (0.52, 1.03, 12.48),
                             (0.62, 1.03, 12.86)], [0.05, 0.11, 0.14, 0.15, 0.14, 0.11, 0.05],
                  segs=6)

    # --- multi-headed cobra hood arch behind shoulders
    base_y = -1.55
    _path_tube_p(parts, S, [(0.0, -1.45, 4.2), (0.0, -1.6, 5.8), (0.0, -1.75, 7.4),
                            (0.0, -1.78, 8.9)], [0.24, 0.30, 0.34, 0.30], segs=8)
    for k in range(7):
        ang = math.radians(150.0 - k * 20.0)
        hx = 4.05 * math.cos(ang)
        hz = 9.15 + 3.65 * math.sin(ang)
        hy = base_y - 0.30 * math.sin(ang)
        _path_tube_p(parts, S, [(hx * 0.28, -1.55, 7.55), (hx * 0.72, hy + 0.16, (hz + 8.4) * 0.5),
                                (hx, hy, hz - 0.55)], [0.30, 0.24, 0.20], segs=6)
        _ellipsoid_p(parts, S, (hx, hy, hz), 0.64, 0.30, 1.08, segs=10, rings=5,
                     yaw=math.atan2(hx, 1.0) * 0.35)
        _ellipsoid_p(parts, S, (hx * 1.03, hy + 0.06, hz + 0.88), 0.29, 0.27, 0.40, segs=8, rings=4)
        for es in (-1.0, 1.0):
            _ellipsoid_p(parts, GB, (hx * 1.03 + es * 0.13, hy + 0.26, hz + 0.96),
                         0.055, 0.05, 0.07, segs=6, rings=3)

    # --- snake around neck + rudraksha mala
    loop = [(2.28 * math.cos(_TAU * i / 24), 1.34 * math.sin(_TAU * i / 24) + 0.04, 7.28
             + 0.16 * math.cos(2.0 * _TAU * i / 24)) for i in range(25)]
    _path_tube_p(parts, S, loop, [0.20] * 25, segs=6, caps=False)
    _ellipsoid_p(parts, S, (1.45, 1.28, 7.02), 0.34, 0.32, 0.26, segs=8, rings=4)
    _ellipsoid_p(parts, S, (-1.62, 1.06, 6.78), 0.26, 0.24, 0.22, segs=8, rings=4)
    for i in range(15):
        t = i / 14.0
        ang = math.pi * (0.12 + 0.76 * t)
        x = 1.55 * math.cos(ang)
        z = 5.15 + 2.35 * math.sin(ang)
        y = 1.48 + 0.30 * math.sin(ang) - 0.18 * abs(x) * 0.2
        _ellipsoid_p(parts, G, (x, y, z), 0.17, 0.16, 0.19, segs=6, rings=4)

    # --- four arms: front pair on knees, rear pair holding damaru + trishul
    # front right (-X) resting on knee
    _arm_p(parts, S, (-2.22, 0.32, 7.34), (-3.16, 1.18, 5.78), (-2.36, 2.06, 4.58))
    _ellipsoid_p(parts, S, (-2.22, 2.16, 4.66), 0.44, 0.58, 0.28, segs=10, rings=5, yaw=-0.25)
    # front left (+X) holding a golden lotus bud
    _arm_p(parts, S, (2.22, 0.32, 7.34), (3.18, 1.22, 5.82), (3.26, 2.02, 4.86))
    _ellipsoid_p(parts, S, (3.26, 2.12, 4.88), 0.42, 0.52, 0.30, segs=10, rings=5)
    _ellipsoid_p(parts, GB, (3.26, 2.28, 5.20), 0.26, 0.26, 0.38, segs=10, rings=5)
    for k in range(4):
        a = _TAU * k / 4 + 0.4
        _ellipsoid_p(parts, G, (3.26 + 0.20 * math.cos(a), 2.28 + 0.20 * math.sin(a), 5.06),
                     0.11, 0.11, 0.24, segs=6, rings=4)
    # rear right (-X) holding damaru
    _arm_p(parts, S, (-2.34, -0.12, 7.44), (-4.02, 0.24, 8.96), (-4.34, 0.56, 10.52))
    _ellipsoid_p(parts, G, (-4.32, 0.62, 10.56), 0.40, 0.36, 0.30, segs=8, rings=4)
    _lathe_p(parts, G, [(0.02, 0.0), (0.34, 0.06), (0.46, 0.34), (0.14, 0.56), (0.46, 0.78),
                        (0.34, 1.06), (0.02, 1.12)], center=(-4.32, 0.66, 10.82), segs=12)
    _path_tube_p(parts, GB, [(-4.32, 0.66, 10.80), (-4.55, 0.66, 11.00), (-4.75, 0.66, 10.88)],
                 [0.05, 0.04, 0.06], segs=5)
    # rear left (+X) holding golden Trishul
    _arm_p(parts, S, (2.34, -0.12, 7.44), (4.04, 0.32, 9.10), (4.54, 0.68, 10.58))
    _ellipsoid_p(parts, S, (4.54, 0.71, 10.58), 0.44, 0.44, 0.50, segs=8, rings=4)
    _path_tube_p(parts, G, [(4.96, 0.92, 0.86), (4.80, 0.84, 4.50), (4.66, 0.75, 8.00),
                            (4.57, 0.69, 10.60), (4.55, 0.68, 14.20)],
                 [0.15, 0.15, 0.145, 0.14, 0.13], segs=8)
    _ellipsoid_p(parts, GB, (4.57, 0.69, 10.12), 0.36, 0.36, 0.20, segs=10, rings=4)
    _ellipsoid_p(parts, GB, (4.55, 0.68, 14.22), 0.30, 0.30, 0.24, segs=10, rings=4)
    _path_tube_p(parts, GB, [(4.55, 0.68, 14.20), (4.53, 0.68, 15.10), (4.50, 0.68, 15.55),
                             (4.48, 0.68, 16.05)], [0.15, 0.12, 0.08, 0.025], segs=8)
    for sgn in (-1.0, 1.0):
        _path_tube_p(parts, GB, [(4.55, 0.68, 14.32), (4.55 + sgn * 0.62, 0.68, 14.40),
                                 (4.55 + sgn * 1.02, 0.68, 14.86),
                                 (4.55 + sgn * 1.00, 0.68, 15.46),
                                 (4.55 + sgn * 0.86, 0.68, 15.78)],
                     [0.15, 0.14, 0.12, 0.075, 0.025], segs=8)
    # gold wrist bands on rear arms
    _ellipsoid_p(parts, G, (-4.24, 0.46, 10.18), 0.36, 0.34, 0.18, segs=8, rings=4)
    top = max(v[2] for vs, _fs in parts.values() for v in vs)
    return top


# ------------------------------------------------------------------ generic builder helpers (lazy bpy)

def _world_obj(name, verts, faces, mats, fidx=None, smooth=False, loc=(0.0, 0.0, 0.0)):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    if fidx is not None:
        for p, i in zip(me.polygons, fidx):
            p.material_index = i
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _build_multi_smooth(name, parts, loc=(0.0, 0.0, 0.0)):
    """One smooth-shaded multi-material mesh object from dict mat -> (verts, faces)."""
    import bpy
    import bmesh
    mats, verts, faces, fidx = [], [], [], []
    for matl, (vs, fs) in parts.items():
        if matl not in mats:
            mats.append(matl)
        mi = mats.index(matl)
        o = len(verts)
        verts.extend(vs)
        for f in fs:
            faces.append(tuple(o + i for i in f))
            fidx.append(mi)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    for p, i in zip(me.polygons, fidx):
        p.material_index = i
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _merge_batch(B, L, x, y, z, yaw_deg=0.0):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    for matl, (vs, fs) in L.parts.items():
        wvs = [(x + vx * c - vy * s, y + vx * s + vy * c, z + vz) for vx, vy, vz in vs]
        _part(B, matl, wvs, fs)


def _step_run(B, matl, pts, width, base_fn=None, extend=1.12, drop=0.6, min_h=0.22):
    """Stepped solid masonry boxes along a polyline of (x,y,z) tread tops."""
    for i in range(len(pts) - 1):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        run = math.hypot(dx, dy)
        if run < 1e-4:
            continue
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        top = max(z0, z1)
        bot = top - min_h
        if base_fn is not None:
            bot = min(bot, base_fn(mx, my) - drop)
        h = top - bot
        yaw = math.degrees(math.atan2(-dx, dy))
        B.box((mx, my, bot + h * 0.5), (width, run * extend, h), matl, yaw=yaw)


def _stair_rails(B, post_matl, rail_matl, pts, width, every=3, h=0.95, thick=0.11):
    for side in (-1.0, 1.0):
        prev = None
        for i in range(0, len(pts), max(1, every)):
            j = min(i + 1, len(pts) - 1)
            dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
            run = math.hypot(dx, dy) or 1.0
            ox, oy = -dy / run * (width * 0.5 - 0.12) * side, dx / run * (width * 0.5 - 0.12) * side
            px, py, pz = pts[i][0] + ox, pts[i][1] + oy, pts[i][2]
            B.box((px, py, pz + h * 0.5), (thick, thick, h), post_matl)
            top = (px, py, pz + h)
            if prev is not None:
                _rod(B, rail_matl, prev[0], top, 0.09)
                _rod(B, rail_matl, (prev[0][0], prev[0][1], prev[0][2] - h * 0.48),
                     (top[0], top[1], top[2] - h * 0.48), 0.07)
            prev = (top,)


def _ring_wall(B, matl, cx, cy, radius, z0, h, thick, segs=40, skip_angle=None, skip_half=0.0):
    seg_len = 2.0 * radius * math.sin(math.pi / segs)
    for k in range(segs):
        a = _TAU * (k + 0.5) / segs
        if skip_angle is not None:
            da = math.atan2(math.sin(a - skip_angle), math.cos(a - skip_angle))
            if abs(da) < skip_half:
                continue
        x = cx + radius * math.cos(a)
        y = cy + radius * math.sin(a)
        B.box((x, y, z0 + h * 0.5), (seg_len * 1.06, thick, h), matl, yaw=math.degrees(a) + 90.0)


def _ring_rail(B, post_matl, rail_matl, cx, cy, radius, z_base, height, segs=32,
               skip_angle=None, skip_half=0.0, post=0.14):
    def _in_skip(a):
        if skip_angle is None:
            return False
        da = math.atan2(math.sin(a - skip_angle), math.cos(a - skip_angle))
        return abs(da) < skip_half
    angs = [_TAU * k / segs for k in range(segs)]
    tops = []
    for i, a in enumerate(angs):
        if _in_skip(a):
            tops.append(None)
            continue
        x = cx + radius * math.cos(a)
        y = cy + radius * math.sin(a)
        B.box((x, y, z_base + height * 0.5), (post, post, height), post_matl, yaw=math.degrees(a))
        tops.append((x, y, z_base + height))
    for i in range(segs):
        j = (i + 1) % segs
        if tops[i] is None or tops[j] is None:
            continue
        mid = 0.5 * (angs[i] + angs[j]) if j != 0 else _TAU  # wrap midpoint near 2pi
        if j == 0:
            mid = 0.5 * (angs[i] + _TAU)
        if _in_skip(mid):
            continue
        _rod(B, rail_matl, tops[i], tops[j], 0.10)
        _rod(B, rail_matl, (tops[i][0], tops[i][1], tops[i][2] - height * 0.5),
             (tops[j][0], tops[j][1], tops[j][2] - height * 0.5), 0.07)


def _gable_roof(B, matl, cx, cy, z, w, d, rise, yaw=0.0, fascia=None, thick=0.13):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def W(lx, ly, lz):
        return (cx + lx * c - ly * s, cy + lx * s + ly * c, z + lz)
    hw, hd = w * 0.5, d * 0.5
    for sgn in (-1.0, 1.0):
        _quad(B, matl, W(0, -hd, rise), W(sgn * hw, -hd, 0), W(sgn * hw, hd, 0), W(0, hd, rise))
        _quad(B, matl, W(0, hd, rise - thick), W(sgn * hw, hd, -thick),
              W(sgn * hw, -hd, -thick), W(0, -hd, rise - thick))
        for sy in (-1.0, 1.0):
            _part(B, fascia or matl, [W(0, sy * hd, rise), W(sgn * hw, sy * hd, 0),
                                      W(sgn * hw, sy * hd, -thick), W(0, sy * hd, rise - thick)],
                  [(0, 1, 2, 3)])
    _rod(B, fascia or matl, W(0, -hd, rise), W(0, hd, rise), 0.24, 0.16)
    for sgn in (-1.0, 1.0):
        _rod(B, fascia or matl, W(sgn * hw, -hd, 0), W(sgn * hw, hd, 0), 0.15, 0.16)
        for sy in (-1.0, 1.0):
            _rod(B, fascia or matl, W(0, sy * hd, rise), W(sgn * hw, sy * hd, 0), 0.14, 0.12)


def _hip_roof(B, matl, cx, cy, z_eave, w, d, rise, ridge_frac=0.45, fascia=None):
    hw, hd = w * 0.5, d * 0.5
    hr = w * ridge_frac * 0.5
    zr = z_eave + rise
    _quad(B, matl, (cx - hw, cy - hd, z_eave), (cx + hw, cy - hd, z_eave),
          (cx + hr, cy, zr), (cx - hr, cy, zr))
    _quad(B, matl, (cx + hw, cy + hd, z_eave), (cx - hw, cy + hd, z_eave),
          (cx - hr, cy, zr), (cx + hr, cy, zr))
    _tri(B, matl, (cx + hw, cy - hd, z_eave), (cx + hw, cy + hd, z_eave), (cx + hr, cy, zr))
    _tri(B, matl, (cx - hw, cy + hd, z_eave), (cx - hw, cy - hd, z_eave), (cx - hr, cy, zr))
    fs = fascia or matl
    B.box((cx, cy - hd, z_eave - 0.05), (w + 0.10, 0.17, 0.19), fs)
    B.box((cx, cy + hd, z_eave - 0.05), (w + 0.10, 0.17, 0.19), fs)
    B.box((cx - hw, cy, z_eave - 0.05), (0.17, d + 0.10, 0.19), fs)
    B.box((cx + hw, cy, z_eave - 0.05), (0.17, d + 0.10, 0.19), fs)
    B.box((cx, cy, zr - 0.05), (hr * 2.0 + 0.34, 0.26, 0.24), fs)


def _hip_band(B, matl, cx, cy, z0, w0, d0, z1, w1, d1, fascia=None):
    """Truncated hip roof band (pagoda skirt roof) between two vertical levels."""
    hw0, hd0, hw1, hd1 = w0 * 0.5, d0 * 0.5, w1 * 0.5, d1 * 0.5
    _quad(B, matl, (cx - hw0, cy - hd0, z0), (cx + hw0, cy - hd0, z0),
          (cx + hw1, cy - hd1, z1), (cx - hw1, cy - hd1, z1))
    _quad(B, matl, (cx + hw0, cy + hd0, z0), (cx - hw0, cy + hd0, z0),
          (cx - hw1, cy + hd1, z1), (cx + hw1, cy + hd1, z1))
    _quad(B, matl, (cx + hw0, cy - hd0, z0), (cx + hw0, cy + hd0, z0),
          (cx + hw1, cy + hd1, z1), (cx + hw1, cy - hd1, z1))
    _quad(B, matl, (cx - hw0, cy + hd0, z0), (cx - hw0, cy - hd0, z0),
          (cx - hw1, cy - hd1, z1), (cx - hw1, cy + hd1, z1))
    fs = fascia or matl
    for sy in (-1.0, 1.0):
        B.box((cx, cy + sy * hd0, z0 - 0.04), (w0 + 0.08, 0.18, 0.18), fs)
    for sx in (-1.0, 1.0):
        B.box((cx + sx * hw0, cy, z0 - 0.04), (0.18, d0 + 0.08, 0.18), fs)


def _prayer_garland_template(name, L, sag, colors, n_flags=10, D=None, drop=0.0, centered=True):
    """Sagging prayer-flag string built along local X with flags hanging down."""
    from sets import Batch
    B = Batch("_garland")
    n_seg = 10
    x0 = -L * 0.5 if centered else 0.0
    pts = []
    for i in range(n_seg + 1):
        t = i / n_seg
        pts.append((x0 + L * t, 0.0, -drop * t - sag * math.sin(math.pi * t)))
    for i in range(n_seg):
        _rod(B, D["rope"], pts[i], pts[i + 1], 0.045)
    for j in range(n_flags):
        t = (j + 0.5) / n_flags
        x = x0 + L * t
        z = -drop * t - sag * math.sin(math.pi * t) - 0.03
        m = colors[j % len(colors)]
        w2, h = 0.17, 0.40
        _part(B, m, [(x - w2, -0.02, z), (x + w2, 0.02, z),
                     (x + w2 + 0.03, 0.03, z - h), (x - w2 + 0.03, -0.01, z - h)],
              [(0, 1, 2, 3)])
    return _batch_to_template(name, B)


def _batch_multi_object(name, B):
    """One mesh object with multi-material faces from a Batch (single animated rigid body)."""
    mats, faces, fidx = [], [], []
    verts = []
    for matl, (vs, fs) in B.parts.items():
        if matl not in mats:
            mats.append(matl)
        mi = mats.index(matl)
        o = len(verts)
        verts.extend(vs)
        for f in fs:
            faces.append(tuple(o + i for i in f))
            fidx.append(mi)
    return _world_obj(name, verts, faces, mats, fidx=fidx, smooth=False)


def _windsock_template(D):
    from sets import Batch
    B = Batch("_windsock")
    n = 5
    x0, x1 = 0.0, 2.9
    r0, r1 = 0.46, 0.13
    segs = 9
    for k in range(n):
        xa = x0 + (x1 - x0) * k / n
        xb = x0 + (x1 - x0) * (k + 1) / n
        ra = r0 + (r1 - r0) * k / n
        rb = r0 + (r1 - r0) * (k + 1) / n
        matl = D["sock_orange"] if k % 2 == 0 else D["sock_white"]
        for i in range(segs):
            a0, a1 = _TAU * i / segs, _TAU * (i + 1) / segs
            _quad(B, matl, (xa, ra * math.cos(a0), ra * math.sin(a0)),
                  (xa, ra * math.cos(a1), ra * math.sin(a1)),
                  (xb, rb * math.cos(a1), rb * math.sin(a1)),
                  (xb, rb * math.cos(a0), rb * math.sin(a0)))
    B.box((0.0, 0.0, 0.0), (0.18, 0.18, 0.18), D["brass"])
    return _batch_to_template("valley_windsock_cone", B)


def _flag_colors(D):
    return (D["flag_red"], D["flag_blue"], D["flag_white"], D["flag_green"], D["flag_yellow"], D["flag_orange"])


def _boat_template(D):
    from sets import Batch
    B = Batch("_boat")
    cols = D["timber"]
    # hull cross-sections along local Y (bow +Y)
    secs = ((-2.05, 0.34), (-1.35, 0.60), (-0.35, 0.68), (0.65, 0.58), (1.45, 0.34), (2.10, 0.06))
    z_bot, z_top = -0.28, 0.36
    for i in range(len(secs) - 1):
        y0, w0 = secs[i]
        y1, w1 = secs[i + 1]
        _quad(B, cols, (-w0, y0, z_top), (w0, y0, z_top), (w1, y1, z_top), (-w1, y1, z_top))
        _quad(B, cols, (-w0, y0, z_bot), (-w0, y0, z_top), (-w1, y1, z_top), (-w1, y1, z_bot))
        _quad(B, cols, (w0, y0, z_top), (w0, y0, z_bot), (w1, y1, z_bot), (w1, y1, z_top))
        _quad(B, cols, (-w0, y0, z_bot), (w0, y0, z_bot), (w1, y1, z_bot), (-w1, y1, z_bot))
    # ribs / gunwales
    for sgn in (-1.0, 1.0):
        _rod(B, D["timber_dark"], (sgn * 0.68, -0.35, z_top), (sgn * 0.34, -2.05, z_top), 0.09, 0.12)
        _rod(B, D["timber_dark"], (sgn * 0.68, -0.35, z_top), (sgn * 0.58, 0.65, z_top), 0.09, 0.12)
        _rod(B, D["timber_dark"], (sgn * 0.58, 0.65, z_top), (sgn * 0.06, 2.10, z_top), 0.08, 0.11)
    for y in (-1.35, 0.15, 1.35):
        w = 0.60 if y < 1 else 0.40
        B.box((0.0, y, 0.18), (w * 1.8, 0.30, 0.08), D["timber_dark"])
    # floor boards + oars
    B.box((0.0, -0.2, -0.10), (1.0, 3.0, 0.07), D["timber_dark"])
    _rod(B, D["timber"], (0.25, -1.6, 0.42), (0.95, 2.2, 0.42), 0.06)
    _rod(B, D["timber"], (-0.45, -1.4, 0.42), (-1.5, 1.4, 0.42), 0.055)
    _ellipsoid_p_raw(B, D["timber_dark"], (0.95, 2.28, 0.42), 0.14, 0.30, 0.05)
    return _batch_to_template("valley_w_boat", B)


def _ellipsoid_p_raw(B, matl, c, rx, ry, rz):
    parts = {}
    _ellipsoid_p(parts, matl, c, rx, ry, rz, segs=7, rings=4)
    for m, (vs, fs) in parts.items():
        _part(B, m, vs, fs)


# ------------------------------------------------------------------ small site buildings (local-space batches)

def _tea_stall_parts(D, w=4.8, d=3.4, wall_h=2.30, rise=1.15):
    """Hillside Nepali tea stall in local space (front = -Y, origin at pad top z)."""
    from sets import Batch
    L = Batch("_tea")
    wall = D["wall_wood"]
    dark = D["timber_dark"]
    # tall retaining terrace platform biting into the steep hillside (covers front benches)
    L.box((0.0, -0.8, -4.0), (w + 1.0, d + 2.7, 8.0), D["stone_dark"])
    L.box((0.0, -0.8, 0.03), (w + 1.3, d + 3.0, 0.06), D["stone"])
    L.box((0.0, 0.0, 0.18), (w + 0.55, d + 0.55, 0.36), D["stone"])
    z0 = 0.36
    # timber frame posts
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            L.box((sx * (w * 0.5 - 0.16), sy * (d * 0.5 - 0.16), z0 + wall_h * 0.5),
                  (0.24, 0.24, wall_h), dark)
    # plank back + side walls
    L.box((0.0, d * 0.5 - 0.10, z0 + wall_h * 0.5), (w - 0.24, 0.16, wall_h), wall)
    for sx in (-1.0, 1.0):
        L.box((sx * (w * 0.5 - 0.10), 0.08, z0 + wall_h * 0.5), (0.16, d - 0.42, wall_h), wall)
    # front counter + serving opening + shelf
    L.box((0.0, -d * 0.5 + 0.16, z0 + 0.50), (w - 0.42, 0.42, 1.00), wall)
    L.box((0.0, -d * 0.5 + 0.10, z0 + 1.03), (w - 0.22, 0.62, 0.10), dark)
    L.box((0.0, d * 0.5 - 0.26, z0 + 1.62), (w - 0.8, 0.10, 0.62), D["win_dark"])
    L.box((0.0, d * 0.5 - 0.34, z0 + 1.25), (w - 1.2, 0.10, 0.12), dark)
    # brass kettle + cups on counter
    L.box((-0.72, -d * 0.5 + 0.14, z0 + 1.36), (0.30, 0.26, 0.26), D["brass"])
    for i in range(4):
        L.box((0.35 + i * 0.22, -d * 0.5 + 0.15, z0 + 1.14), (0.09, 0.09, 0.12), D["lightstone"])
    # warm interior strip + signboard
    L.box((0.0, 0.0, z0 + wall_h - 0.16), (w - 1.3, 0.10, 0.20), D["lamp"])
    L.box((0.0, -d * 0.5 - 0.02, z0 + wall_h + 0.24), (w * 0.52, 0.10, 0.46), D["cream"])
    L.box((0.0, -d * 0.5 - 0.05, z0 + wall_h + 0.26), (w * 0.30, 0.05, 0.16), D["flag_red"])
    # gable roof with wide tin eaves
    z_wall = z0 + wall_h
    rw, rd = w + 1.55, d + 1.25
    _gable_roof(L, D["tin"], 0.0, 0.0, z_wall, rw, rd, rise, fascia=dark)
    # gable end triangles (front/back) under roof
    for sy in (-1.0, 1.0):
        y = sy * (d * 0.5 - 0.02)
        pts = [(-w * 0.5 + 0.15, y, z_wall), (w * 0.5 - 0.15, y, z_wall), (0.0, y, z_wall + rise * 0.92)]
        _tri(L, wall, pts[0], pts[1], pts[2]) if sy < 0 else _tri(L, wall, pts[1], pts[0], pts[2])
    # stove pipe chimney
    L.box((w * 0.5 - 0.95, d * 0.5 - 0.75, z_wall + rise * 0.55 + 0.55),
          (0.22, 0.22, 1.5), D["metal_dark"])
    # benches + table out front (on the terrace platform at z=0)
    for sx in (-1.25, 1.25):
        L.box((sx, -d * 0.5 - 1.05, 0.78), (1.45, 0.36, 0.10), D["timber"])
        for bx in (-0.55, 0.55):
            L.box((sx + bx, -d * 0.5 - 1.05, 0.37), (0.14, 0.30, 0.73), dark)
    L.box((0.0, -d * 0.5 - 1.5, 0.74), (0.62, 0.62, 0.07), D["timber"])
    L.box((0.0, -d * 0.5 - 1.5, 0.355), (0.10, 0.10, 0.71), dark)
    return L


def _monastery_parts(D, w=12.5, d=7.8):
    """White-plaster Japanese/Buddhist monastery with crimson tiered hip roofs (front = -Y)."""
    from sets import Batch
    L = Batch("_monastery")
    white = D["white"]
    cream = D["cream"]
    red = D["roof_red"]
    wood = D["timber"]
    dark = D["timber_dark"]
    gold = D["gold"]
    # stone podium (covers the veranda) with deep retaining foundation + front steps
    L.box((0.0, -0.3, -0.75), (w + 2.6, d + 4.4, 3.30), D["stone"])
    L.box((0.0, -0.3, 0.94), (w + 2.8, d + 4.6, 0.10), D["plinth"])
    for i in range(4):
        y = -(d * 0.5 + 2.70) - i * 0.36
        h = 0.86 - i * 0.21
        L.box((0.0, y, h * 0.5), (4.2, 0.42, h), D["plinth"])
    # main plaster hall
    z0 = 0.99
    bh = 3.30
    L.box((0.0, 0.15, z0 + bh * 0.5), (w, d, bh), white)
    L.box((0.0, 0.15, z0 + 0.14), (w + 0.16, d + 0.16, 0.28), D["stone_dark"])
    L.box((0.0, 0.15, z0 + bh - 0.16), (w + 0.30, d + 0.30, 0.30), wood)
    # timber post-and-beam grid on walls
    for x in (-w * 0.5, -w * 0.25, 0.0, w * 0.25, w * 0.5):
        L.box((x, -d * 0.5 + 0.14, z0 + bh * 0.5), (0.26, 0.22, bh), wood)
        L.box((x, d * 0.5 + 0.16, z0 + bh * 0.5), (0.26, 0.22, bh), wood)
    # dark lattice windows on sides and front
    win = D["win_dark"]
    for sx in (-1.0, 1.0):
        for y in (-2.2, -0.4, 1.4, 3.0):
            L.box((sx * (w * 0.5 + 0.02), y, z0 + 1.95), (0.10, 1.35, 1.35), win)
            L.box((sx * (w * 0.5 + 0.06), y, z0 + 1.95), (0.06, 0.09, 1.40), dark)
            L.box((sx * (w * 0.5 + 0.06), y, z0 + 1.95), (0.06, 1.40, 0.09), dark)
    for x in (-4.1, -1.45, 1.45, 4.1):
        L.box((x, -d * 0.5 + 0.04, z0 + 1.95), (1.25, 0.10, 1.30), win)
        L.box((x, -d * 0.5 - 0.01, z0 + 1.95), (0.09, 0.06, 1.34), dark)
        L.box((x, -d * 0.5 - 0.01, z0 + 1.95), (1.32, 0.06, 0.09), dark)
    L.box((0.0, -d * 0.5 + 0.02, z0 + 1.55), (1.9, 0.14, 2.55), dark)
    L.box((0.0, -d * 0.5 - 0.06, z0 + 1.55), (1.45, 0.08, 2.25), D["timber"])
    for sx in (-1.7, 1.7):
        L.box((sx, -d * 0.5 - 0.02, z0 + 1.55), (0.22, 0.18, 2.6), red)
    # front veranda: floor, red columns, beams, hanging lanterns
    vy = -(d * 0.5 + 1.1)
    L.box((0.0, vy, z0 + 0.03), (w - 1.0, 2.2, 0.14), wood)
    for x in (-w * 0.5 + 0.8, -w * 0.25, 0.0, w * 0.25, w * 0.5 - 0.8):
        L.box((x, vy - 0.72, z0 + 1.72), (0.26, 0.26, 3.44), red)
        L.box((x, vy - 0.72, z0 + 3.52), (0.36, 0.36, 0.18), gold)
    L.box((0.0, vy - 0.72, z0 + 3.30), (w - 0.9, 0.26, 0.32), wood)
    for x in (-3.0, -1.2, 1.2, 3.0):
        L.box((x, vy - 0.2, z0 + 2.96), (0.34, 0.34, 0.48), D["lamp"])
        L.box((x, vy - 0.2, z0 + 3.26), (0.42, 0.42, 0.10), dark)
    # lower skirt roof (pagoda band)
    z_eave = z0 + bh + 0.05
    _hip_band(L, red, 0.0, 0.1, z_eave, w + 4.2, d + 4.4, z_eave + 1.55, w * 0.72, d * 0.72 / 1.0,
              fascia=dark)
    # upper clerestory + upper hip roof
    z_up = z_eave + 1.42
    L.box((0.0, 0.1, z_up + 0.72), (w * 0.60, d * 0.56, 1.45), white)
    L.box((0.0, 0.1, z_up + 1.40), (w * 0.64, d * 0.60, 0.20), wood)
    for x in (-2.8, 0.0, 2.8):
        L.box((x, 0.1 - d * 0.28 - 0.01, z_up + 0.82), (1.15, 0.08, 0.82), win)
    for sx in (-1.0, 1.0):
        L.box((sx * (w * 0.30 + 0.01), 0.1, z_up + 0.82), (0.08, 2.4, 0.82), win)
    z_up_eave = z_up + 1.52
    _hip_roof(L, red, 0.0, 0.1, z_up_eave, w * 0.95, d * 0.90, 1.95, ridge_frac=0.42, fascia=dark)
    z_ridge = z_up_eave + 1.95
    for sx in (-1.0, 1.0):
        L.box((sx * (w * 0.45 * 0.42), 0.1, z_ridge + 0.18), (0.34, 0.90, 0.46), gold)
    L.cone((0.0, 0.1, z_ridge - 0.02), 0.38, 0.10, 0.95, gold, sides=10)
    _ellipsoid_p_raw(L, gold, (0.0, 0.1, z_ridge + 1.05), 0.16, 0.16, 0.30)
    # low perimeter wall with gate gap (front)
    for sx in (-1.0, 1.0):
        L.box((sx * (w * 0.5 + 2.0), 0.6, 0.52), (0.42, d + 5.0, 1.04), D["stone"])
        L.box((sx * (w * 0.5 + 2.0), 0.6, 1.10), (0.56, d + 5.15, 0.12), D["plinth"])
    for sx in (-1.0, 1.0):
        x0 = sx * 2.8
        x1 = sx * (w * 0.5 + 2.0)
        L.box(((x0 + x1) * 0.5, -(d * 0.5 + 2.35), 0.52), (abs(x1 - x0) + 0.2, 0.42, 1.04), D["stone"])
        L.box(((x0 + x1) * 0.5, -(d * 0.5 + 2.35), 1.10), (abs(x1 - x0) + 0.35, 0.56, 0.12), D["plinth"])
    # back courtyard wall closing the perimeter
    L.box((0.0, d * 0.5 + 3.10, 0.52), (w + 4.42, 0.42, 1.04), D["stone"])
    L.box((0.0, d * 0.5 + 3.10, 1.10), (w + 4.57, 0.56, 0.12), D["plinth"])
    return L


def _shrine_parts(D):
    """Small white-and-gold Shiva shrine (front = -Y, origin at ground)."""
    from sets import Batch
    L = Batch("_shrine")
    white = D["white"]
    gold = D["gold"]
    gb = D["gold_bright"]
    stone = D["stone"]
    L.box((0.0, 0.0, 0.16), (5.8, 5.0, 0.32), stone)
    L.box((0.0, 0.0, 0.46), (5.0, 4.2, 0.28), D["plinth"])
    for i in range(3):
        L.box((0.0, -2.95 - i * 0.34, 0.16 - i * 0.05), (2.8, 0.40, 0.34 - i * 0.10), D["plinth"])
    z0 = 0.60
    L.box((0.0, 0.0, z0 + 1.45), (3.7, 3.1, 2.9), white)
    L.box((0.0, 0.0, z0 + 0.14), (3.95, 3.35, 0.28), stone)
    L.box((0.0, 0.0, z0 + 2.80), (4.15, 3.55, 0.26), gold)
    L.box((0.0, -1.57, z0 + 1.35), (1.15, 0.12, 2.05), D["timber_dark"])
    L.box((0.0, -1.63, z0 + 1.35), (0.82, 0.08, 1.72), gold)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            L.box((sx * 1.65, sy * 1.35, z0 + 1.45), (0.34, 0.34, 2.9), white)
            L.box((sx * 1.65, sy * 1.35, z0 + 2.92), (0.46, 0.46, 0.16), gold)
    for x in (-1.25, 1.25):
        L.box((x, -1.6, z0 + 1.72), (0.28, 0.10, 1.10), D["win_dark"])
        L.box((x, -1.66, z0 + 1.72), (0.07, 0.06, 1.18), gb)
    L.box((0.0, -1.64, z0 + 2.40), (0.55, 0.10, 0.55), gb)
    # gilded tiered roof
    _hip_roof(L, D["roof_gold"], 0.0, 0.0, z0 + 2.95, 5.6, 4.8, 1.35, ridge_frac=0.34, fascia=gold)
    zt = z0 + 2.95 + 1.35
    L.box((0.0, 0.0, zt + 0.16), (1.4, 0.34, 0.34), gb)
    L.cone((0.0, 0.0, zt + 0.22), 0.16, 0.05, 0.75, gb, sides=8)
    _ellipsoid_p_raw(L, gb, (0.0, 0.0, zt + 1.02), 0.16, 0.16, 0.18)
    # trident finial
    z_tri = zt + 0.96
    L.cone((0.0, 0.0, z_tri), 0.075, 0.035, 1.25, gb, sides=6)
    for sx in (-1.0, 0.0, 1.0):
        if sx == 0.0:
            L.cone((0.0, 0.0, z_tri + 1.05), 0.11, 0.0, 0.52, gb, sides=6)
        else:
            L.box((sx * 0.34, 0.0, z_tri + 0.98), (0.11, 0.11, 1.35), gb)
            L.cone((sx * 0.34, 0.0, z_tri + 1.50), 0.11, 0.0, 0.40, gb, sides=6)
    L.box((0.0, 0.0, z_tri + 0.52), (0.86, 0.09, 0.10), gb)
    # brass lamps on plinth corners
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            L.box((sx * 2.25, sy * 1.8, z0 + 0.22), (0.22, 0.22, 0.44), D["brass"])
            L.box((sx * 2.25, sy * 1.8, z0 + 0.50), (0.30, 0.30, 0.12), D["lamp"])
    return L


# ------------------------------------------------------------------ site builders

def _tree_templates(P):
    import pokhara_props
    from sets import Batch
    out = []
    for kind, seed in TREE_TEMPLATES:
        L = Batch("_tree")
        if kind == "pine":
            pokhara_props.pine_tree(L, P, 0.0, 0.0, 0.0, scale=1.0, seed=seed)
        else:
            pokhara_props.broadleaf_tree(L, P, 0.0, 0.0, 0.0, scale=1.0, seed=seed)
        out.append(_batch_to_template("valley_w_tree_%s_%d" % (kind, seed), L))
    return out


def _lantern_template(P):
    import pokhara_props
    from sets import Batch
    L = Batch("_lamp")
    pokhara_props.lantern_bollard(L, P, 0.0, 0.0, 0.0, 0.0, seed=0)
    return _batch_to_template("valley_w_lantern", L)


def _place_trees(places, C, prefix):
    trees = C["trees"]
    for i, (x, y, z, variant, sc, yaw) in enumerate(places):
        tpl = trees[variant % len(trees)]
        _place(tpl, x, y, z, yaw=yaw, scale=sc, name="valley_tree_%s_%03d" % (prefix, i))


def _add_gliders(C):
    import lifelib
    import pokhara_props
    from sets import Batch
    P = C["P"]
    for gi, g in enumerate(GLIDERS):
        L = Batch("_glider")
        pokhara_props.paraglider_v2(L, P, 0.0, 0.0, 0.0, yaw=0.0, colors=g["colors"], seed=gi * 7 + 3)
        ob = _batch_multi_object("valley_glider_%d" % gi, L)
        lifelib.register(ob, "cruise", points=g["points"], speed=g["speed"], closed=True,
                         loop=True, face=True, yaw_offset=180.0, phase=g["phase"], seed=gi)


def _build_peninsulas(M, C):
    import lifelib
    from sets import Batch
    D, P = C["D"], C["P"]
    B = Batch("valley_peninsulas")
    rng = random.Random(77)
    for nm in ("peace", "pumdikot"):
        data = peninsula_mesh(nm)
        _world_obj("valley_pen_%s_sand" % nm, data["sand"][0], data["sand"][1],
                   [D["sand"]], smooth=True)
        _world_obj("valley_pen_%s_grass" % nm, data["grass"][0], data["grass"][1],
                   [D["hill"]], smooth=True)
        cx, cy = PENINSULAS[nm]["cx"], PENINSULAS[nm]["cy"]
        bx0, by0, bx1, by1 = L.LANDMARK_BOUNDS["peace_pagoda" if nm == "peace" else nm]

        def inside(x, y, pad=1.5):
            return bx0 + pad <= x <= bx1 - pad and by0 + pad <= y <= by1 - pad

        rim = data["rim"]
        for i in range(len(rim)):
            if rng.random() < 0.80:
                x, y, _z = rim[i]
                ax = cx + (x - cx) * 0.94 + rng.uniform(-0.55, 0.55)
                ay = cy + (y - cy) * 0.94 + rng.uniform(-0.55, 0.55)
                s = rng.uniform(0.55, 1.05)
                matl = D["rock"] if rng.random() < 0.65 else D["shingle"]
                if inside(ax, ay):
                    B.box((ax, ay, rng.uniform(-0.06, 0.16)), (s * 1.8, s * 1.25, s * 0.95),
                          matl, yaw=rng.uniform(0.0, 180.0))
        edge = data["edge"]
        for i in range(0, len(edge), 2):
            if rng.random() < 0.6:
                x, y, _z = edge[i]
                ax = cx + (x - cx) * 0.965 + rng.uniform(-0.6, 0.6)
                ay = cy + (y - cy) * 0.965 + rng.uniform(-0.6, 0.6)
                s = rng.uniform(0.35, 0.78)
                matl = D["rock"] if rng.random() < 0.5 else D["shingle"]
                if inside(ax, ay):
                    B.box((ax, ay, 0.13), (s * 1.7, s * 1.15, 0.34), matl, yaw=rng.uniform(0.0, 180.0))
    # --- Peace Pagoda east landing: timber jetty + moored boat
    ly = PEACE_LANDING[1]
    jx = -469.35
    B.box((jx, ly, 0.19), (8.9, 3.0, 0.14), D["timber"])
    for x in (-472.3, -470.2, -468.1, -466.0, -465.1):
        for sy in (-1.0, 1.0):
            B.box((x, ly + sy * 1.33, -0.24), (0.24, 0.24, 1.30), D["timber_dark"])
    for i in range(9):
        B.box((jx - 3.75 + i * 0.94, ly, 0.275), (0.10, 2.95, 0.04), D["timber_dark"])
    B.box((-473.95, ly, 0.13), (0.85, 2.8, 0.24), D["plinth"])
    for sy in (-1.55, 1.55):
        B.box((-465.05, ly + sy, 0.50), (0.22, 0.22, 1.0), D["timber_dark"])
        _ellipsoid_p_raw(B, D["brass"], (-465.05, ly + sy, 1.03), 0.14, 0.14, 0.09)
    # steps from jetty up to grass edge
    for i in range(3):
        B.box((-474.9 - i * 0.55, ly, 0.085 - i * 0.005), (0.62, 2.6, 0.16), D["stone"])
    boat = _place(C["boat"], PEACE_BOAT[0], PEACE_BOAT[1], 0.03, yaw=14.0, name="valley_boat_peace")
    lifelib.register(boat, "bob", amp_z=0.05, amp_roll=3.0, amp_pitch=1.8, freq=0.42, seed=71)
    # --- Pumdikot east landing platform
    lx, ly2 = PUMDIKOT_LANDING
    B.box((lx, ly2, -0.02), (4.8, 3.8, 0.24), D["stone"])
    B.box((lx, ly2, 0.085), (4.4, 3.4, 0.06), D["plinth"])
    for sy in (-1.75, 1.75):
        B.box((lx - 2.1, ly2 + sy, 0.55), (0.24, 0.24, 1.0), D["timber_dark"])
    B.box((lx + 0.6, ly2 - 1.35, 0.47), (2.1, 0.36, 0.10), D["timber"])
    B.build()


def _build_sarangkot(M, C):
    import lifelib
    from sets import Batch
    D, P = C["D"], C["P"]
    cx, cy = HILLS["sarangkot"]["cx"], HILLS["sarangkot"]["cy"]
    vs, fs = hill_mesh("sarangkot")
    _world_obj("valley_hill_sarangkot", vs, fs, [D["hill"]], smooth=True)
    B = Batch("valley_sarangkot")

    # --- terraced summit viewing deck (lower stone terrace + upper timber deck)
    B.cone((cx, cy, 63.2), 10.05, 9.62, 3.0, D["stone_dark"], sides=32)
    B.cone((cx, cy, 66.2), 9.62, 9.44, 0.98, D["stone"], sides=32)
    B.cone((cx, cy, 67.18), 9.45, 9.40, 0.12, D["plinth"], sides=32)
    B.cone((cx, cy, 65.4), 8.10, 7.84, 2.75, D["stone"], sides=32)
    B.cone((cx, cy, 68.15), 7.88, 7.80, 0.15, D["timber"], sides=32)
    for i in range(4):
        r = 7.96 + i * 0.38
        top = SARANGKOT_DECK_Z - (i + 1) * 0.25
        B.box((cx, cy - r, (top + 67.18) * 0.5), (2.6, 0.44, top - 67.18), D["stone"])
    _ring_rail(B, D["timber_dark"], D["brass"], cx, cy, 7.50, SARANGKOT_DECK_Z, 1.02,
               segs=26, skip_angle=-math.pi * 0.5, skip_half=0.19)
    _ring_rail(B, D["timber_dark"], D["brass"], cx, cy, 9.14, SARANGKOT_LOW_Z, 0.92,
               segs=28, skip_angle=-math.pi * 0.5, skip_half=0.30)

    # --- 2-story observation tower with cantilevered hip roof (roof ~79.0)
    tx, ty = SARANGKOT_TOWER
    dz = SARANGKOT_DECK_Z
    B.box((tx, ty, dz + 0.18), (4.9, 4.9, 0.36), D["stone"])
    B.box((tx, ty, dz + 0.42), (4.5, 4.5, 0.14), D["plinth"])
    z1 = dz + 0.49
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            B.box((tx + sx * 1.95, ty + sy * 1.95, z1 + 0.75), (0.72, 0.72, 1.5), D["stone"])
            B.box((tx + sx * 1.78, ty + sy * 1.78, z1 + 1.9), (0.28, 0.28, 2.4), D["timber_dark"])
    for side in range(4):
        ang = side * math.pi * 0.5
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux  # wall tangent
        wx, wy = tx + ux * 2.02, ty + uy * 2.02
        B.box((wx, wy, z1 + 1.50), (3.5, 0.24, 3.00), D["wall_wood"], yaw=math.degrees(ang) + 90.0)
        B.box((wx + ux * 0.13, wy + uy * 0.13, z1 + 1.78), (2.55, 0.10, 1.35), D["win_dark"],
              yaw=math.degrees(ang) + 90.0)
        B.box((wx + ux * 0.16, wy + uy * 0.16, z1 + 2.62), (3.2, 0.14, 0.20), D["timber_dark"],
              yaw=math.degrees(ang) + 90.0)
        B.box((wx + ux * 0.30, wy + uy * 0.30, z1 + 1.78), (0.10, 0.10, 1.35), D["timber"],
              yaw=math.degrees(ang) + 90.0)
    B.box((tx, ty, z1 + 3.12), (4.55, 4.55, 0.26), D["timber_dark"])
    z2 = z1 + 3.25
    # second-floor balcony railing
    for side in range(4):
        ang = side * math.pi * 0.5
        n = 4
        for k in range(n):
            a = ang + (k + 0.5) * (math.pi * 0.5) / n
            bx = tx + 2.16 * math.cos(a)
            by = ty + 2.16 * math.sin(a)
            B.box((bx, by, z2 + 0.5), (0.13, 0.13, 1.0), D["timber_dark"], yaw=math.degrees(a))
        for r in (0.58, 1.0):
            p0 = (tx + 2.16 * math.cos(ang), ty + 2.16 * math.sin(ang), z2 + r)
            p1 = (tx + 2.16 * math.cos(ang + math.pi * 0.5), ty + 2.16 * math.sin(ang + math.pi * 0.5), z2 + r)
            _rod(B, D["brass"], p0, p1, 0.09)
    # upper room walls + windows + top plate
    h2 = 2.85
    B.box((tx, ty, z2 + h2 * 0.5), (3.62, 3.62, h2), D["wall_wood"])
    for side in range(4):
        ang = side * math.pi * 0.5
        ux, uy = math.cos(ang), math.sin(ang)
        wx, wy = tx + ux * 1.83, ty + uy * 1.83
        yaw = math.degrees(ang) + 90.0
        B.box((wx + ux * 0.04, wy + uy * 0.04, z2 + 1.55), (2.55, 0.09, 1.35), D["win_dark"], yaw=yaw)
        B.box((wx + ux * 0.07, wy + uy * 0.07, z2 + 1.55), (0.09, 0.10, 1.40), D["timber"], yaw=yaw)
        B.box((wx + ux * 0.07, wy + uy * 0.07, z2 + 2.20), (2.65, 0.12, 0.14), D["timber"], yaw=yaw)
        B.box((tx + math.cos(ang + math.pi * 0.25) * 2.48, ty + math.sin(ang + math.pi * 0.25) * 2.48,
               z2 + h2 * 0.5), (0.22, 0.22, h2), D["timber_dark"])
    B.box((tx, ty, z2 + h2 + 0.16), (4.05, 4.05, 0.30), D["timber_dark"])
    z_eave = z2 + h2 + 0.30
    _hip_roof(B, D["roof_slate"], tx, ty, z_eave, 6.0, 6.0, 2.82, ridge_frac=0.30, fascia=D["timber_dark"])
    z_apex = z_eave + 2.82
    B.cone((tx, ty, z_apex - 0.10), 0.30, 0.08, 0.60, D["brass"], sides=10)
    _ellipsoid_p_raw(B, D["gold"], (tx, ty, z_apex + 0.54), 0.17, 0.17, 0.20)
    B.cone((tx, ty, z_apex + 0.70), 0.07, 0.012, 0.22, D["gold_bright"], sides=6)
    # warm lanterns inside both levels
    B.box((tx, ty, z1 + 2.62), (0.62, 0.62, 0.16), D["lamp"])
    B.box((tx, ty, z2 + 2.56), (0.52, 0.52, 0.14), D["lamp"])
    # flag on tower roof? no; deck binoculars
    for ang_deg in (-62.0, -90.0, -118.0):
        a = math.radians(ang_deg)
        bx = cx + 6.72 * math.cos(a)
        by = cy + 6.72 * math.sin(a)
        B.box((bx, by, SARANGKOT_DECK_Z + 0.54), (0.16, 0.16, 1.08), D["timber_dark"])
        B.box((bx, by, SARANGKOT_DECK_Z + 1.12), (0.34, 0.34, 0.08), D["brass"])
        B.box((bx, by, SARANGKOT_DECK_Z + 1.32), (0.52, 0.22, 0.26), D["brass"])
        for sx in (-0.13, 0.13):
            _rod(B, D["brass"], (bx + sx, by - 0.12, SARANGKOT_DECK_Z + 1.32),
                 (bx + sx, by - 0.46, SARANGKOT_DECK_Z + 1.32), 0.13)
        _ellipsoid_p_raw(B, D["win_dark"], (bx - 0.13, by - 0.48, SARANGKOT_DECK_Z + 1.32), 0.06, 0.03, 0.06)
        _ellipsoid_p_raw(B, D["win_dark"], (bx + 0.13, by - 0.48, SARANGKOT_DECK_Z + 1.32), 0.06, 0.03, 0.06)
        B.box((bx, by + 0.16, SARANGKOT_DECK_Z + 1.05), (0.24, 0.14, 0.20), D["brass"])

    # --- hillside tea stalls (2) on cut-and-fill pads
    for (sx, sy, syaw) in SARANGKOT_TEA:
        zsamp = [hill_z("sarangkot", sx + 4.4 * math.cos(_TAU * k / 16.0),
                        sy + 4.4 * math.sin(_TAU * k / 16.0)) for k in range(16)]
        pad_z = max(zsamp + [hill_z("sarangkot", sx, sy)]) + 0.12
        L = _tea_stall_parts(D)
        _merge_batch(B, L, sx, sy, pad_z, syaw)

    # --- curved zig-zag stone stair trail down south slope + connector from deck
    trail = sarangkot_trail(140)
    _step_run(B, D["stone"], trail, 2.5, base_fn=lambda x, y: hill_z("sarangkot", x, y),
              extend=1.24, drop=0.55)
    top = (cx, cy - 9.42, SARANGKOT_LOW_Z)
    foot = trail[0]
    conn = []
    for i in range(13):
        t = i / 12.0
        conn.append((top[0] + (foot[0] - top[0]) * t, top[1] + (foot[1] - top[1]) * t,
                     top[2] + (foot[2] - top[2]) * t))
    _step_run(B, D["stone_dark"], conn, 2.6, base_fn=lambda x, y: hill_z("sarangkot", x, y),
              extend=1.10, drop=0.5)
    _stair_rails(B, D["timber_dark"], D["brass"], conn, 2.6, every=3, h=0.9)

    # --- prayer-flag pole on upper deck + 4 swaying garlands
    px, py = SARANGKOT_FLAG_POLE
    B.box((px, py, SARANGKOT_DECK_Z + 0.12), (0.9, 0.9, 0.24), D["stone"])
    B.cone((px, py, SARANGKOT_DECK_Z), 0.22, 0.11, 7.7, D["timber_dark"], sides=10)
    B.cone((px, py, SARANGKOT_DECK_Z + 2.6), 0.17, 0.15, 0.22, D["brass"], sides=10)
    B.cone((px, py, SARANGKOT_DECK_Z + 5.1), 0.15, 0.12, 0.22, D["brass"], sides=10)
    _ellipsoid_p_raw(B, D["gold_bright"], (px, py, SARANGKOT_DECK_Z + 7.82), 0.16, 0.16, 0.22)
    z_pole_top = SARANGKOT_DECK_Z + 7.70
    colors = C["colors"]
    peg_r = 3.0
    drop = 6.65
    sag = 0.5
    gar_t = _prayer_garland_template("valley_w_garland_sarangkot", peg_r, sag, colors, n_flags=9,
                                     D=D, drop=drop, centered=False)
    for i, ang_deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        a = math.radians(ang_deg)
        gx, gy = px + peg_r * math.cos(a), py + peg_r * math.sin(a)
        B.box((gx, gy, SARANGKOT_DECK_Z + 0.55), (0.14, 0.14, 1.10), D["timber_dark"])
        ob = _place(gar_t, px, py, z_pole_top, yaw=ang_deg, name="valley_flag_garland_s_%d" % i)
        lifelib.register(ob, "sway", amp=3.8, freq=0.42, axis="xy", gust=0.6, seed=100 + i)

    # --- launch meadow windsocks (shared cone Template, sway)
    sock_t = C["sock"]
    for i, (wx, wy) in enumerate(SARANGKOT_WINDSOCKS):
        wz = hill_z("sarangkot", wx, wy)
        B.box((wx, wy, wz + 0.20), (0.95, 0.95, 0.42), D["stone"])
        B.cone((wx, wy, wz + 0.36), 0.14, 0.07, 6.0, D["metal_dark"], sides=8)
        B.box((wx, wy, wz + 6.10), (0.34, 0.12, 0.12), D["metal_dark"])
        ob = _place(sock_t, wx + 0.18, wy, wz + 6.02, name="valley_windsock_s_%d" % i)
        lifelib.register(ob, "sway", amp=8.0, freq=0.55, axis="z", gust=0.65, seed=20 + i)

    # --- scattered trees seated on exact hill surface
    _place_trees(SARANGKOT_TREES, C, "s")
    B.build()
    _add_gliders(C)


def _build_peace_pagoda(M, C):
    import lifelib
    import pokhara_props
    from sets import Batch
    D, P = C["D"], C["P"]
    cx, cy = PEACE_CX, PEACE_CY
    top_z = PEACE_TOP_Z
    vs, fs = hill_mesh("peace")
    _world_obj("valley_hill_peace", vs, fs, [D["hill"]], smooth=True)
    B = Batch("valley_peace_pagoda")

    # --- white circular summit terrace drum (flat top at PEACE_TOP_Z; base buried in the hill)
    B.cone((cx, cy, 10.0), 22.5, 15.8, top_z - 0.04 - 10.0, D["stone"], sides=36)
    B.cone((cx, cy, top_z - 0.04), 15.88, 15.82, 0.04, D["plinth"], sides=36)

    # --- low parapet ring with 4 cardinal gaps for the stairways
    nseg = 52
    gap_a = 0.14
    for k in range(nseg):
        a = _TAU * (k + 0.5) / nseg
        if min(abs(math.atan2(math.sin(a - q * math.pi * 0.5),
                              math.cos(a - q * math.pi * 0.5))) for q in range(4)) < gap_a:
            continue
        r = 15.55
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        yaw = math.degrees(a) + 90.0
        B.box((px, py, top_z + 0.31), (1.92, 0.40, 0.62), D["stone"], yaw=yaw)
        B.box((px, py, top_z + 0.68), (1.96, 0.50, 0.12), D["plinth"], yaw=yaw)
    for q in range(4):
        base_a = q * math.pi * 0.5
        for sgn in (-1.0, 1.0):
            a = base_a + sgn * 0.155
            px, py = cx + 15.55 * math.cos(a), cy + 15.55 * math.sin(a)
            B.box((px, py, top_z + 0.62), (0.62, 0.62, 1.24), D["stone"], yaw=math.degrees(a))
            B.box((px, py, top_z + 1.30), (0.76, 0.76, 0.12), D["plinth"], yaw=math.degrees(a))
            _ellipsoid_p_raw(B, D["brass"], (px, py, top_z + 1.50), 0.17, 0.17, 0.20)

    # --- 4 cardinal stairways descending the hill from the terrace rim
    for q in range(4):
        ang = q * math.pi * 0.5
        ux, uy = math.cos(ang), math.sin(ang)
        pts = []
        n_st = 26
        for i in range(n_st):
            f = i / (n_st - 1.0)
            r = 15.95 + (28.6 - 15.95) * f
            x, y = cx + ux * r, cy + uy * r
            z = top_z * (1.0 - f) + (hill_z("peace", x, y) + 0.12) * f
            if i == 0:
                z = top_z
            pts.append([x, y, z])
        for i in range(1, len(pts)):
            if pts[i][2] > pts[i - 1][2]:
                pts[i][2] = pts[i - 1][2]
        pts = [tuple(p) for p in pts]
        _step_run(B, D["stone"], pts, 3.2, base_fn=lambda x, y: hill_z("peace", x, y),
                  extend=1.18, drop=0.7, min_h=0.28)
        _stair_rails(B, D["timber_dark"], D["brass"], pts, 3.2, every=5, h=0.95)

    # --- World Peace Pagoda hero monument (existing prop, scaled 0.76 on the drum)
    pokhara_props.shanti_stupa(B, P, cx, cy, PEACE_STUPA_Z, scale=PEACE_STUPA_SCALE, seed=5)

    # --- prayer-flag garland ring on 8 timber masts around the terrace
    colors = C["colors"]
    mast_r = 14.7
    mast_ang = tuple(math.radians(22.5 + 45.0 * k) for k in range(8))
    mast_h = 4.25
    for am in mast_ang:
        px, py = cx + mast_r * math.cos(am), cy + mast_r * math.sin(am)
        B.box((px, py, top_z + mast_h * 0.5), (0.28, 0.28, mast_h), D["timber_dark"],
              yaw=math.degrees(am))
        B.box((px, py, top_z + 0.14), (0.52, 0.52, 0.28), D["stone"], yaw=math.degrees(am))
        B.cone((px, py, top_z + mast_h), 0.15, 0.04, 0.28, D["brass"], sides=8)
        _ellipsoid_p_raw(B, D["gold_bright"], (px, py, top_z + mast_h + 0.33), 0.13, 0.13, 0.15)
    chord = 2.0 * mast_r * math.sin(math.pi / 8.0)
    gar_t = _prayer_garland_template("valley_w_garland_pagoda", chord, 0.85, colors, n_flags=22,
                                     D=D)
    mid_r = mast_r * math.cos(math.pi / 8.0)
    for k in range(8):
        phi = math.radians(45.0 + 45.0 * k)
        gx, gy = cx + mid_r * math.cos(phi), cy + mid_r * math.sin(phi)
        ob = _place(gar_t, gx, gy, top_z + mast_h - 0.05, yaw=math.degrees(phi) + 90.0,
                    name="valley_flag_garland_p_%d" % k)
        lifelib.register(ob, "sway", amp=2.7 + 0.12 * (k % 5), freq=0.36 + 0.02 * (k % 6),
                         axis="xy", gust=0.6, seed=300 + k)

    # --- 12 warm lamp bollards around the terrace walk
    lamp_t = C["lamp"]
    for k in range(12):
        a = math.radians(15.0 + 30.0 * k)
        _place(lamp_t, cx + 14.65 * math.cos(a), cy + 14.65 * math.sin(a), top_z,
               yaw=math.degrees(a) + 90.0, name="valley_lamp_p_%02d" % k)

    # --- white-plaster / crimson-roof monastery on the east foot (faces the lake)
    mx, my = PEACE_MONASTERY
    mpad = max(0.086, max(hill_z("peace", mx + dx, my + dy)
                         for dx in (-6.0, 0.0, 6.0) for dy in (-8.0, 0.0, 8.0))) + 0.002
    Lm = _monastery_parts(D)
    _merge_batch(B, Lm, mx, my, mpad, 90.0)

    # --- instanced forest
    _place_trees(PEACE_TREES, C, "p")
    B.build()


def _build_pumdikot(M, C):
    from sets import Batch
    D, P = C["D"], C["P"]
    cx, cy = PUMDIKOT_CX, PUMDIKOT_CY
    deck_z = PUMDIKOT_DECK_Z
    R = PUMDIKOT_STATUE_R
    vs, fs = hill_mesh("pumdikot")
    _world_obj("valley_hill_pumdikot", vs, fs, [D["hill"]], smooth=True)
    B = Batch("valley_pumdikot")

    # --- stone circumambulation deck drum + moulded rim slab (base buried in the hill)
    B.cone((cx, cy, 18.0), 16.5, R, deck_z - 0.10 - 18.0, D["stone"], sides=36)
    B.cone((cx, cy, deck_z - 0.10), R + 0.08, R, 0.10, D["plinth"], sides=36)

    # --- low carved parapet ring with east stair gap
    _ring_wall(B, D["stone"], cx, cy, 11.38, deck_z, 0.62, 0.34, segs=44,
               skip_angle=0.0, skip_half=0.20)
    _ring_wall(B, D["plinth"], cx, cy, 11.38, deck_z + 0.62, 0.10, 0.46, segs=44,
               skip_angle=0.0, skip_half=0.20)
    for k in range(12):
        a = math.radians(15.0 + 30.0 * k)
        px, py = cx + 11.38 * math.cos(a), cy + 11.38 * math.sin(a)
        yaw = math.degrees(a)
        B.box((px, py, deck_z + 0.55), (0.30, 0.30, 1.10), D["stone"], yaw=yaw)
        B.box((px, py, deck_z + 1.14), (0.40, 0.40, 0.10), D["plinth"], yaw=yaw)
        B.cone((px, py, deck_z + 1.19), 0.14, 0.02, 0.24, D["brass"], sides=6)
    # gate posts flanking the east stair opening
    for sgn in (-1.0, 1.0):
        a = sgn * 0.215
        px, py = cx + 11.38 * math.cos(a), cy + 11.38 * math.sin(a)
        B.box((px, py, deck_z + 0.72), (0.62, 0.62, 1.44), D["stone"], yaw=math.degrees(a))
        B.box((px, py, deck_z + 1.50), (0.76, 0.76, 0.12), D["plinth"], yaw=math.degrees(a))
        B.cone((px, py, deck_z + 1.56), 0.17, 0.04, 0.30, D["brass"], sides=8)
        _ellipsoid_p_raw(B, D["gold_bright"], (px, py, deck_z + 1.92), 0.12, 0.12, 0.14)

    # --- curved hillside stone steps + east drum flight (seated on exact hill surface)
    _step_run(B, D["stone"], PUMDIKOT_STAIRS, 2.8,
              base_fn=lambda x, y: max(0.058, hill_z("pumdikot", x, y)),
              extend=1.18, drop=0.7, min_h=0.26)
    n_path = len(pumdikot_path())
    _stair_rails(B, D["timber_dark"], D["brass"], PUMDIKOT_STAIRS[n_path:], 2.8, every=4, h=0.95)

    # --- sculpted seated Mahadev (faces +Y) built as one smooth multi-material mesh
    parts = {}
    top = _mahadev_parts(parts, D)
    _build_multi_smooth("valley_pumdikot_statue", parts, loc=(cx, cy, deck_z))

    # --- 12 warm emissive lamp bollards around the walk
    lamp_t = C["lamp"]
    for k in range(12):
        a = math.radians(15.0 + 30.0 * k)
        _place(lamp_t, cx + 10.12 * math.cos(a), cy + 10.12 * math.sin(a), deck_z,
               yaw=math.degrees(a) + 90.0, name="valley_lamp_u_%02d" % k)

    # --- white-and-gold Shiva shrine on the east foot (faces +X toward the lake)
    Ls = _shrine_parts(D)
    _merge_batch(B, Ls, PUMDIKOT_SHRINE[0], PUMDIKOT_SHRINE[1], 0.082, 90.0)

    # --- instanced slope forest
    _place_trees(PUMDIKOT_TREES, C, "u")
    B.build()


def build(M):
    """Build all Wave 4 west-valley landmarks into the active scene (shared materials dict M)."""
    D, P = _materials(M)
    C = {
        "D": D,
        "P": P,
        "colors": _flag_colors(D),
        "sock": _windsock_template(D),
        "boat": _boat_template(D),
        "trees": _tree_templates(P),
        "lamp": _lantern_template(P),
    }
    _build_peninsulas(M, C)
    _build_sarangkot(M, C)
    _build_peace_pagoda(M, C)
    _build_pumdikot(M, C)
