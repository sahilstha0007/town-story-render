"""Shared raw-blocky materials and primitive builders for the outer Pokhara valley.

Intentionally keeps new outer-valley zones as clean, deterministic, low-poly
blockouts (flat matte colors, simple boxes/discs/domes/cones, zero external
assets) so layout/scale can be verified before converting each zone to real 3D
per `pokhara/notes/POKHARA_REAL3D_CONVERSION_PLAN.md`.
"""
import math

from sets import mat


def _mk(cache, name, col, rough=0.90, spec=0.10, emit=0.0):
    if name not in cache:
        cache[name] = mat(name, col, rough, emit=emit, spec=spec)
    return cache[name]


def apply_displacement(mat, height, scale=0.2, midlevel=0.5, method="BOTH"):
    """Wire a height socket/value into Material Output Displacement (true EEVEE/Cycles displacement)."""
    if mat is None or not mat.use_nodes:
        return mat
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or "Displacement" not in out.inputs:
        return mat
    d = nt.nodes.new("ShaderNodeDisplacement")
    d.name = "ValleyDisplacement"
    if isinstance(height, (int, float)):
        d.inputs["Height"].default_value = height
    else:
        nt.links.new(height, d.inputs["Height"])
    d.inputs["Midlevel"].default_value = midlevel
    d.inputs["Scale"].default_value = scale
    nt.links.new(d.outputs["Displacement"], out.inputs["Displacement"])
    try:
        mat.displacement_method = method
    except Exception:
        try:
            mat.cycles.displacement_method = method
        except Exception:
            pass
    return mat


