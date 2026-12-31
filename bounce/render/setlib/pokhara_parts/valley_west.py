"""Raw-blocky outer Pokhara west-lake hills and peninsulas.

Builds Sarangkot (viewpoint, tea stall, trail, pines, paragliders), the World
Peace Pagoda peninsula, and the Pumdikot Shiva peninsula around Phewa Lake
using shared dimensions from `valley_layout.py` and primitives from
`valley_kit.py`.
"""
import math
import random

from sets import Batch
from . import valley_layout as L, valley_kit as K


def _dome_wob(ang, seed):
    return 1.0 + 0.055 * math.sin(3.0 * ang + seed) + 0.035 * math.cos(2.0 * ang - seed)


def _hill_z(x, y, cx, cy, rx, ry, h, z0=0.0, seed=0.0):
    """Height on a wobbled `K.dome` surface, returning `z0` outside the skirt."""
    dx = (x - cx) / rx
    dy = (y - cy) / ry
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return z0 + h
    ang = math.atan2(dy, dx)
    t = d / _dome_wob(ang, seed)
    if t >= 1.0:
        return z0
    return z0 + h * 0.5 * (1.0 + math.cos(math.pi * t))


def _build_peninsulas(M):
    B = Batch("valley_peninsulas")
    K.disc(B, M["sand"], *L.PEACE_PAGODA_PENINSULA, 0.050, n=20, wob=0.05, phase=0.4)
    K.disc(B, M["grass"], *L.PEACE_PAGODA_GRASS, 0.058, n=20, wob=0.05, phase=0.4)
    K.disc(B, M["sand"], *L.PUMDIKOT_PENINSULA, 0.050, n=20, wob=0.06, phase=1.7)
    K.disc(B, M["grass"], *L.PUMDIKOT_GRASS, 0.058, n=20, wob=0.06, phase=1.7)
    B.build()


def _build_sarangkot(M):
    B = Batch("valley_sarangkot")
    cx, cy, rx, ry, h = L.SARANGKOT
    seed = 0.7

    K.dome(B, M["hill"], cx, cy, rx, ry, h, z0=0.0, rings=6, seg=24, seed=seed, skirt_z=-2.0)
    K.dome(B, M["hill_dark"], cx - 30.0, cy + 26.0, 58.0, 44.0, 12.0, z0=40.0, rings=4, seg=18, seed=2.2, skirt_z=-2.0)

    # Summit stone platform skirt + flat deck disc
    top_z = h + 0.2
    B.cone((cx, cy, h - 7.5), 13.5, 12.0, 7.7, M["stone"], 12)
    K.disc(B, M["stone"], cx, cy, 12.0, 12.0, top_z + 0.02, n=12)

    # Blocky viewpoint tower
    tx, ty = cx + 2.5, cy - 2.0
    B.box((tx, ty, top_z + 2.4), (4.6, 4.6, 4.8), M["wall_white"])
    B.box((tx, ty, top_z + 5.0), (5.8, 5.8, 0.45), M["timber"])
    for sx in (-2.4, 2.4):
        for sy in (-2.4, 2.4):
            B.box((tx + sx, ty + sy, top_z + 6.6), (0.36, 0.36, 2.8), M["timber"])
    for sy in (-2.4, 2.4):
        B.box((tx, ty + sy, top_z + 6.1), (4.8, 0.22, 0.22), M["timber"])
    for sx in (-2.4, 2.4):
        B.box((tx + sx, ty, top_z + 6.1), (0.22, 4.8, 0.22), M["timber"])
    B.cone((tx, ty, top_z + 8.0), 4.6, 0.0, 2.8, M["roof_red"], 4, 0.785398)

    # Small tea stall
    sx, sy = cx - 5.2, cy + 3.0
    B.box((sx, sy, top_z + 1.5), (4.4, 3.2, 3.0), M["wall_wood"])
    B.box((sx, sy, top_z + 3.15), (5.0, 3.8, 0.35), M["roof_tin"])

    # Flag pole
    fx, fy = cx + 6.8, cy - 5.5
    B.box((fx, fy, top_z + 4.5), (0.24, 0.24, 9.0), M["pole"])
    B.box((fx + 1.5, fy, top_z + 8.1), (3.0, 0.12, 1.7), M["flag_blue"])

    # 10 stepped stone trail boxes zig-zagging down the south slope toward Phewa Lake
    for i in range(10):
        t = 0.20 + i * (0.68 / 9.0)
        py = cy - ry * t
        side = 1.0 if i % 2 == 0 else -1.0
        px = cx + side * 12.0 * (0.55 + 0.45 * (1.0 - t))
        pz = _hill_z(px, py, cx, cy, rx, ry, h, z0=0.0, seed=seed)
        B.box((px, py, pz - 0.6), (5.2, 3.6, 2.2), M["stone"], yaw=18.0 * side)

    # 36 raw slope pines seated cleanly on the wobbled dome, avoiding summit platform
    rng = random.Random(77)
    placed = 0
    while placed < 36:
        ang = rng.uniform(0.0, 2.0 * math.pi)
        t = rng.uniform(0.24, 0.88)
        wob = _dome_wob(ang, seed)
        px = cx + rx * t * wob * math.cos(ang)
        py = cy + ry * t * wob * math.sin(ang)
        if math.hypot(px - cx, py - cy) < 15.0:
            continue
        pz = h * 0.5 * (1.0 + math.cos(math.pi * t)) - 0.2
        K.raw_pine(B, M, px, py, pz, sc=rng.uniform(0.95, 1.55), seed=placed)
        placed += 1

    # 4 raw-blocky paragliders soaring in the lake-facing lee
    gliders = (
        (cx + 28.0, cy - 52.0, 62.0, -28.0, M["flag_red"], M["flag_gold"]),
        (cx + 68.0, cy - 72.0, 52.0, -15.0, M["flag_blue"], M["wall_white"]),
        (cx + 42.0, cy - 92.0, 44.0, -40.0, M["flag_green"], M["flag_gold"]),
        (cx + 88.0, cy - 42.0, 56.0, -20.0, M["flag_orange"], M["wall_white"]),
    )
    for gx, gy, gz, yaw, c0, c1 in gliders:
        K.raw_paraglider(B, M, gx, gy, gz, yaw, c0, c1)

    B.build()


