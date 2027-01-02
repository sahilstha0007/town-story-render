"""Particle systems for the outer Pokhara valley (GPU-style quads driven by one lifelib tick).

Deterministic pure functions of t (seconds); no bpy needed for the pure helpers:
    wrap, hash01, spray_state, mote_state, firefly_state, bird_state

Effect groups built by build(M, lk):
  * falls_spray : 160 water-spray droplets arcing over Devi's Falls plunge pool + Seti rapids
  * pollen      : 260 wind-blown dust/pollen motes over fields, lakes, city, gorge and hills
  * fireflies   : 220 warm glow motes around Begnas/Rupa shores, fields and peninsula gardens
  * birds       : 20 soaring raptors circling the Seti gorge, east lakes and hills

All materials are `valley_fx_*` (emission/transparent blended quads with radial UV dots, no haze,
no shadows) except the opaque double-sided bird silhouette. Particles never write shadows.
"""
import math
import random

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import valley_layout as L
except ImportError:
    import valley_layout as L

SPRAY_COUNT = 160
MOTE_COUNT = 260
FIREFLY_COUNT = 220
BIRD_COUNT = 20

MOTE_BOUNDS = (-660.0, 1400.0, -360.0, 440.0)  # (x0, x1, y0, y1) wrap box for wind-driven motes
GRAVITY = 9.0


# ------------------------------------------------------------------ pure helpers (tested)
def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def hash01(i, salt=0):
    """Deterministic 32-bit hash mapped to [0, 1)."""
    x = (int(i) * 0x9E3779B1 + int(salt) * 0x85EBCA77 + 0x165667B1) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x2C1B3C6D) & 0xFFFFFFFF
    x ^= x >> 12
    x = (x * 0x297A2D39) & 0xFFFFFFFF
    x ^= x >> 15
    return x / 4294967296.0


def wrap(v, lo, hi):
    span = hi - lo
    return lo + ((v - lo) % span)


def spray_state(phase, vz, x0, y0, z0, vx, vy, t, g=GRAVITY):
    """Ballistic water droplet: (x, y, z, alpha, size) at time t; repeats every 2*vz/g seconds."""
    period = max(1e-4, 2.0 * vz / g)
    u = ((t / period) + phase) % 1.0
    tau = u * period
    x = x0 + vx * tau
    y = y0 + vy * tau
    z = z0 + vz * tau - 0.5 * g * tau * tau
    alpha = math.sin(math.pi * u) ** 1.15
    size = 0.55 + 0.75 * u
    return x, y, z, alpha, size


def mote_state(x0, y0, z0, vx, vy, amp, phase, t, bounds=MOTE_BOUNDS):
    """Wind-drifting soft mote: (x, y, z, alpha)."""
    lo_x, hi_x, lo_y, hi_y = bounds
    x = wrap(x0 + vx * t, lo_x, hi_x)
    y = wrap(y0 + vy * t, lo_y, hi_y)
    z = z0 + amp * (math.sin(0.55 * t + phase) + 0.35 * math.sin(1.7 * t + phase * 2.3))
    alpha = 0.72 + 0.28 * math.sin(0.8 * t + phase * 1.7)
    return x, y, z, alpha


def firefly_state(i, phase, bx, by, bz, rx, ry, rz, t):
    """Wandering, blinking warm glow: (x, y, z, alpha)."""
    w = 0.35 + 0.25 * hash01(i, 7)
    ang = w * t + phase
    x = bx + rx * (math.sin(ang) + 0.35 * math.sin(2.3 * ang + 1.7 * phase))
    y = by + ry * (math.cos(ang * 0.83 + 0.4) + 0.30 * math.sin(1.9 * ang))
    z = bz + rz * (0.5 + 0.5 * math.sin(1.3 * ang + phase)) + 0.12 * math.sin(3.1 * t + phase * 3.0)
    blink = 0.5 + 0.5 * math.sin((1.1 + 0.6 * hash01(i, 9)) * t + phase * 5.0)
    return x, y, z, blink ** 2.2


def bird_state(phase, cx, cy, cz, radx, rady, climb, w, t):
    """Circling raptor: (x, y, z, yaw, flap) at time t."""
    ang = w * t + phase
    x = cx + radx * math.cos(ang)
    y = cy + rady * math.sin(ang)
    z = cz + climb * math.sin(0.9 * t + phase * 1.3)
    dx = -radx * w * math.sin(ang)
    dy = rady * w * math.cos(ang)
    yaw = math.atan2(dy, dx) if (dx * dx + dy * dy) > 1e-9 else 0.0
    flap = math.sin((2.8 + 1.2 * abs(w) * 3.0) * t + phase * 2.1)
    return x, y, z, yaw, flap