def make_materials():
    """Return the raw-blocky zone material dictionary (unique valley_* names)."""
    c = {}
    return {
        # Ground & landforms (soft desaturated blockout tones)
        "grass": _mk(c, "valley_grass", "#5c7f55", 0.96, 0.06),
        "hill": _mk(c, "valley_hill", "#3d5e43", 0.96, 0.06),
        "hill_dark": _mk(c, "valley_hill_dark", "#2d4937", 0.96, 0.06),
        "sand": _mk(c, "valley_sand", "#b7a988", 0.94, 0.08),
        "stone": _mk(c, "valley_stone", "#8c8578", 0.92, 0.10),
        "cliff": _mk(c, "valley_cliff", "#5a554e", 0.94, 0.08),
        "cliff_face": _mk(c, "valley_cliff_face", "#2e2a26", 0.96, 0.04),
        # Water & gorge
        "river": _mk(c, "valley_river", "#1b4f5e", 0.25, 0.50),
        "foam": _mk(c, "valley_foam", "#e6f0ec", 0.50, 0.20, emit=0.15),
        "fall": _mk(c, "valley_fall", "#d9e9e8", 0.35, 0.40, emit=0.18),
        "pool": _mk(c, "valley_pool", "#102f38", 0.20, 0.60),
        "cave": _mk(c, "valley_cave", "#090b0e", 0.98, 0.02),
        "lake": _mk(c, "valley_lake", "#246880", 0.18, 0.65),
        "lake_glint": _mk(c, "valley_lake_glint", "#3a88a0", 0.12, 0.70),
        "water_city": _mk(c, "valley_city_water", "#2f758a", 0.18, 0.60),
        # Roads, pads & airports
        "pave_city": _mk(c, "valley_city_pave", "#868279", 0.94, 0.08),
        "road": _mk(c, "valley_road", "#383b40", 0.90, 0.14),
        "highway": _mk(c, "valley_highway", "#45484f", 0.90, 0.14),
        "runway": _mk(c, "valley_runway", "#2c3035", 0.88, 0.16),
        "old_runway": _mk(c, "valley_old_runway", "#5b5c58", 0.92, 0.10),
        "apron": _mk(c, "valley_apron", "#969289", 0.92, 0.08),
        "mark": _mk(c, "valley_mark", "#e7e3d6", 0.88, 0.12),
        "zone_lobby": _mk(c, "valley_zone_lobby", "#c4a86e", 0.90, 0.10),
        "zone_rental": _mk(c, "valley_zone_rental", "#6d8fa6", 0.90, 0.10),
        "zone_market": _mk(c, "valley_zone_market", "#b87a58", 0.90, 0.10),
        # Blockout massing colors
        "plinth": _mk(c, "valley_plinth", "#c6bda9", 0.90, 0.10),
        "timber": _mk(c, "valley_timber", "#5a3a20", 0.88, 0.10),
        "timber_dark": _mk(c, "valley_timber_dark", "#382512", 0.88, 0.10),
        "wall_white": _mk(c, "valley_wall_white", "#e0dbd0", 0.90, 0.08),
        "wall_cream": _mk(c, "valley_wall_cream", "#d5c7a4", 0.90, 0.08),
        "wall_ochre": _mk(c, "valley_wall_ochre", "#bfa062", 0.90, 0.08),
        "wall_teal": _mk(c, "valley_wall_teal", "#528280", 0.90, 0.08),
        "wall_rose": _mk(c, "valley_wall_rose", "#ae776c", 0.90, 0.08),
        "wall_sand": _mk(c, "valley_wall_sand", "#c6b492", 0.90, 0.08),
        "wall_brick": _mk(c, "valley_wall_brick", "#8a5644", 0.92, 0.08),
        "wall_wood": _mk(c, "valley_wall_wood", "#7a5b3e", 0.90, 0.08),
        "wall_dark": _mk(c, "valley_wall_dark", "#22252a", 0.90, 0.10),
        "wall_tin": _mk(c, "valley_wall_tin", "#8a949b", 0.80, 0.22),
        "roof_slate": _mk(c, "valley_roof_slate", "#4c515c", 0.90, 0.10),
        "roof_tile": _mk(c, "valley_roof_tile", "#8a4f38", 0.90, 0.10),
        "roof_tin": _mk(c, "valley_roof_tin", "#717e86", 0.78, 0.22),
        "roof_blue": _mk(c, "valley_roof_blue", "#46658c", 0.88, 0.12),
        "roof_red": _mk(c, "valley_roof_red", "#9c3f32", 0.88, 0.12),
        "roof_gold": _mk(c, "valley_roof_gold", "#c79a3a", 0.75, 0.30),
        "gold": _mk(c, "valley_gold", "#deb048", 0.40, 0.70),
        "win_dark": _mk(c, "valley_win_dark", "#253440", 0.45, 0.45),
        "pine": _mk(c, "valley_pine", "#214233", 0.96, 0.06),
        "pine2": _mk(c, "valley_pine2", "#2d5740", 0.96, 0.06),
        "trunk": _mk(c, "valley_trunk", "#4d3a29", 0.94, 0.06),
        "pole": _mk(c, "valley_pole", "#5c5c5c", 0.85, 0.15),
        "flag_red": _mk(c, "valley_flag_red", "#c0392b", 0.88, 0.10),
        "flag_blue": _mk(c, "valley_flag_blue", "#2d6fa8", 0.88, 0.10),
        "flag_gold": _mk(c, "valley_flag_gold", "#d9a531", 0.88, 0.10),
        "flag_green": _mk(c, "valley_flag_green", "#3f8a4d", 0.88, 0.10),
        "flag_orange": _mk(c, "valley_flag_orange", "#d8792d", 0.88, 0.10),
        "statue": _mk(c, "valley_statue", "#484542", 0.88, 0.12),
        "bridge_rail": _mk(c, "valley_bridge_rail", "#b8b2a4", 0.88, 0.10),
        "field_a": _mk(c, "valley_field_a", "#7d8f52", 0.96, 0.06),
        "field_b": _mk(c, "valley_field_b", "#9a9a56", 0.96, 0.06),
        "field_c": _mk(c, "valley_field_c", "#6a8750", 0.96, 0.06),
        "plane_body": _mk(c, "valley_plane_body", "#e4e4e0", 0.70, 0.25),
        "plane_stripe": _mk(c, "valley_plane_stripe", "#2e5f9e", 0.70, 0.25),
        "plane_dark": _mk(c, "valley_plane_dark", "#4a4f55", 0.65, 0.30),
        "bus_red": _mk(c, "valley_bus_red", "#b23a30", 0.80, 0.18),
        "bus_blue": _mk(c, "valley_bus_blue", "#2f66a0", 0.80, 0.18),
        "bus_green": _mk(c, "valley_bus_green", "#3f8a5c", 0.80, 0.18),
    }


def quad(B, matl, x0, y0, x1, y1, z):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
    fs.append((o, o + 1, o + 2, o + 3))


def disc(B, matl, cx, cy, rx, ry, z, n=14, wob=0.0, phase=0.0):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.append((cx, cy, z))
    for i in range(n):
        a = 2.0 * math.pi * i / n
        r = 1.0 + wob * math.sin(3.0 * a + phase) + 0.6 * wob * math.cos(2.0 * a - phase)
        vs.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a), z))
    for i in range(n):
        fs.append((o, o + 1 + i, o + 1 + (i + 1) % n))


def dome(B, matl, cx, cy, rx, ry, h, z0=0.0, rings=5, seg=18, seed=0.0, skirt_z=None):
    """Low-poly hill dome. Optional `skirt_z` drops the rim below water so lake hills never float."""
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.append((cx, cy, z0 + h))
    for k in range(1, rings + 1):
        t = k / rings
        z = z0 + h * 0.5 * (1.0 + math.cos(math.pi * t))
        for i in range(seg):
            a = 2.0 * math.pi * i / seg
            wob = 1.0 + 0.055 * math.sin(3.0 * a + seed) + 0.035 * math.cos(2.0 * a - seed)
            vs.append((cx + rx * t * wob * math.cos(a), cy + ry * t * wob * math.sin(a), z))
    for i in range(seg):
        fs.append((o, o + 1 + i, o + 1 + (i + 1) % seg))
    for k in range(1, rings):
        a0 = o + 1 + (k - 1) * seg
        b0 = a0 + seg
        for i in range(seg):
            j = (i + 1) % seg
            fs.append((a0 + i, b0 + i, b0 + j, a0 + j))
    if skirt_z is not None and skirt_z < z0:
        a0 = o + 1 + (rings - 1) * seg
        b0 = len(vs)
        for i in range(seg):
            vx, vy, _ = vs[a0 + i]
            vs.append((vx, vy, skirt_z))
        for i in range(seg):
            j = (i + 1) % seg
            fs.append((a0 + i, b0 + i, b0 + j, a0 + j))


