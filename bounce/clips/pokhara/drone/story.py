"""pokhara drone showcase: timing constants + the one camera path used by renderer and make.py.

Pure Python (no bpy), deterministic functions of t. 30 s at 24 fps, one continuous eased take.

Beats (see pokhara/notes/POKHARA_CITY_DRONE_PLAN.md section 2):
   0.0- 6.5 s  aerial reveal over the camera-side roofs, descending toward the street
   6.5-12.0 s  drop to eye height, review `street` frame, then lift off the kerb while drifting west
  12.0-17.5 s  elevated glide east along the shop row (~4.5-4.8 m), looking across at shopfronts,
               signage and street life with the Himalaya above (clears the x=7 prayer-flag cord)
  17.5-21.0 s  drift back west while descending, swing toward the shopfront to the review `shop` frame
  21.0-23.5 s  slow drift west along the hero units
  23.5-30.0 s  pull up over the kerb / lamp line to a high pull-away (roofs + Himalaya + birds)

The eye smoothsteps along key positions; the look target smoothsteps in yaw/pitch between
world-space interest points (each measured from the key eye at that key time), so there is no
yaw wrap. A small deterministic sine bob is added to the eye for a handheld drone feel.
"""
import math

FPS = 24
DUR = 30.0
STILL_TIMES = [0.5, 2.5, 4.5, 8.0, 12.0, 15.5, 19.5, 21.0, 23.5, 27.0, 29.9]

# (t, x, y, z) eye keys
EYE_KEYS = (
    (0.0, 23.0, 12.0, 9.6),           # low aerial reveal: roofs, shop row, snow range
    (2.5, 18.0, 11.0, 8.8),           # slow descent, flags/awnings/birds below
    (5.0, 11.5, 10.0, 6.8),           # passing camera-side trees/lamps
    (6.5, 8.4, 5.4, 2.5),             # drop into the road lane, clear of the x=7 flag cord and lamp post
    (8.0, 4.0, 7.4, 1.45),            # review `street` frame, y=7.4 clears sitting dog (5, 7.6)
    (10.5, 0.5, 7.3, 2.8),            # lift off the kerb, drifting west
    (12.0, -1.5, 7.0, 4.5),           # raised over the kerb: hero shopfronts + mountain skyline
    (15.5, 14.5, 7.0, 4.8),           # high glide east along the kerb, above the shop-row view
    (17.5, 13.5, 7.1, 4.4),           # ease off, drift back west
    (19.5, 10.5, 7.6, 3.2),           # descend + swing toward the hero shopfront
    (21.0, 7.0, 5.0, 1.50),           # review `shop` view from the road lane, inside the lamp line
    (23.5, 0.0, 5.0, 1.50),           # slow drift west along hero units through the road lane
    (26.5, 8.0, 11.5, 8.2),           # rise over kerb / lamp line
    (30.0, 20.0, 12.5, 10.0),         # low aerial pull-away, roofs + Himalaya + bird flock
)

# (t, x, y, z) world-space look targets
LOOK_KEYS = (
    (0.0, -12.0, -13.0, 5.2),
    (2.5, -12.5, -12.5, 4.8),
    (5.0, -12.0, -11.2, 4.1),
    (6.5, -13.0, -11.2, 3.5),
    (8.0, -14.0, -11.2, 3.6),         # review street look
    (10.5, -11.5, -11.2, 4.3),        # sign/balcony band as the eye lifts
    (12.0, -9.0, -11.2, 5.2),         # hero shopfronts, upper floors + skyline, little road
    (15.5, 3.5, -11.2, 5.6),          # bay-2/3 shopfronts from the east kerb (not down the road)
    (17.5, 0.0, -11.2, 5.3),
    (19.5, -4.0, -11.2, 4.2),
    (21.0, -8.0, -11.2, 2.9),         # review shop look
    (23.5, -6.0, -11.2, 2.8),
    (26.5, -11.0, -12.0, 4.0),
    (30.0, -10.0, -13.0, 5.0),
)

# vertical camera FOV (degrees) keys: wider at street level, slightly tighter high up
LENS_KEYS = (
    (0.0, 52.0),
    (2.5, 52.0),
    (5.0, 51.0),
    (6.5, 54.0),
    (8.0, 55.0),
    (10.5, 55.0),
    (12.0, 55.0),
    (15.5, 57.0),
    (17.5, 56.0),
    (19.5, 54.0),
    (21.0, 52.0),
    (23.5, 52.0),
    (26.5, 48.0),
    (30.0, 52.0),
)

Z_FLOOR = 1.25
# camera-side pedestrians (x, y, height) from pokhara_parts/people.py
CROWD = ((-21.5, 8.7, 1.70), (-14.4, 8.85, 1.62), (3.2, 9.4, 1.66), (13.0, 9.8, 1.60),
         (-18.6, 8.4, 1.74), (0.4, 8.3, 1.72), (1.0, 8.9, 1.60))