def _build_peace_pagoda(M):
    B = Batch("valley_peace_pagoda")
    cx, cy, rx, ry, h = L.PEACE_PAGODA_HILL
    _, _, grx, gry = L.PEACE_PAGODA_GRASS
    z0 = 0.058
    seed = 3.4

    K.dome(B, M["hill"], cx, cy, rx, ry, h, z0=z0, rings=5, seg=20, seed=seed, skirt_z=-2.0)

    # Two-stage white stupa with stepped dome cones and gold harmika/spire
    z_top = z0 + h
    B.cone((cx, cy, z_top - 10.0), 17.5, 16.5, 10.4, M["wall_white"], 16)
    B.cone((cx, cy, z_top + 0.4), 13.5, 13.2, 2.8, M["wall_white"], 16)
    B.cone((cx, cy, z_top + 3.2), 10.2, 9.8, 2.6, M["wall_white"], 16)
    B.cone((cx, cy, z_top + 5.8), 8.6, 7.6, 3.2, M["wall_white"], 16)
    B.cone((cx, cy, z_top + 9.0), 7.6, 5.4, 2.8, M["wall_white"], 16)
    B.cone((cx, cy, z_top + 11.8), 5.4, 2.6, 1.8, M["wall_white"], 16)
    B.box((cx, cy, z_top + 14.5), (3.4, 3.4, 2.0), M["gold"])
    B.cone((cx, cy, z_top + 15.5), 1.7, 0.7, 4.2, M["gold"], 10)
    B.cone((cx, cy, z_top + 19.7), 0.9, 0.0, 2.6, M["gold"], 10)

    # 4 corner prayer-flag poles on the lower stupa terrace
    flag_mats = (M["flag_red"], M["flag_blue"], M["flag_gold"], M["flag_green"])
    corners = ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
    for (sx, sy), fm in zip(corners, flag_mats):
        px, py = cx + sx * 10.6, cy + sy * 10.6
        B.box((px, py, z_top + 3.4), (0.20, 0.20, 6.0), M["pole"])
        B.box((px + sx * 0.9, py, z_top + 5.8), (1.8, 0.12, 1.1), fm)

    # Simple monastery cube at the east foot on flat grass
    mx, my = cx + 68.0, cy + 16.0
    K.raw_house(B, M, mx, my, 12.0, 8.0, 2, 2.8, M["wall_cream"], M["roof_red"], z0=z0)

    # 22 raw pines around the peninsula
    rng = random.Random(101)
    placed = 0
    while placed < 22:
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = math.sqrt(rng.uniform(0.10, 0.82))
        px = cx + grx * rad * math.cos(ang)
        py = cy + gry * rad * math.sin(ang)
        if math.hypot((px - cx) / rx, (py - cy) / ry) < 0.34:
            continue
        if math.hypot(px - mx, py - my) < 10.5:
            continue
        pz = max(_hill_z(px, py, cx, cy, rx, ry, h, z0=z0, seed=seed) - 0.15, 0.06)
        K.raw_pine(B, M, px, py, pz, sc=rng.uniform(0.90, 1.50), seed=placed)
        placed += 1

    B.build()