def lbox(B, matl, ox, oy, oz, yaw, lx, ly, lz, sx, sy, sz):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    B.box((ox + lx * c - ly * s, oy + lx * s + ly * c, oz + lz), (sx, sy, sz), matl, yaw=yaw)


def raw_house(B, M, x, y, w, d, floors, fh, wall, roof, z0=0.06):
    """Raw-blocky building massing: plinth + wall cube + simple pitched roof prism."""
    hb = floors * fh
    B.box((x, y, z0 + 0.12), (w + 0.25, d + 0.25, 0.24), M["plinth"])
    B.box((x, y, z0 + hb / 2.0), (w, d, hb), wall)
    r = max(w, d) * 0.72
    B.cone((x, y, z0 + hb), r, 0.0, 1.1 + 0.16 * max(w, d), roof, 4, 0.785398)


def raw_pine(B, M, x, y, z, sc=1.0, seed=0):
    """Raw-blocky low-poly conifer placeholder."""
    B.box((x, y, z + 0.75 * sc), (0.28 * sc, 0.28 * sc, 1.5 * sc), M["trunk"])
    B.cone((x, y, z + 1.2 * sc), 1.45 * sc, 0.0, 2.5 * sc, M["pine"], 6, seed * 0.7)
    B.cone((x, y, z + 2.6 * sc), 1.0 * sc, 0.0, 2.1 * sc, M["pine2"], 6, seed * 0.7 + 0.4)


def raw_pagoda(B, M, x, y, z, sc, roof, gold):
    """Raw-blocky 3-tier pagoda silhouette placeholder."""
    w, zz = 11.0 * sc, z
    for tier in range(3):
        h = (3.0 if tier == 0 else 2.5) * sc
        B.box((x, y, zz + h / 2.0), (w, w, h), M["wall_white"])
        B.cone((x, y, zz + h), w * 0.78, 0.0, 1.9 * sc, roof, 4, 0.785398)
        zz += h + 1.2 * sc
        w *= 0.72
    B.cone((x, y, zz), 0.75 * sc, 0.0, 2.6 * sc, gold, 8)


def raw_paraglider(B, M, x, y, z, yaw, c0, c1):
    """Raw-blocky canopy bar + tiny pilot cube."""
    lbox(B, c0, x, y, z, yaw, 0.0, 0.0, 0.0, 4.4, 1.6, 0.30)
    lbox(B, c1, x, y, z, yaw, -2.8, 0.0, -0.35, 2.0, 1.35, 0.26)
    lbox(B, c1, x, y, z, yaw, 2.8, 0.0, -0.35, 2.0, 1.35, 0.26)
    lbox(B, M["wall_dark"], x, y, z, yaw, 0.0, 0.0, -4.1, 0.65, 1.1, 1.1)


def raw_aircraft(B, M, x, y, z, yaw, sc=1.0):
    """Raw-blocky twin-prop ATR placeholder massing."""
    def L(matl, lx, ly, lz, sx, sy, sz):
        lbox(B, matl, x, y, z, yaw, lx * sc, ly * sc, lz * sc, sx * sc, sy * sc, sz * sc)
    L(M["plane_body"], 0.0, 0.0, 2.2, 2.4, 15.5, 2.2)
    L(M["plane_body"], 0.0, -0.5, 2.75, 21.0, 2.8, 0.36)
    L(M["plane_stripe"], 0.0, -7.2, 4.8, 0.35, 2.9, 3.6)
    L(M["plane_body"], 0.0, -7.2, 3.0, 8.2, 1.9, 0.30)
    L(M["plane_dark"], 5.0, 0.6, 2.0, 0.9, 3.0, 0.9)
    L(M["plane_dark"], -5.0, 0.6, 2.0, 0.9, 3.0, 0.9)


def raw_bus(B, M, x, y, z, yaw, color):
    """Raw-blocky bus massing."""
    lbox(B, color, x, y, z, yaw, 0.0, 0.0, 1.5, 2.6, 8.6, 2.6)
    lbox(B, M["roof_tin"], x, y, z, yaw, 0.0, 0.0, 2.9, 2.4, 8.2, 0.2)


def raw_boat(B, M, x, y, z, yaw, color):
    """Raw-blocky rowboat massing."""
    lbox(B, color, x, y, z, yaw, 0.0, 0.0, 0.30, 4.0, 1.35, 0.52)
    lbox(B, M["timber_dark"], x, y, z, yaw, 0.0, 0.0, 0.38, 3.1, 0.9, 0.28)
