"""Pure-Python layout spec for the raw-blocky outer Pokhara valley (no bpy).

Single source of truth shared by `pokhara_parts/valley_*.py` and
`tests/test_pokhara_valley.py`. Assembles every unbuilt landmark from the two
uploaded Pokhara sketch maps around the already-organized `pokhara` town,
Lakeside shop street, Phewa Lake, Tal Barahi island, and 3D Himalaya massif
without modifying or overlapping any of them.

World coordinates: x east, y inland (+y behind town) / -y lake side, z up.
Note on orientation: the existing organized `pokhara` set places Phewa Lake and
the 3D Machhapuchhre massif on -y so the town hero camera looks across the lake
to Tal Barahi + Machhapuchhre. We preserve that untouched; outer-valley zones
wrap east (+x), west (-x), and lake-south (-y) around it matching the sketch
map adjacency.
"""
import math

# ---- Already-organized zones (read-only bounds; never place valley blocks here)
TOWN_BOUNDS = (-180.0, -12.0, 180.0, 260.0)
DISTRICT_BOUNDS = (180.0, -12.0, 360.0, 88.0)
TAL_BARAHI = (-40.0, -95.0, 15.0)  # (cx, cy, clear_radius)
HERO_EYE = (0.0, -9.0)
JETTY_EYE = (-75.0, -9.0)
JETTY_LOOK = (-85.0, -44.0)
HERO_LOOK = (-40.0, -95.0)
EAST_HILLS_MIN_X = 1260.0  # pokhara.py east valley_hills start at x=1385, rx=125 -> 1260

# ---- Valley floor land slabs
LAND_EAST = (360.0, -520.0, 1560.0, 430.0, 0.045)   # (x0, y0, x1, y1, z)
LAND_NORTH = (180.0, 88.0, 360.0, 430.0, 0.045)     # behind shop-street district

# ---- Main avenue, roundabout hub & highway corridors (from Map 2)
AVENUE = (360.0, 42.0, 732.0, 54.0)                 # district road y=48 east across Seti bridge
PRITHVI_CHOWK = (626.0, 48.0, 13.0)                 # (cx, cy, radius) east of city, west of Seti
HIGHWAY_BAGLUNG = (402.0, 236.0, 412.0, 420.0)      # north corridor past city (west of Bindhyabasini)
HIGHWAY_SYANGJA = (622.0, -510.0, 632.0, 35.0)      # south corridor past Old Airport & Devi's Falls
HIGHWAY_KATHMANDU = (                               # Prithvi Hwy east past POX, between Begnas & Rupa
    (732.0, 44.0, 1026.0, 52.0),
    (1018.0, 44.0, 1026.0, 185.0),
    (1018.0, 177.0, 1350.0, 185.0),
)

# ---- Pokhara City Center (5x6 grid split cleanly around Avenue y=42..54)
CITY_SLAB = (372.0, 6.0, 606.0, 238.0)
CITY_COLS = (
    (380.0, 418.0),
    (424.0, 462.0),
    (468.0, 506.0),
    (512.0, 550.0),
    (556.0, 594.0),
)
CITY_ROWS = (
    (10.0, 38.0),    # row 0: south of Avenue
    (58.0, 88.0),    # row 1: north of Avenue
    (94.0, 124.0),   # row 2
    (130.0, 160.0),  # row 3: Spawn Lobby, Bike/Car Rental, Chipledhunga Market
    (166.0, 196.0),  # row 4
    (202.0, 232.0),  # row 5
)
CITY_SPECIAL_BLOCKS = {
    (0, 3): "spawn_lobby",
    (1, 3): "bike_car_rental",
    (2, 3): "chipledhunga_market",
}
OLD_BAZAAR_BLOCKS = frozenset(((0, 1), (1, 1), (0, 2), (1, 2)))

# ---- North-of-city landmarks
BINDHYABASINI = (510.0, 290.0, 50.0, 36.0, 20.0)    # (cx, cy, rx, ry, h)
BUS_PARK = (578.0, 250.0, 636.0, 298.0)             # moved cleanly west of Seti bank
KAHUN_DANDA = (920.0, 355.0, 135.0, 62.0, 64.0)     # Map 2 NE ridge behind Bindhyabasini