def _build_pumdikot(M):
    B = Batch("valley_pumdikot")
    cx, cy, rx, ry, h = L.PUMDIKOT_HILL
    _, _, grx, gry = L.PUMDIKOT_GRASS
    z0 = 0.058
    seed = 1.9

    K.dome(B, M["hill"], cx, cy, rx, ry, h, z0=z0, rings=5, seg=20, seed=seed, skirt_z=-2.0)

    # Stepped summit plinth grounded into hill slope
    z_top = z0 + h
    B.cone((cx, cy, z_top - 8.0), 12.2, 10.8, 8.6, M["stone"], 12)
    p1 = z_top + 0.6
    B.box((cx, cy, p1 + 0.8), (11.6, 10.2, 1.6), M["plinth"])
    B.box((cx, cy, p1 + 2.2), (8.6, 7.6, 1.2), M["stone"])
    sb = p1 + 2.8

    # Blocky seated Shiva silhouette facing +y toward the lake & town
    S = M["statue"]
    B.box((cx, cy, sb + 1.1), (7.6, 4.6, 2.2), S)                  # seated base
    B.box((cx, cy + 0.4, sb + 2.3), (6.0, 3.8, 0.9), S)            # crossed lap
    B.box((cx, cy - 0.1, sb + 5.6), (3.6, 2.4, 5.8), S)            # torso
    B.box((cx, cy - 0.1, sb + 8.1), (5.8, 2.6, 1.8), S)            # shoulders
    B.box((cx, cy, sb + 10.4), (2.2, 2.2, 2.6), S)                 # head
    B.cone((cx, cy - 0.1, sb + 11.7), 0.95, 0.45, 1.4, S, 8)       # topknot

    # Four arms (front pair resting toward knees, rear pair raised)
    for side in (-1.0, 1.0):
        B.box((cx + side * 3.3, cy + 0.2, sb + 6.4), (1.1, 1.2, 3.6), S)
        B.box((cx + side * 2.6, cy + 1.2, sb + 4.4), (2.2, 1.2, 1.0), S)
        B.box((cx + side * 4.1, cy - 0.7, sb + 7.6), (2.4, 1.0, 1.0), S)
        B.box((cx + side * 5.1, cy - 0.7, sb + 9.2), (1.0, 1.0, 2.8), S)

    # Simple cobra hood behind head
    B.box((cx, cy - 1.5, sb + 9.6), (1.1, 0.8, 3.8), S)
    B.box((cx, cy - 1.3, sb + 11.6), (3.4, 0.9, 2.2), S)
    B.box((cx, cy - 1.2, sb + 12.9), (2.2, 0.8, 0.9), S)

    # Blocky trident (trishul) on right side
    tx, ty = cx + 5.9, cy + 0.3
    B.box((tx, ty, sb + 7.6), (0.36, 0.36, 15.2), M["gold"])
    B.box((tx, ty, sb + 13.6), (2.6, 0.36, 0.42), M["gold"])
    B.box((tx, ty, sb + 15.5), (0.38, 0.36, 3.4), M["gold"])
    B.box((tx - 1.15, ty, sb + 14.9), (0.34, 0.34, 2.2), M["gold"])
    B.box((tx + 1.15, ty, sb + 14.9), (0.34, 0.34, 2.2), M["gold"])

    # Small white shrine cube with gold pyramid roof at the east grass foot
    shx, shy = cx + 58.0, cy + 24.0
    B.box((shx, shy, z0 + 0.2), (5.2, 5.2, 0.4), M["plinth"])
    B.box((shx, shy, z0 + 2.0), (4.6, 4.6, 3.2), M["wall_white"])
    B.cone((shx, shy, z0 + 3.6), 3.7, 0.0, 2.4, M["gold"], 4, 0.785398)

    # 18 raw pines snapped cleanly to the hill slope or flat grass
    rng = random.Random(202)
    placed = 0
    while placed < 18:
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = math.sqrt(rng.uniform(0.10, 0.82))
        px = cx + grx * rad * math.cos(ang)
        py = cy + gry * rad * math.sin(ang)
        if math.hypot((px - cx) / rx, (py - cy) / ry) < 0.34:
            continue
        if math.hypot(px - shx, py - shy) < 7.5:
            continue
        pz = max(_hill_z(px, py, cx, cy, rx, ry, h, z0=z0, seed=seed) - 0.15, 0.06)
        K.raw_pine(B, M, px, py, pz, sc=rng.uniform(0.90, 1.45), seed=placed)
        placed += 1

    B.build()


def build(M):
    _build_peninsulas(M)
    _build_sarangkot(M)
    _build_peace_pagoda(M)
    _build_pumdikot(M)
