"""Raw-blocky city center, north-valley landmarks, and east-shore embankment."""
import math
import random

from sets import Batch, plane

from . import valley_kit as K, valley_layout as L


def _build_special_block(B, M, kind, x0, y0, x1, y1):
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    z0 = 0.062

    if kind == "spawn_lobby":
        K.quad(B, M["zone_lobby"], x0, y0, x1, y1, z0)
        # Blocky welcome arch + kiosk behind it.
        B.box((cx - 5.2, cy - 2.0, z0 + 3.0), (2.4, 3.0, 6.0), M["wall_white"])
        B.box((cx + 5.2, cy - 2.0, z0 + 3.0), (2.4, 3.0, 6.0), M["wall_white"])
        B.box((cx, cy - 2.0, z0 + 6.7), (13.4, 3.8, 1.4), M["wall_white"])
        B.box((cx, cy - 2.0, z0 + 7.8), (15.0, 4.8, 0.8), M["roof_gold"])
        B.cone((cx, cy - 2.0, z0 + 8.2), 5.0, 0.0, 2.2, M["roof_gold"], 4, 0.785398)
        B.box((cx, cy + 7.2, z0 + 2.0), (10.0, 5.5, 4.0), M["wall_white"])
        B.box((cx, cy + 7.2, z0 + 4.3), (11.2, 6.5, 0.6), M["roof_gold"])
    elif kind == "bike_car_rental":
        K.quad(B, M["zone_rental"], x0, y0, x1, y1, z0)
        # Open boxy canopy supported by four corner posts.
        can_y = cy + 4.0
        for dx in (-10.5, 10.5):
            for dy in (-4.2, 4.2):
                B.box((cx + dx, can_y + dy, z0 + 2.05), (0.6, 0.6, 4.1), M["pole"])
        B.box((cx, can_y, z0 + 4.4), (24.0, 11.0, 0.6), M["roof_blue"])
        # Four tiny blocky vehicles lined up in front of the canopy.
        veh_cols = (M["bus_red"], M["bus_blue"], M["bus_green"], M["wall_white"])
        for i, col in enumerate(veh_cols):
            vx = cx - 9.0 + i * 6.0
            vy = cy - 5.5
            B.box((vx, vy, z0 + 0.75), (2.6, 5.0, 1.5), col)
            B.box((vx, vy + 0.3, z0 + 1.95), (2.2, 2.6, 0.9), M["wall_white"])
    elif kind == "chipledhunga_market":
        K.quad(B, M["zone_market"], x0, y0, x1, y1, z0)
        # Blocky market hall on north half + low fountain plinth disc on south half.
        B.box((cx, cy + 5.5, z0 + 3.2), (24.0, 10.0, 6.4), M["wall_cream"])
        B.box((cx, cy + 5.5, z0 + 6.75), (25.6, 11.4, 0.7), M["roof_tile"])
        B.cone((cx, cy - 6.5, z0), 4.6, 4.6, 0.55, M["plinth"], 16)
        K.disc(B, M["water_city"], cx, cy - 6.5, 3.8, 3.8, z0 + 0.57, n=16)
        B.box((cx, cy - 6.5, z0 + 1.15), (1.0, 1.0, 1.2), M["plinth"])


def _build_city_blocks(B, M, rng):
    old_walls = (M["wall_brick"], M["wall_wood"])
    std_walls = (
        M["wall_cream"],
        M["wall_ochre"],
        M["wall_teal"],
        M["wall_rose"],
        M["wall_white"],
        M["wall_sand"],
    )
    std_roofs = (
        M["roof_slate"],
        M["roof_tile"],
        M["roof_tin"],
        M["roof_blue"],
    )

    for ci, (x0, x1) in enumerate(L.CITY_COLS):
        bw = x1 - x0
        for ri, (y0, y1) in enumerate(L.CITY_ROWS):
            bd = y1 - y0
            key = (ci, ri)
            special = L.CITY_SPECIAL_BLOCKS.get(key)
            if special is not None:
                _build_special_block(B, M, special, x0, y0, x1, y1)
                continue

            if key in L.OLD_BAZAAR_BLOCKS:
                # Dense 3x2 narrow raw-blocky bazaar houses.
                cols_n, rows_n = 3, 2
                cw = (bw - 4.0) / cols_n
                cd = (bd - 4.0) / rows_n
                for gx in range(cols_n):
                    for gy in range(rows_n):
                        hx = x0 + 2.0 + (gx + 0.5) * cw + rng.uniform(-0.4, 0.4)
                        hy = y0 + 2.0 + (gy + 0.5) * cd + rng.uniform(-0.4, 0.4)
                        w = rng.uniform(7.2, 9.4)
                        d = rng.uniform(8.2, 10.6)
                        floors = rng.randint(2, 3)
                        fh = rng.uniform(2.7, 3.1)
                        K.raw_house(B, M, hx, hy, w, d, floors, fh, rng.choice(old_walls), M["roof_tile"], z0=0.06)
            else:
                # Standard 2x2 raw-blocky city houses with occasional pine gaps.
                cols_n, rows_n = 2, 2
                cw = (bw - 4.0) / cols_n
                cd = (bd - 4.0) / rows_n
                for gx in range(cols_n):
                    for gy in range(rows_n):
                        hx = x0 + 2.0 + (gx + 0.5) * cw + rng.uniform(-0.6, 0.6)
                        hy = y0 + 2.0 + (gy + 0.5) * cd + rng.uniform(-0.5, 0.5)
                        if rng.random() < 0.14:
                            K.raw_pine(B, M, hx, hy, 0.06, sc=rng.uniform(0.95, 1.4), seed=ci * 13 + ri * 7 + gx * 3 + gy)
                        else:
                            w = rng.uniform(9.0, 12.6)
                            d = rng.uniform(7.5, 9.8)
                            floors = rng.randint(2, 4)
                            fh = rng.uniform(2.8, 3.2)
                            K.raw_house(B, M, hx, hy, w, d, floors, fh, rng.choice(std_walls), rng.choice(std_roofs), z0=0.06)