# ------------------------------------------------------------------ bpy helpers
def _fx_material(name, color, strength, use_vcol_rgb=False, dot=(0.06, 0.5, 1.3)):
    """Emission/Transparent blended point-sprite material (vertex alpha * radial UV dot)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        for n in m.node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs["Strength"].default_value = strength
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    Lk = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs["Strength"].default_value = strength
    Lk(tr.outputs[0], mix.inputs[1])
    Lk(em.outputs[0], mix.inputs[2])
    Lk(mix.outputs[0], out.inputs["Surface"])
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    if use_vcol_rgb:
        Lk(vc.outputs["Color"], em.inputs["Color"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    Lk(tc.outputs["UV"], sep.inputs[0])
    ax = nt.nodes.new("ShaderNodeMath")
    ax.operation = "SUBTRACT"
    ax.inputs[1].default_value = 0.5
    Lk(sep.outputs["X"], ax.inputs[0])
    ay = nt.nodes.new("ShaderNodeMath")
    ay.operation = "SUBTRACT"
    ay.inputs[1].default_value = 0.5
    Lk(sep.outputs["Y"], ay.inputs[0])
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    Lk(ax.outputs[0], cb.inputs[0])
    Lk(ay.outputs[0], cb.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    Lk(cb.outputs[0], ln.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = dot[0]
    mr.inputs["From Max"].default_value = dot[1]
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    Lk(ln.outputs["Value"], mr.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.use_clamp = True
    Lk(mr.outputs["Result"], pw.inputs[0])
    pw.inputs[1].default_value = dot[2]
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    Lk(vc.outputs["Alpha"], mul.inputs[0])
    Lk(pw.outputs[0], mul.inputs[1])
    Lk(mul.outputs[0], mix.inputs[0])
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND"),
                      ("use_backface_culling", False)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    m["no_haze"] = True
    return m


def _bird_material():
    from sets import mat as _mat
    m = bpy.data.materials.get("valley_fx_bird")
    if m is None:
        m = _mat("valley_fx_bird", "#1d1e28", rough=0.94, spec=0.05, emit=0.0)
        try:
            m.use_backface_culling = False
        except Exception:
            pass
        m["no_haze"] = True
    return m


def _link_mesh_obj(name, verts, faces, mat, uvs=None, shadows=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        flat = []
        for u, v in uvs:
            flat.extend((u, v))
        uv.data.foreach_set("uv", flat)
    me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if not shadows:
        for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            try:
                setattr(ob, attr, False)
            except Exception:
                pass
    return ob, me


def _point_mesh(name, mat, n):
    verts = [(0.0, 0.0, 0.0)] * (n * 12)
    faces, uvs = [], []
    for q in range(n * 3):
        b = q * 4
        faces.append((b, b + 1, b + 2, b + 3))
        uvs.extend(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    return _link_mesh_obj(name, verts, faces, mat, uvs=uvs)


def _write_colors(me, cols, loops_per=12):
    col = me.color_attributes.get("Col")
    if col is None:
        col = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    flat = []
    for c in cols:
        for _ in range(loops_per):
            flat.extend((c[0], c[1], c[2], c[3]))
    try:
        col.data.foreach_set("color", flat)
    except Exception:
        k = 0
        for c in cols:
            cc = (c[0], c[1], c[2], c[3])
            for _ in range(loops_per):
                col.data[k].color = cc
                k += 1


def _point_coords(points):
    """Three crossed billboard quads (XZ, YZ, XY) for every (x, y, z, radius)."""
    out = []
    for x, y, z, r in points:
        out.extend((x - r, y, z - r, x + r, y, z - r, x + r, y, z + r, x - r, y, z + r,
                    x, y - r, z - r, x, y + r, z - r, x, y + r, z + r, x, y - r, z + r,
                    x - r, y - r, z, x + r, y - r, z, x + r, y + r, z, x - r, y + r, z))
    return out


# ------------------------------------------------------------------ build
_STATE = {}


def _field_anchors():
    try:
        from . import valley_lakes as VL
        return VL._FIELDS
    except Exception:
        return ((1045.0, 10.0, 68.0, 38.0), (725.0, 160.0, 50.0, 36.0),
                (1040.0, 325.0, 76.0, 44.0), (1255.0, 36.0, 82.0, 46.0),
                (745.0, 330.0, 56.0, 40.0), (1245.0, 340.0, 64.0, 38.0))


def _make_spray(rng):
    dy = L.DEVIS_FALLS_Y
    dx = L.river_x(dy)
    params = []
    n_falls = int(SPRAY_COUNT * 0.7)
    for i in range(SPRAY_COUNT):
        if i < n_falls:
            x0 = dx + rng.uniform(-3.6, 3.6)
            y0 = dy + rng.uniform(1.6, 3.5)
            z0 = 0.24 + rng.uniform(0.0, 0.55)
            vz = rng.uniform(4.0, 7.4)
            vx = rng.uniform(-1.6, 1.6)
            vy = rng.uniform(-1.8, 0.4)
            size = rng.uniform(0.22, 0.46)
        else:
            ry = dy - rng.uniform(15.0, 210.0) if rng.random() < 0.7 else dy + rng.uniform(15.0, 120.0)
            x0 = L.river_x(ry) + rng.uniform(-2.6, 2.6)
            y0 = ry
            z0 = 0.14
            vz = rng.uniform(1.1, 2.3)
            vx = rng.uniform(-0.5, 0.5)
            vy = rng.uniform(-0.5, 0.5)
            size = rng.uniform(0.16, 0.32)
        params.append((rng.random(), vz, x0, y0, z0, vx, vy, size))
    mat = _fx_material("valley_fx_spray", (0.86, 0.93, 1.0), 1.15, dot=(0.04, 0.5, 1.25))
    ob, me = _point_mesh("valley_fx_falls_spray", mat, SPRAY_COUNT)
    cols = [(0.88, 0.94, 1.0, 0.0)] * SPRAY_COUNT
    _write_colors(me, cols)
    return dict(ob=ob, me=me, params=params, cols=cols)


def _make_motes(rng):
    fields = _field_anchors()
    hills = (L.SARANGKOT, L.PEACE_PAGODA_HILL, L.PUMDIKOT_HILL)
    params, cols = [], []
    for i in range(MOTE_COUNT):
        r = i / max(1, MOTE_COUNT - 1)
        if r < 0.31:  # fields
            cx, cy, w, d = fields[i % len(fields)]
            bx = cx + rng.uniform(-0.44, 0.44) * w
            by = cy + rng.uniform(-0.44, 0.44) * d
            bz = 0.8 + rng.uniform(0.0, 7.0)
        elif r < 0.50:  # east lakes + shore
            cx, cy, rx, ry, _ph = L.BEGNAS if i % 2 else L.RUPA
            a = rng.uniform(0.0, 2.0 * math.pi)
            rad = math.sqrt(rng.random()) * 1.18
            bx = cx + rx * rad * math.cos(a)
            by = cy + ry * rad * math.sin(a)
            bz = 0.9 + rng.uniform(0.0, 6.0)
        elif r < 0.67:  # city centre
            bx = rng.uniform(372.0, 606.0)
            by = rng.uniform(6.0, 238.0)
            bz = 2.0 + rng.uniform(0.0, 11.0)
        elif r < 0.81:  # Seti gorge corridor
            gy = rng.uniform(-420.0, 320.0)
            bx = L.river_x(gy) + rng.uniform(-9.0, 9.0)
            by = gy
            bz = 1.2 + rng.uniform(0.0, 7.0)
        else:  # hill flanks
            hx, hy, hrx, hry, hh = hills[i % len(hills)]
            a = rng.uniform(0.0, 2.0 * math.pi)
            rad = math.sqrt(rng.random()) * 0.9
            bx = hx + hrx * rad * math.cos(a)
            by = hy + hry * rad * math.sin(a)
            bz = 1.0 + rng.uniform(0.0, hh * 0.45) + rng.uniform(0.0, 6.0)
        vx = rng.uniform(2.2, 4.6)
        vy = rng.uniform(-0.4, 1.2)
        amp = rng.uniform(0.35, 1.1)
        phase = rng.uniform(0.0, 2.0 * math.pi)
        size = rng.uniform(0.15, 0.38)
        params.append((bx, by, bz, vx, vy, amp, phase, size))
        tone = 0.86 + 0.14 * hash01(i, 31)
        cols.append((1.0, 0.91 * tone, 0.72 * tone, 0.30 + 0.34 * hash01(i, 41)))
    mat = _fx_material("valley_fx_mote", (1.0, 0.92, 0.74), 0.85, use_vcol_rgb=True,
                       dot=(0.05, 0.5, 1.35))
    ob, me = _point_mesh("valley_fx_pollen", mat, MOTE_COUNT)
    _write_colors(me, cols)
    return dict(ob=ob, me=me, params=params, cols=cols)


def _make_fireflies(rng, look):
    fields = _field_anchors()
    gardens = (L.PUMDIKOT_PENINSULA, L.PEACE_PAGODA_PENINSULA)
    params, cols = [], []
    for i in range(FIREFLY_COUNT):
        r = i / max(1, FIREFLY_COUNT - 1)
        if r < 0.32:  # lake shoreline rings
            cx, cy, rx, ry, _ph = L.BEGNAS if i % 2 else L.RUPA
            a = rng.uniform(0.0, 2.0 * math.pi)
            rad = rng.uniform(0.92, 1.24)
            bx = cx + rx * rad * math.cos(a)
            by = cy + ry * rad * math.sin(a)
            bz = 0.35 + rng.uniform(0.0, 1.8)
        elif r < 0.64:  # fields
            cx, cy, w, d = fields[i % len(fields)]
            bx = cx + rng.uniform(-0.45, 0.45) * w
            by = cy + rng.uniform(-0.45, 0.45) * d
            bz = 0.35 + rng.uniform(0.0, 1.7)
        elif r < 0.82:  # peninsula gardens
            cx, cy, rx, ry = gardens[i % len(gardens)]
            a = rng.uniform(0.0, 2.0 * math.pi)
            rad = rng.uniform(0.7, 1.02)
            bx = cx + rx * rad * math.cos(a)
            by = cy + ry * rad * math.sin(a)
            bz = 0.4 + rng.uniform(0.0, 2.0)
        else:  # city garden / Seti bank edges
            bx = rng.uniform(372.0, 606.0)
            by = rng.uniform(6.0, 238.0)
            bz = 1.5 + rng.uniform(0.0, 5.0)
        rx = rng.uniform(1.2, 4.2)
        ry = rng.uniform(1.2, 4.2)
        rz = rng.uniform(0.3, 1.5)
        phase = rng.uniform(0.0, 2.0 * math.pi)
        params.append((phase, bx, by, bz, rx, ry, rz))
        warm = hash01(i, 53)
        cols.append((1.0, 0.64 + 0.24 * warm, 0.26 + 0.20 * warm, 1.0))
    look = look or "dusk"
    night = look == "night"
    day = look in ("day", "morning")
    strength = 3.4 if night else (0.9 if day else 1.8)
    mat = _fx_material("valley_fx_firefly", (1.0, 0.74, 0.38), strength, use_vcol_rgb=True,
                       dot=(0.07, 0.5, 1.6))
    ob, me = _point_mesh("valley_fx_fireflies", mat, FIREFLY_COUNT)
    _write_colors(me, cols)
    return dict(ob=ob, me=me, params=params, cols=cols, day_gain=0.25 if day else 1.0)


def _make_birds(rng):
    params, spans = [], []
    for i in range(BIRD_COUNT):
        if i < 7:  # Seti gorge thermals
            gy = rng.uniform(-260.0, 130.0)
            cx = L.river_x(gy) + rng.uniform(-8.0, 8.0)
            cy = gy
            cz = rng.uniform(24.0, 58.0)
            radx = rng.uniform(16.0, 42.0)
            rady = rng.uniform(14.0, 34.0)
            climb = rng.uniform(2.0, 6.0)
            w = rng.choice((-1.0, 1.0)) * rng.uniform(0.16, 0.30)
        elif i < 13:  # Begnas / Rupa
            cx, cy, rx, ry, _ph = L.BEGNAS if i % 2 else L.RUPA
            cx += rng.uniform(-16.0, 16.0)
            cy += rng.uniform(-12.0, 12.0)
            cz = rng.uniform(16.0, 40.0)
            radx = rx * rng.uniform(0.9, 1.5)
            rady = ry * rng.uniform(0.9, 1.5)
            climb = rng.uniform(1.5, 4.5)
            w = rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.22)
        elif i < 18:  # hills
            hx, hy, hrx, hry, hh = (L.SARANGKOT, L.PEACE_PAGODA_HILL,
                                    L.PUMDIKOT_HILL)[i % 3]
            cx, cy = hx + rng.uniform(-8.0, 8.0), hy + rng.uniform(-8.0, 8.0)
            cz = hh * rng.uniform(0.62, 0.98) + 12.0
            radx = rng.uniform(16.0, 30.0)
            rady = rng.uniform(14.0, 26.0)
            climb = rng.uniform(1.5, 4.0)
            w = rng.choice((-1.0, 1.0)) * rng.uniform(0.14, 0.24)
        else:  # open valley / city
            cx = rng.uniform(700.0, 980.0)
            cy = rng.uniform(-80.0, 150.0)
            cz = rng.uniform(26.0, 46.0)
            radx = rng.uniform(22.0, 40.0)
            rady = rng.uniform(18.0, 32.0)
            climb = rng.uniform(1.5, 4.0)
            w = rng.choice((-1.0, 1.0)) * rng.uniform(0.14, 0.24)
        params.append((rng.uniform(0.0, 2.0 * math.pi), cx, cy, cz, radx, rady, climb, w))
        spans.append(rng.uniform(0.9, 1.7))
    verts = [(0.0, 0.0, 0.0)] * (BIRD_COUNT * 8)
    faces = []
    for i in range(BIRD_COUNT):
        b = i * 8
        faces.append((b, b + 1, b + 2, b + 3))
        faces.append((b + 4, b + 5, b + 6, b + 7))
    ob, me = _link_mesh_obj("valley_fx_birds", verts, faces, _bird_material())
    return dict(ob=ob, me=me, params=params, spans=spans)


def build(M, lk=None):
    """Build all valley particle systems and register their single lifelib tick."""
    if bpy is None:
        raise RuntimeError("valley_particles.build needs Blender's bpy")
    import lifelib
    look = (lk or {}).get("name", "dusk")
    rng = random.Random(9101)
    spray = _make_spray(rng)
    motes = _make_motes(random.Random(9102))
    fireflies = _make_fireflies(random.Random(9103), look)
    birds = _make_birds(random.Random(9104))
    _STATE.clear()
    _STATE.update(spray=spray, motes=motes, fireflies=fireflies, birds=birds)

    def _tick(t):
        t = float(t)
        sp = _STATE.get("spray")
        if sp:
            pts = []
            cols = []
            for (phase, vz, x0, y0, z0, vx, vy, size), c in zip(sp["params"], sp["cols"]):
                x, y, z, a, sz = spray_state(phase, vz, x0, y0, z0, vx, vy, t)
                pts.append((x, y, z, size * sz))
                cols.append((c[0], c[1], c[2], a))
            sp["me"].vertices.foreach_set("co", _point_coords(pts))
            sp["me"].update()
            _write_colors(sp["me"], cols)
        mo = _STATE.get("motes")
        if mo:
            pts = []
            for (bx, by, bz, vx, vy, amp, phase, size) in mo["params"]:
                x, y, z, _a = mote_state(bx, by, bz, vx, vy, amp, phase, t)
                pts.append((x, y, z, size))
            mo["me"].vertices.foreach_set("co", _point_coords(pts))
            mo["me"].update()
        ff = _STATE.get("fireflies")
        if ff:
            pts = []
            cols = []
            gain = ff["day_gain"]
            for i, ((phase, bx, by, bz, rx, ry, rz), c) in enumerate(zip(ff["params"], ff["cols"])):
                x, y, z, a = firefly_state(i, phase, bx, by, bz, rx, ry, rz, t)
                pts.append((x, y, z, 0.24 + 0.10 * (0.5 + 0.5 * math.sin(2.1 * t + phase))))
                cols.append((c[0], c[1], c[2], a * gain))
            ff["me"].vertices.foreach_set("co", _point_coords(pts))
            ff["me"].update()
            _write_colors(ff["me"], cols)
        bd = _STATE.get("birds")
        if bd:
            verts = []
            for (phase, cx, cy, cz, radx, rady, climb, w), span in zip(bd["params"], bd["spans"]):
                x, y, z, yaw, flap = bird_state(phase, cx, cy, cz, radx, rady, climb, w, t)
                fx, fy = math.cos(yaw), math.sin(yaw)
                sx, sy = -fy, fx
                chord = span * 0.52
                cl, ct = chord * 0.42, chord * 0.58
                sweep = 0.28 * chord
                lift = 0.10 * span + flap * 0.40 * span
                rl = (x + fx * cl, y + fy * cl, z)
                rt = (x - fx * ct, y - fy * ct, z)
                for side in (1.0, -1.0):
                    tl = (x + sx * side * span + fx * (cl - sweep),
                          y + sy * side * span + fy * (cl - sweep), z + lift)
                    tt = (x + sx * side * span - fx * (ct + sweep),
                          y + sy * side * span - fy * (ct + sweep), z + lift)
                    verts.extend((rl[0], rl[1], rl[2], tl[0], tl[1], tl[2],
                                  tt[0], tt[1], tt[2], rt[0], rt[1], rt[2]))
            bd["me"].vertices.foreach_set("co", verts)
            bd["me"].update()

    lifelib.register_tick(_tick)
    _tick(0.0)
    return dict(spray=SPRAY_COUNT, motes=MOTE_COUNT, fireflies=FIREFLY_COUNT, birds=BIRD_COUNT)
