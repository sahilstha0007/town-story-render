"""Raw-blocky Seti River gorge, bridges, zipline pads, Devi's Falls & Gupteshwor Cave."""
import math

from sets import Batch
from . import valley_kit as K, valley_layout as L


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
    # right = normalize(axis x ref)
    bx, by, bz = ay * rz - az * ry, az * rx - ax * rz, ax * ry - ay * rx
    bl = math.sqrt(bx * bx + by * by + bz * bz)
    bx, by, bz = bx / bl, by / bl, bz / bl
    # up = right x axis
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


def _build_river(B, M):
    bw = L.RIVER_BANK_W
    z_water = 0.070
    z_edge = 0.075
    z_lip = 0.90
    z_drop = -0.35

    y_north = L.RIVER_Y1
    idx = 0
    while y_north > L.RIVER_Y0:
        y_south = max(L.RIVER_Y0, y_north - L.RIVER_STEP)
        xa, ha = L.river_x(y_south), L.river_half(y_south)
        xb, hb = L.river_x(y_north), L.river_half(y_north)

        # Flat dark water strip
        _quad3d(
            B, M["river"],
            (xa - ha, y_south, z_water),
            (xa + ha, y_south, z_water),
            (xb + hb, y_north, z_water),
            (xb - hb, y_north, z_water),
        )
        # West & east sloped cliff-lip banks
        _quad3d(
            B, M["cliff"],
            (xa - ha - bw, y_south, z_lip),
            (xa - ha, y_south, z_edge),
            (xb - hb, y_north, z_edge),
            (xb - hb - bw, y_north, z_lip),
        )
        _quad3d(
            B, M["cliff"],
            (xa + ha, y_south, z_edge),
            (xa + ha + bw, y_south, z_lip),
            (xb + hb + bw, y_north, z_lip),
            (xb + hb, y_north, z_edge),
        )
        # West & east vertical dark cliff drop faces
        _quad3d(
            B, M["cliff_face"],
            (xa - ha - bw, y_south, z_drop),
            (xa - ha - bw, y_south, z_lip),
            (xb - hb - bw, y_north, z_lip),
            (xb - hb - bw, y_north, z_drop),
        )
        _quad3d(
            B, M["cliff_face"],
            (xa + ha + bw, y_south, z_lip),
            (xa + ha + bw, y_south, z_drop),
            (xb + hb + bw, y_north, z_drop),
            (xb + hb + bw, y_north, z_lip),
        )
        # Simple white-water foam block every 30 m
        if idx % 3 == 0:
            ym = 0.5 * (y_south + y_north)
            xm, hm = L.river_x(ym), L.river_half(ym)
            off = 0.22 * hm * (1.0 if (idx // 3) % 2 == 0 else -1.0)
            B.box((xm + off, ym, 0.076), (hm * 0.9, 2.6, 0.03), M["foam"])

        y_north = y_south
        idx += 1


def _build_road_bridge(B, M):
    by = L.ROAD_BRIDGE_Y
    bx, bh = L.river_x(by), L.river_half(by)
    B.box((bx, by, 1.15), (30.0, 12.0, 0.45), M["road"])
    for sy in (-5.8, 5.8):
        B.box((bx, by + sy, 1.90), (30.0, 0.40, 1.05), M["bridge_rail"])
    for side in (-1.0, 1.0):
        B.box((bx + side * (bh + 1.4), by, 0.2875), (2.2, 10.6, 1.275), M["stone"])


def _build_foot_bridge(B, M):
    fy = L.FOOT_BRIDGE_Y
    xc = L.river_x(fy)
    B.box((xc, fy, 0.85), (30.0, 3.2, 0.35), M["timber"])
    for sy in (-1.48, 1.48):
        B.box((xc, fy + sy, 1.50), (30.0, 0.24, 0.95), M["bridge_rail"])

    pylon_h = 7.5
    for side in (-1.0, 1.0):
        px = xc + side * 12.0
        for sy in (-1.5, 1.5):
            B.box((px, fy + sy, pylon_h * 0.5), (0.75, 0.75, pylon_h), M["pole"])
        B.box((px, fy, pylon_h - 0.325), (0.75, 3.75, 0.65), M["pole"])
        _bar(B, M["pole"], (px, fy, pylon_h - 0.2), (xc, fy, 1.05), w=0.22, h=0.22)

    # Zipline anchor pads set back on the banks north of the bridge (y = -84)
    zy = -84.0
    zx, zh = L.river_x(zy), L.river_half(zy)
    pad_off = zh + L.RIVER_BANK_W + 4.0
    for side in (-1.0, 1.0):
        ax = zx + side * pad_off
        B.box((ax, zy, 0.205), (4.2, 4.2, 0.32), M["zone_market"])
        B.box((ax, zy, 1.46), (0.70, 0.70, 2.20), M["pole"])


def _build_devis_falls(B, M):
    dy = L.DEVIS_FALLS_Y
    dx = L.river_x(dy)
    K.disc(B, M["pool"], dx, dy, 8.8, 7.2, 0.085, n=16, wob=0.06, phase=0.8)
    B.box((dx, dy + 3.2, 1.95), (8.2, 1.1, 3.8), M["fall"])
    B.box((dx, dy + 4.8, 2.10), (13.5, 2.6, 4.3), M["cliff"])
    for ox, oy, rx, ry, h, seed in (
        (-7.5, 3.6, 3.8, 3.2, 4.4, 0.4),
        (7.6, 3.2, 4.0, 3.4, 4.6, 1.7),
        (-7.2, -3.4, 3.2, 2.8, 2.6, 2.9),
        (7.4, -3.0, 3.0, 2.6, 2.4, 4.1),
    ):
        K.dome(B, M["cliff"], dx + ox, dy + oy, rx, ry, h, z0=0.0, rings=3, seg=10, seed=seed, skirt_z=-0.2)
    return dx, dy


def _build_gupteshwor_cave(B, M, dx, dy):
    gx = dx + L.GUPTESHWOR_OFFSET[0]
    gy = dy + L.GUPTESHWOR_OFFSET[1]
    K.dome(B, M["cliff"], gx, gy, 11.5, 9.5, 10.5, z0=0.0, rings=4, seg=14, seed=1.9, skirt_z=-0.2)
    B.box((gx, gy - 7.4, 2.10), (5.2, 4.6, 4.2), M["cave"])
    B.box((gx, gy - 12.2, 0.195), (14.5, 11.0, 0.30), M["plinth"])

    # Small white boxy shrine with gold pyramid cone
    sx, sy = gx - 4.4, gy - 13.0
    z_plinth_top = 0.345
    B.box((sx, sy, z_plinth_top + 1.6), (3.4, 3.4, 3.2), M["wall_white"])
    B.cone((sx, sy, z_plinth_top + 3.2), 2.55, 0.0, 2.8, M["gold"], sides=4, rot=0.785398)

    # Flag pole and red flag box
    px, py = gx + 4.8, gy - 13.0
    B.box((px, py, z_plinth_top + 3.2), (0.20, 0.20, 6.4), M["pole"])
    B.box((px + 0.95, py, 6.10), (1.70, 0.12, 1.00), M["flag_red"])


def build(M):
    B = Batch("valley_seti")
    _build_river(B, M)
    _build_road_bridge(B, M)
    _build_foot_bridge(B, M)
    dx, dy = _build_devis_falls(B, M)
    _build_gupteshwor_cave(B, M, dx, dy)
    B.build()