def _build_north_hills(B, M):
    bx, by, brx, bry, bh = L.BINDHYABASINI
    z0 = 0.0
    K.dome(B, M["hill"], bx, by, brx, bry, bh, z0=z0, rings=5, seg=18, seed=1.1, skirt_z=-0.5)
    K.raw_pagoda(B, M, bx, by, z0 + bh, 1.0, M["roof_red"], M["gold"])

    # Four raw stair step boxes descending the south slope.
    for i in range(4):
        t = 0.30 + i * 0.17
        sy = by - bry * t
        z_surf = z0 + bh * 0.5 * (1.0 + math.cos(math.pi * t))
        B.box((bx, sy, z_surf - 1.4), (6.4, 7.2, 4.0), M["stone"])

    # Six raw flag poles arranged around the summit (avoiding due south stair axis).
    flag_cols = (
        M["flag_red"],
        M["flag_blue"],
        M["flag_gold"],
        M["flag_green"],
        M["flag_orange"],
        M["flag_red"],
    )
    pole_t = 0.28
    pole_z = z0 + bh * 0.5 * (1.0 + math.cos(math.pi * pole_t))
    for i, fcol in enumerate(flag_cols):
        ang = 2.0 * math.pi * i / len(flag_cols)
        fx = bx + brx * pole_t * math.cos(ang)
        fy = by + bry * pole_t * math.sin(ang)
        B.box((fx, fy, pole_z + 2.8), (0.28, 0.28, 6.4), M["pole"])
        B.box((fx + 1.0, fy, pole_z + 5.2), (1.8, 0.14, 1.1), fcol)

    kx, ky, krx, kry, kh = L.KAHUN_DANDA
    K.dome(B, M["hill_dark"], kx, ky, krx, kry, kh, z0=0.0, rings=6, seg=20, seed=2.3, skirt_z=-0.5)


def build(M):
    """Build raw-blocky valley land slabs, east shore, city center, north hills, and bus park."""
    rng = random.Random(2026)

    plane("valley_land_east", *L.LAND_EAST[:4], L.LAND_EAST[4], M["grass"])
    plane("valley_land_north", *L.LAND_NORTH[:4], L.LAND_NORTH[4], M["grass"])

    shore = Batch("valley_shore")
    shore.box((358.5, -140.0, 0.3), (3.0, 256.0, 0.7), M["stone"])
    shore.box((362.0, -140.0, 0.47), (2.4, 256.0, 0.10), M["grass"])
    shore.build()

    city = Batch("valley_city")
    K.quad(city, M["pave_city"], *L.CITY_SLAB, 0.052)

    # Road grid between CITY_COLS (vertical) and CITY_ROWS (horizontal).
    cx0, cy0, cx1, cy1 = L.CITY_SLAB
    for i in range(len(L.CITY_COLS) - 1):
        K.quad(city, M["road"], L.CITY_COLS[i][1], cy0, L.CITY_COLS[i + 1][0], cy1, 0.056)
    for j in range(len(L.CITY_ROWS) - 1):
        K.quad(city, M["road"], cx0, L.CITY_ROWS[j][1], cx1, L.CITY_ROWS[j + 1][0], 0.058)

    # Main avenue and dashed centreline stopping before Prithvi Chowk.
    ax0, ay0, ax1, ay1 = L.AVENUE
    pcx, pcy, pr = L.PRITHVI_CHOWK
    K.quad(city, M["road"], ax0, ay0, ax1, ay1, 0.060)
    mid_y = 0.5 * (ay0 + ay1)
    dx = ax0 + 4.0
    stop_x = pcx - pr - 2.0
    while dx + 6.0 <= stop_x:
        K.quad(city, M["mark"], dx, mid_y - 0.22, dx + 6.0, mid_y + 0.22, 0.063)
        dx += 12.0

    # Prithvi Chowk roundabout.
    K.disc(city, M["road"], pcx, pcy, pr, pr, 0.062, n=24)
    city.cone((pcx, pcy, 0.062), pr * 0.42, pr * 0.42, 0.078, M["stone"], sides=20)
    city.box((pcx, pcy, 0.14 + 1.4), (3.2, 3.2, 2.8), M["plinth"])

    # Highway corridors.
    K.quad(city, M["highway"], *L.HIGHWAY_BAGLUNG, 0.056)
    K.quad(city, M["highway"], *L.HIGHWAY_SYANGJA, 0.056)
    for i, seg in enumerate(L.HIGHWAY_KATHMANDU):
        K.quad(city, M["highway"], *seg, 0.056 + 0.0004 * i)

    _build_city_blocks(city, M, rng)
    _build_north_hills(city, M)
    city.build()

    bp = Batch("valley_buspark")
    K.quad(bp, M["pave_city"], *L.BUS_PARK, 0.056)
    K.quad(bp, M["road"], 598.0, 232.0, 604.0, 252.0, 0.058)
    bus_cols = (M["bus_red"], M["bus_blue"], M["bus_green"])
    for i in range(6):
        K.raw_bus(bp, M, 587.0 + i * 7.5, 282.0, 0.056, 0.0, bus_cols[i % len(bus_cols)])
    bp.box((590.0, 260.0, 0.056 + 1.6), (14.0, 5.0, 3.2), M["wall_tin"])
    bp.box((590.0, 260.0, 0.056 + 3.4), (15.4, 6.4, 0.4), M["roof_tin"])
    bp.build()
