"""Raw-blocky placeholder airports for the outer Pokhara valley.

Builds both Old Pokhara Airport (Map 2) and Pokhara Intl Airport / POX (Maps 1 & 2)
using flat matte massing from `valley_kit` strictly within `valley_layout` bounds.
"""
import math

from sets import Batch

from . import valley_kit as K, valley_layout as L


def _build_old_airport(B, M):
    z_pad = 0.052
    z_rwy = 0.060
    z_mark = 0.064

    K.quad(B, M["pave_city"], *L.OLD_AIRPORT, z_pad)
    K.quad(B, M["old_runway"], *L.OLD_RUNWAY, z_rwy)

    ox0, oy0, ox1, oy1 = L.OLD_RUNWAY
    ocy = (oy0 + oy1) * 0.5
    # 10 symmetric dashes across [449..583] strictly inside [438..594]
    for i in range(10):
        dx0 = 449.0 + i * 14.0
        K.quad(B, M["mark"], dx0, ocy - 0.6, dx0 + 8.0, ocy + 0.6, z_mark)

    # Small boxy terminal/hangar south of the runway at (516, -142)
    hx, hy = 516.0, -142.0
    hw, hd, hh = 24.0, 12.0, 5.5
    B.box((hx, hy, z_pad + hh * 0.5), (hw, hd, hh), M["wall_tin"])
    B.box((hx, hy, z_pad + hh + 0.25), (hw + 1.0, hd + 1.0, 0.5), M["roof_tin"])
    B.box((hx, hy + hd * 0.5 + 0.05, z_pad + 1.9), (8.0, 0.25, 3.8), M["wall_dark"])

    # Small parked prop aircraft east of the hangar, clear of the runway
    K.raw_aircraft(B, M, 546.0, -142.0, z_pad, 0.0, sc=0.62)


def _build_pox_airport(B, M):
    z_pad = 0.054
    z_conn = 0.060
    z_taxi = 0.062
    z_apron = 0.064
    z_rwy = 0.066
    z_mark = 0.070

    K.quad(B, M["pave_city"], *L.AIRPORT, z_pad)
    K.quad(B, M["runway"], *L.RUNWAY, z_rwy)

    rx0, ry0, rx1, ry1 = L.RUNWAY
    rcx = (rx0 + rx1) * 0.5
    # Threshold bars ("piano keys") at both runway ends
    for off in (-11.0, -6.6, -2.2, 2.2, 6.6, 11.0):
        K.quad(B, M["mark"], rcx + off - 1.0, ry0 + 4.0, rcx + off + 1.0, ry0 + 14.0, z_mark)
        K.quad(B, M["mark"], rcx + off - 1.0, ry1 - 14.0, rcx + off + 1.0, ry1 - 4.0, z_mark)
    # 11 symmetric centreline dashes between the threshold zones
    for i in range(11):
        dy0 = -236.0 + i * 20.0
        K.quad(B, M["mark"], rcx - 0.6, dy0, rcx + 0.6, dy0 + 10.0, z_mark)

    # Parallel taxiway + two runway connector strips (z_conn avoids coplanar overlap)
    K.quad(B, M["runway"], *L.TAXIWAY, z_taxi)
    K.quad(B, M["runway"], 812.0, -170.0, 820.0, -158.0, z_conn)
    K.quad(B, M["runway"], 812.0, -70.0, 820.0, -58.0, z_conn)

    # Apron
    K.quad(B, M["apron"], *L.APRON, z_apron)

    # Boxy terminal, roof slab, dark window band, and two jet-bridge bars reaching north
    tx, ty, tw, td, th = L.TERMINAL
    B.box((tx, ty, z_pad + th * 0.5), (tw, td, th), M["wall_cream"])
    B.box((tx, ty, z_pad + th + 0.4), (tw + 2.0, td + 2.0, 0.8), M["roof_tin"])
    B.box((tx, ty, z_pad + th * 0.56), (tw + 0.3, td + 0.3, 2.4), M["win_dark"])

    ty_north = ty + td * 0.5
    for jx, jlen in ((908.0, 12.0), (932.0, 14.0)):
        B.box((jx, ty_north + jlen * 0.5, 3.6), (2.6, jlen, 2.4), M["wall_tin"])
        B.box((jx, ty_north + jlen - 0.8, z_apron + 1.18), (0.7, 0.7, 2.36), M["pole"])

    # Control tower: square shaft, flared octagonal cab frustum, red roof cone, mast
    wx, wy = L.TOWER
    shaft_h = 22.0
    cab_h = 3.6
    roof_h = 2.2
    oct_rot = math.pi / 8.0
    B.box((wx, wy, z_apron + shaft_h * 0.5), (4.6, 4.6, shaft_h), M["wall_white"])
    B.cone((wx, wy, z_apron + shaft_h), 3.6, 4.9, cab_h, M["win_dark"], 8, oct_rot)
    B.cone((wx, wy, z_apron + shaft_h + cab_h), 5.3, 0.0, roof_h, M["roof_red"], 8, oct_rot)
    B.box((wx, wy, z_apron + shaft_h + cab_h + roof_h + 2.55), (0.35, 0.35, 5.5), M["pole"])

    # Hangar row: 26 x 18 x 8.0 tin sheds with dark door faces toward the apron
    for hx, hy in L.HANGARS:
        B.box((hx, hy, z_pad + 4.0), (26.0, 18.0, 8.0), M["wall_tin"])
        B.box((hx, hy, z_pad + 8.3), (27.2, 19.2, 0.6), M["roof_tin"])
        B.box((hx, hy + 9.05, z_pad + 3.1), (18.0, 0.25, 6.2), M["wall_dark"])

    # Parked ATR aircraft: two on apron, one holding on runway centerline
    K.raw_aircraft(B, M, 864.0, -30.0, z_apron, 15.0, 1.0)
    K.raw_aircraft(B, M, 904.0, -34.0, z_apron, -8.0, 0.82)
    K.raw_aircraft(B, M, 795.0, -214.0, z_rwy, 0.0, 0.9)

    # Windsock pole + red block
    px, py = 824.0, -8.0
    B.box((px, py, z_pad + 3.0), (0.24, 0.24, 6.0), M["pole"])
    B.box((px + 1.1, py, z_pad + 5.65), (2.2, 0.55, 0.55), M["flag_red"])


def build(M):
    B = Batch("valley_airport")
    _build_old_airport(B, M)
    _build_pox_airport(B, M)
    B.build()
