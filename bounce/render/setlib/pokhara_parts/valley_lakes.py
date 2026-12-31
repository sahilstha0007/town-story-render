"""Raw-blocky east lakes (Begnas & Rupa), patchwork fields, pines, and shore boulders."""
import math
import random

from sets import Batch

from . import valley_kit as K, valley_layout as L

_RECT_PAD = 4.0
_FIELDS = (
    (1045.0, 10.0, 68.0, 38.0),
    (725.0, 160.0, 50.0, 36.0),
    (1040.0, 325.0, 76.0, 44.0),
    (1255.0, 36.0, 82.0, 46.0),
    (745.0, 330.0, 56.0, 40.0),
    (1245.0, 340.0, 64.0, 38.0),
)
_FIELD_MATS = ("field_a", "field_b", "field_c")
_BOAT_SLOTS = (
    (-0.34, -0.18, 22.0, "flag_red"),
    (0.12, 0.20, -18.0, "flag_gold"),
    (0.38, -0.14, 140.0, "flag_blue"),
)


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


def build(M):
    land_z = L.LAND_EAST[4]

    Bl = Batch("valley_lakes")
    for cx, cy, rx, ry, ph in (L.BEGNAS, L.RUPA):
        K.disc(Bl, M["sand"], cx, cy, rx + L.LAKE_SAND_PAD, ry + L.LAKE_SAND_PAD, 0.066, n=22, wob=0.07, phase=ph)
        K.disc(Bl, M["lake"], cx, cy, rx, ry, 0.080, n=22, wob=0.07, phase=ph)
        K.disc(
            Bl,
            M["lake_glint"],
            cx - rx * 0.18,
            cy + ry * 0.12,
            rx * 0.55,
            ry * 0.42,
            0.084,
            n=14,
            wob=0.10,
            phase=ph + 1.0,
        )
        for dx, dy, yaw, col in _BOAT_SLOTS:
            K.raw_boat(Bl, M, cx + dx * rx, cy + dy * ry, 0.04, yaw, M[col])
    Bl.build()

    Bg = Batch("valley_greenery")
    for i, (cx, cy, w, d) in enumerate(_FIELDS):
        x0, y0, x1, y1 = cx - w / 2.0, cy - d / 2.0, cx + w / 2.0, cy + d / 2.0
        if _rect_blocked(x0, y0, x1, y1):
            continue
        K.quad(Bg, M[_FIELD_MATS[i % len(_FIELD_MATS)]], x0, y0, x1, y1, 0.050)

    rng = random.Random(404)
    placed = 0
    attempts = 0
    while placed < 140 and attempts < 800:
        attempts += 1
        x = rng.uniform(366.0, 1520.0)
        y = rng.uniform(-500.0, 415.0)
        if x > 1300.0 and y > 20.0:
            continue
        if blocked(x, y):
            continue
        K.raw_pine(Bg, M, x, y, land_z, sc=rng.uniform(0.9, 1.55), seed=placed)
        placed += 1

    for li, (cx, cy, rx, ry, ph) in enumerate((L.BEGNAS, L.RUPA)):
        for i in range(14):
            a = 2.0 * math.pi * i / 14.0 + li * 0.23
            wob = 1.0 + 0.07 * math.sin(3.0 * a + ph) + 0.042 * math.cos(2.0 * a - ph)
            pad = rng.uniform(4.5, 9.5)
            scale = max(1.0, wob)
            px = cx + ((rx + L.LAKE_SAND_PAD) * scale + pad) * math.cos(a)
            py = cy + ((ry + L.LAKE_SAND_PAD) * scale + pad) * math.sin(a)
            if blocked(px, py):
                continue
            K.raw_pine(Bg, M, px, py, land_z, sc=rng.uniform(0.95, 1.45), seed=200 + li * 14 + i)

    for i in range(18):
        y = -24.0 - i * 25.0 + rng.uniform(-6.0, 6.0)
        x = 363.0 + rng.uniform(-1.5, 2.5)
        K.dome(
            Bg,
            M["cliff"],
            x,
            y,
            rng.uniform(1.8, 3.8),
            rng.uniform(1.6, 3.4),
            rng.uniform(1.0, 2.6),
            z0=0.05,
            rings=2,
            seg=6,
            seed=i * 1.1,
        )
    Bg.build()