# solid street furniture (name, x, y, half_x, half_y, z0, z1); conservative axis-aligned boxes from
# pokhara_parts/lighting.py, props.py, vegetation.py and the sitting dog at (5, 7.6)
SOLIDS = (
    tuple(("lamp_post", lx, ly, 0.10, 0.10, 0.0, 4.44) for lx in (-20.0, -7.0, 7.0, 20.0)
          for ly in (-7.5, 8.5))
    + tuple(("utility_pole", px, -6.7, 0.14, 0.14, 0.0, 6.7)
            for px in (-38.0, -21.0, -4.0, 13.0, 30.0, 42.0))
    + (
        ("bus_shelter", 15.0, 8.2, 2.45, 1.14, 0.0, 2.62),     # 4.90 x 2.28 m, h 2.58
        ("trash_bin", -17.0, 7.2, 0.35, 0.35, 0.0, 1.05),
        ("trash_bin", 13.0, 7.0, 0.35, 0.35, 0.0, 1.05),
        ("signpost", -5.0, 8.2, 0.45, 0.25, 0.0, 2.26),
        ("bollard", -17.0, 8.6, 0.22, 0.22, 0.0, 1.2),
        ("bollard", 16.0, 8.6, 0.22, 0.22, 0.0, 1.2),
        ("planter", -16.0, 10.0, 2.35, 0.75, 0.0, 1.75),       # planter + shrubs
        ("planter", 17.0, 10.0, 2.35, 0.75, 0.0, 1.75),
        ("street_tree", -15.25, 10.0, 1.1, 1.1, 0.0, 4.2),
        ("umbrella", -19.0, 11.0, 1.5, 1.5, 0.0, 2.6),
        ("umbrella", -10.0, 10.6, 1.5, 1.5, 0.0, 2.6),
        ("umbrella", 18.0, 11.0, 1.5, 1.5, 0.0, 2.6),
        ("sitting_dog", 5.0, 7.6, 0.45, 0.45, 0.0, 0.85),
    )
    + tuple(("crowd", px, py, 0.32, 0.32, 0.0, ph) for px, py, ph in CROWD)
)
# prayer-flag cords across the road at x = -20, -7, 7, 20 (pokhara_parts/signage.py), hung between
# (fx, -7.5, 4.05) and (fx, 8.5, 4.05) with 0.75 m sag; the x = -7 and x = 20 cords also flap +-6 deg
# (motion.py), swinging up to 8 * sin(6 deg) ~ 0.84 m at the camera-side end
FLAG_CORD_X = (-20.0, -7.0, 7.0, 20.0)
FLAG_FLAP_X = (-7.0, 20.0)
FLAG_END_Y = 8.5


def _flag_band(fx, y):
    """(lowest, highest) z a prayer-flag cord and its hanging cloth can reach at (fx, y)."""
    y = max(-7.5, min(y, FLAG_END_Y))
    z = 4.05 - 0.75 * (1.0 - ((y - 0.5) / 8.0) ** 2)
    swing = 0.84 * abs(y - 0.5) / 8.0 if fx in FLAG_FLAP_X else 0.0
    return z - swing - 0.25, z + swing + 0.05


def _ease(u):
    return u * u * (3.0 - 2.0 * u)


def _bob(t):
    """Small deterministic drone bob added to the eye (kept off the floor by Z_FLOOR)."""
    return (0.04 * math.sin(2.0 * math.pi * 0.21 * t),
            0.03 * math.sin(2.0 * math.pi * 0.17 * t + 1.0),
            0.05 * math.sin(2.0 * math.pi * 0.33 * t))