# ---- Seti River Gorge (north-south ravine separating city from POX airport)
RIVER_Y0, RIVER_Y1, RIVER_STEP = -520.0, 340.0, 10.0
RIVER_BANK_W = 4.5
ROAD_BRIDGE_Y = 48.0
FOOT_BRIDGE_Y = -92.0
DEVIS_FALLS_Y = -196.0
GUPTESHWOR_OFFSET = (-18.0, -26.0)                  # offset from (river_x(DEVIS_FALLS_Y), DEVIS_FALLS_Y)


def river_x(y):
    """Seti River gorge centerline x(y). Guaranteed bank envelope within [655.9, 724.1]."""
    return 690.0 + 17.0 * math.sin(y / 58.0) + 6.0 * math.sin(y / 21.0 + 1.3)


def river_half(y):
    """Half-width of the water channel (excluding the 4.5 m cliff banks on each side)."""
    return 5.2 + 1.4 * math.sin(y / 33.0 + 0.5)


# ---- Old Pokhara Airport (Map 2: south of New Road, west of Syangja highway)
OLD_AIRPORT = (420.0, -165.0, 610.0, -55.0)
OLD_RUNWAY = (438.0, -124.0, 594.0, -96.0)

# ---- Pokhara Intl Airport (POX, east of Seti gorge)
AIRPORT = (736.0, -270.0, 1010.0, 16.0)
RUNWAY = (778.0, -258.0, 812.0, -4.0)
TAXIWAY = (818.0, -200.0, 832.0, -20.0)
APRON = (832.0, -60.0, 968.0, -10.0)
TERMINAL = (920.0, -62.0, 46.0, 12.0, 9.0)          # (cx, cy, w, d, h)
TOWER = (964.0, -38.0)
HANGARS = ((886.0, -104.0), (932.0, -104.0))        # row of hangars per Map 1

# ---- West lake hills & peninsulas
SARANGKOT = (-382.0, 58.0, 96.0, 76.0, 68.0)        # (cx, cy, rx, ry, h)
PEACE_PAGODA_PENINSULA = (-560.0, -150.0, 96.0, 78.0)   # outer sand ellipse (cx, cy, rx, ry)
PEACE_PAGODA_GRASS = (-560.0, -150.0, 88.0, 70.0)
PEACE_PAGODA_HILL = (-560.0, -150.0, 62.0, 50.0, 28.0)
PUMDIKOT_PENINSULA = (-238.0, -255.0, 78.0, 64.0)
PUMDIKOT_GRASS = (-238.0, -255.0, 70.0, 56.0)
PUMDIKOT_HILL = (-238.0, -255.0, 58.0, 46.0, 34.0)

# ---- East lakes (Begnas & Rupa, separated cleanly from POX, highway & east hills)
BEGNAS = (1120.0, 108.0, 80.0, 46.0, 0.4)           # (cx, cy, rx, ry, phase)
RUPA = (1192.0, 244.0, 62.0, 34.0, 2.1)
LAKE_SAND_PAD = 6.0

LAKE_ELLIPSES = (
    (BEGNAS[0], BEGNAS[1], BEGNAS[2] + LAKE_SAND_PAD, BEGNAS[3] + LAKE_SAND_PAD),
    (RUPA[0], RUPA[1], RUPA[2] + LAKE_SAND_PAD, RUPA[3] + LAKE_SAND_PAD),
)