def lens(t):
    """Vertical camera FOV in degrees at global time t."""
    t = max(0.0, min(float(t), DUR))
    for a, b in zip(LENS_KEYS, LENS_KEYS[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            return a[1] + (b[1] - a[1]) * _ease(u)
    return LENS_KEYS[-1][1]


def still_name(t):
    """Output file name for a still at global time t (2 -> still_02s.png, 2.5 -> still_02.5s.png)."""
    return "still_%ss.png" % (("%05.2f" % float(t)).rstrip("0").rstrip("."))


def _pos(keys, t):
    t = max(keys[0][0], min(float(t), keys[-1][0]))
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            w = _ease(u)
            return tuple(a[i] + (b[i] - a[i]) * w for i in (1, 2, 3))
    return keys[-1][1:4]


def _base_eye(t):
    return _pos(EYE_KEYS, t)


def _aim(t, target):
    eye = _base_eye(t)
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    return math.atan2(dx, dy), math.atan2(dz, math.hypot(dx, dy))


def eye_look(t):
    """(eye, look) tuples at global time t seconds."""
    t = max(0.0, min(float(t), DUR))
    base = _base_eye(t)
    bx, by, bz = _bob(t)
    eye = (base[0] + bx, base[1] + by, base[2] + bz)
    a, b = LOOK_KEYS[0], LOOK_KEYS[1]
    for k0, k1 in zip(LOOK_KEYS, LOOK_KEYS[1:]):
        if t <= k1[0]:
            a, b = k0, k1
            break
    else:
        a = b = LOOK_KEYS[-1]
    u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
    w = _ease(max(0.0, min(1.0, u)))
    y0, p0 = _aim(a[0], a[1:4])
    y1, p1 = _aim(b[0], b[1:4])
    dyaw = (y1 - y0 + math.pi) % (2.0 * math.pi) - math.pi
    yaw, pitch = y0 + dyaw * w, p0 + (p1 - p0) * w
    c = math.cos(pitch)
    look = (eye[0] + 10.0 * math.sin(yaw) * c, eye[1] + 10.0 * math.cos(yaw) * c,
            eye[2] + 10.0 * math.sin(pitch))
    return eye, look


# ------------------------------------------------------------------ build-time checks

def _check_keys(name, keys, ncoord):
    ts = [k[0] for k in keys]
    assert len(keys) == len(set(ts)), name + " duplicate key times"
    assert ts[0] >= 0.0 and ts[-1] <= DUR, name + " keys outside 0..DUR"
    assert all(b > a for a, b in zip(ts, ts[1:])), name + " key times not strictly increasing"
    assert all(len(k) == ncoord + 1 for k in keys), name + " bad key width"
    return ts


_EYE_TS = _check_keys("EYE_KEYS", EYE_KEYS, 3)
_LOOK_TS = _check_keys("LOOK_KEYS", LOOK_KEYS, 3)
_LENS_TS = _check_keys("LENS_KEYS", LENS_KEYS, 1)
assert EYE_KEYS[0][0] == 0.0 and EYE_KEYS[-1][0] == DUR, "EYE_KEYS must span 0..DUR"
assert _EYE_TS == _LOOK_TS == _LENS_TS, "EYE/LOOK/LENS keys must share key times"
assert all(42.0 <= k[1] <= 57.0 for k in LENS_KEYS), "LENS_KEYS vfov outside 42..57"
for _t, _x, _y, _z in EYE_KEYS:
    assert _z >= Z_FLOOR, f"eye key t={_t} z={_z} below floor {Z_FLOOR}"
    if _z < 6.0:
        assert _y > -6.2, f"low eye key t={_t} y={_y} crosses shop wall band"
    assert _y > -6.2, f"eye key t={_t} y={_y} behind shop wall"
    assert _y <= 15.1, f"eye key t={_t} y={_y} into camera-side tree/house band"
    assert -30.0 <= _x <= 30.0, f"eye key t={_t} x={_x} outside custom corridor"

def _box_gap(e, x, y, hx, hy, z0, z1):
    """Minimum distance from eye point e to an axis-aligned box (hx/hy half extents, z0..z1)."""
    dx = max(abs(e[0] - x) - hx, 0.0)
    dy = max(abs(e[1] - y) - hy, 0.0)
    dz = max(z0 - e[2], e[2] - z1, 0.0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


# sample the actual bobbed path: floor, corridor, solid / crowd / flag clearance
_N = int(DUR * 20)
for _i in range(_N + 1):
    _t = _i / 20.0
    _e, _l = eye_look(_t)
    assert _e[2] >= 1.3 - 1e-9, f"eye z={_e[2]:.3f} below 1.3 at t={_t}"
    assert _e[1] <= 15.1 and _e[1] > -6.2, f"eye y={_e[1]:.2f} out of corridor at t={_t}"
    assert -30.0 <= _e[0] <= 30.0, f"eye x={_e[0]:.2f} out of corridor at t={_t}"
    for _nm, _px, _py, _hx, _hy, _z0, _z1 in SOLIDS:
        _d = _box_gap(_e, _px, _py, _hx, _hy, _z0, _z1)
        assert _d > 0.6, f"eye {_d:.2f} m from {_nm} ({_px},{_py}) at t={_t}"
    if 10.2 <= _t <= 19.8:                      # raised middle section keeps >2.5 m ground clearance
        assert _e[2] >= 2.5, f"raised eye z={_e[2]:.2f} below 2.5 at t={_t}"
    for _fx in FLAG_CORD_X:                     # pass above/below a flag cord, never through its swing band
        # cloth/cord horizontal sweep + 0.35 m lens near-plane guard, both cord ends included
        if abs(_e[0] - _fx) < 1.2 and -8.0 <= _e[1] <= FLAG_END_Y + 0.5:
            _lo, _hi = _flag_band(_fx, _e[1])
            assert _e[2] > _hi + 0.5 or _e[2] < _lo - 0.5, (
                f"eye z={_e[2]:.2f} in flag-cord band {_lo:.2f}..{_hi:.2f} at x={_fx} t={_t}")
    assert math.dist(_e, _l) > 1.0, f"degenerate look at t={_t}"