# ---- Bounds map used by scatter filters and pure-Python layout tests
LANDMARK_BOUNDS = {
    "city": CITY_SLAB,
    "bus_park": BUS_PARK,
    "bindhyabasini": (
        BINDHYABASINI[0] - BINDHYABASINI[2],
        BINDHYABASINI[1] - BINDHYABASINI[3],
        BINDHYABASINI[0] + BINDHYABASINI[2],
        BINDHYABASINI[1] + BINDHYABASINI[3],
    ),
    "prithvi_chowk": (
        PRITHVI_CHOWK[0] - PRITHVI_CHOWK[2],
        PRITHVI_CHOWK[1] - PRITHVI_CHOWK[2],
        PRITHVI_CHOWK[0] + PRITHVI_CHOWK[2],
        PRITHVI_CHOWK[1] + PRITHVI_CHOWK[2],
    ),
    "old_airport": OLD_AIRPORT,
    "airport": AIRPORT,
    "kahun_danda": (
        KAHUN_DANDA[0] - KAHUN_DANDA[2],
        KAHUN_DANDA[1] - KAHUN_DANDA[3],
        KAHUN_DANDA[0] + KAHUN_DANDA[2],
        KAHUN_DANDA[1] + KAHUN_DANDA[3],
    ),
    "begnas": (
        BEGNAS[0] - BEGNAS[2] - LAKE_SAND_PAD,
        BEGNAS[1] - BEGNAS[3] - LAKE_SAND_PAD,
        BEGNAS[0] + BEGNAS[2] + LAKE_SAND_PAD,
        BEGNAS[1] + BEGNAS[3] + LAKE_SAND_PAD,
    ),
    "rupa": (
        RUPA[0] - RUPA[2] - LAKE_SAND_PAD,
        RUPA[1] - RUPA[3] - LAKE_SAND_PAD,
        RUPA[0] + RUPA[2] + LAKE_SAND_PAD,
        RUPA[1] + RUPA[3] + LAKE_SAND_PAD,
    ),
    "sarangkot": (
        SARANGKOT[0] - SARANGKOT[2],
        SARANGKOT[1] - SARANGKOT[3],
        SARANGKOT[0] + SARANGKOT[2],
        SARANGKOT[1] + SARANGKOT[3],
    ),
    "peace_pagoda": (
        PEACE_PAGODA_PENINSULA[0] - PEACE_PAGODA_PENINSULA[2],
        PEACE_PAGODA_PENINSULA[1] - PEACE_PAGODA_PENINSULA[3],
        PEACE_PAGODA_PENINSULA[0] + PEACE_PAGODA_PENINSULA[2],
        PEACE_PAGODA_PENINSULA[1] + PEACE_PAGODA_PENINSULA[3],
    ),
    "pumdikot": (
        PUMDIKOT_PENINSULA[0] - PUMDIKOT_PENINSULA[2],
        PUMDIKOT_PENINSULA[1] - PUMDIKOT_PENINSULA[3],
        PUMDIKOT_PENINSULA[0] + PUMDIKOT_PENINSULA[2],
        PUMDIKOT_PENINSULA[1] + PUMDIKOT_PENINSULA[3],
    ),
}


def in_ellipse(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0


def in_rect(x, y, rect, pad=0.0):
    x0, y0, x1, y1 = rect
    return (x0 - pad) <= x <= (x1 + pad) and (y0 - pad) <= y <= (y1 + pad)


def in_east_lake(x, y, pad=0.0):
    return any(in_ellipse(x, y, cx, cy, rx + pad, ry + pad) for cx, cy, rx, ry in LAKE_ELLIPSES)


def in_river(x, y, pad=RIVER_BANK_W + 4.0):
    if y < RIVER_Y0 or y > RIVER_Y1:
        return False
    return abs(x - river_x(y)) <= (river_half(y) + pad)

def subdivide_face(pts, target=0.6, max_n=24):
    """Split a quad/triangle face into smaller faces with edges <= ~target (pure Python)."""
    n = len(pts)
    if n == 4:
        p0, p1, p2, p3 = pts

        def dist(a, b):
            return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

        def lerp(a, b, t):
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                    a[2] + (b[2] - a[2]) * t)

        nu = max(1, min(max_n, int(math.ceil(max(dist(p0, p1), dist(p3, p2)) / target))))
        nv = max(1, min(max_n, int(math.ceil(max(dist(p0, p3), dist(p1, p2)) / target))))
        if nu == 1 and nv == 1:
            return [list(pts)]
        grid = []
        for i in range(nu + 1):
            a, b = lerp(p0, p1, i / nu), lerp(p3, p2, i / nu)
            grid.append([lerp(a, b, j / nv) for j in range(nv + 1)])
        out = []
        for i in range(nu):
            gi, gi1 = grid[i], grid[i + 1]
            for j in range(nv):
                out.append([gi[j], gi1[j], gi1[j + 1], gi[j + 1]])
        return out
    if n == 3:
        p0, p1, p2 = pts

        def dist(a, b):
            return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

        nseg = max(1, min(max_n, int(math.ceil(
            max(dist(p0, p1), dist(p1, p2), dist(p2, p0)) / target))))
        if nseg == 1:
            return [list(pts)]
        cache = {}

        def P(i, j):
            key = (i, j)
            if key not in cache:
                u, v = i / nseg, j / nseg
                cache[key] = tuple(p0[k] + (p1[k] - p0[k]) * u + (p2[k] - p0[k]) * v
                                   for k in range(3))
            return cache[key]

        out = []
        for i in range(nseg):
            for j in range(nseg - i):
                out.append([P(i, j), P(i + 1, j), P(i, j + 1)])
                if i + j < nseg - 1:
                    out.append([P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)])
        return out
    return [list(pts)]
