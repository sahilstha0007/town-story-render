"""Pokhara valley aerial film: timing constants + the one camera path used by renderer and QA.

Pure Python (no bpy), deterministic functions of t. 30 s at 24 fps, one continuous eased take
covering the whole outer valley in world coordinates (no district offset).

Beats (pokhara/notes/POKHARA_REAL3D_CONVERSION_PLAN.md section 7.1):
   0.0- 3.0 s  Phewa Lake / Tal Barahi / Machhapuchhre reveal over lakeside roofs
   3.0- 7.5 s  sweep west past paragliders to Sarangkot, then toward Peace Pagoda
   7.5-12.0 s  Peace Pagoda stupa, bank to Pumdikot Shiva, then east across the valley
  12.0-16.5 s  city center, shop street, Bindhyabasini pagoda and Bus Park
  16.5-21.5 s  track south down the Seti gorge: road bridge, footbridge, zipline, Devi's Falls, cave
  21.5-26.0 s  Old Airport strip then POX international terminal and control tower
  26.0-30.0 s  climb past fields to Begnas and Rupa lakes, pull-away over the whole valley

Eye path smoothsteps between key positions; look yaw/pitch smoothsteps between world-space
interest points measured from the eye key at each key time, so there is no yaw wrap. A small
deterministic sine bob is added for a handheld drone feel.
"""
import math

FPS = 24
DUR = 30.0
STILL_TIMES = [0.5, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 27.0, 29.5]

# shared key times for EYE / LOOK / LENS
KEYS_T = (0.0, 3.0, 4.6, 6.5, 8.2, 9.6, 11.6, 12.6, 15.0, 16.2, 17.0, 18.6,
          20.2, 21.2, 22.4, 24.2, 25.2, 26.5, 28.0, 30.0)

# (t, x, y, z) eye keys, world metres
EYE_KEYS = (
    (0.0, 20.0, 42.0, 42.0),
    (3.0, -140.0, -35.0, 62.0),
    (4.6, -290.0, -55.0, 66.0),
    (6.5, -460.0, -85.0, 58.0),
    (8.2, -505.0, -180.0, 62.0),
    (9.6, -400.0, -215.0, 48.0),
    (11.6, 40.0, -20.0, 66.0),
    (12.6, 280.0, -35.0, 76.0),
    (15.0, 495.0, 130.0, 88.0),
    (16.2, 620.0, 60.0, 60.0),
    (17.0, 652.0, 8.0, 52.0),
    (18.6, 662.0, -95.0, 44.0),
    (20.2, 662.0, -196.0, 38.0),
    (21.2, 660.0, -238.0, 36.0),
    (22.4, 595.0, -165.0, 58.0),
    (24.2, 760.0, -150.0, 56.0),
    (25.2, 855.0, -145.0, 56.0),
    (26.5, 960.0, -15.0, 95.0),
    (28.0, 1180.0, 80.0, 140.0),
    (30.0, 1500.0, 380.0, 210.0),
)

# (t, x, y, z) world-space look targets
LOOK_KEYS = (
    (0.0, -40.0, -160.0, 28.0),
    (3.0, -360.0, 32.0, 56.0),
    (4.6, -320.0, 0.0, 52.0),
    (6.5, -560.0, -150.0, 34.0),
    (8.2, -560.0, -150.0, 34.0),
    (9.6, -238.0, -255.0, 42.0),
    (11.6, 488.0, 122.0, 10.0),
    (12.6, 488.0, 122.0, 10.0),
    (15.0, 510.0, 290.0, 26.0),
    (16.2, 690.0, -40.0, 4.0),
    (17.0, 690.0, -100.0, 4.0),
    (18.6, 690.0, -110.0, 4.0),
    (20.2, 678.0, -210.0, 4.0),
    (21.2, 678.0, -210.0, 4.0),
    (22.4, 530.0, -120.0, 4.0),
    (24.2, 840.0, -68.0, 12.0),
    (25.2, 840.0, -68.0, 12.0),
    (26.5, 1120.0, 108.0, 14.0),
    (28.0, 1192.0, 244.0, 20.0),
    (30.0, 1156.0, 176.0, 80.0),
)

# vertical camera FOV (degrees) keys
LENS_KEYS = (
    (0.0, 48.0), (3.0, 50.0), (4.6, 49.0), (6.5, 46.0), (8.2, 45.0), (9.6, 44.0),
    (11.6, 52.0), (12.6, 52.0), (15.0, 50.0), (16.2, 52.0), (17.0, 54.0), (18.6, 53.0),
    (20.2, 52.0), (21.2, 52.0), (22.4, 50.0), (24.2, 49.0), (25.2, 48.0), (26.5, 48.0),
    (28.0, 48.0), (30.0, 50.0),
)

# Conservative rigid-surface ceilings (zone name, x0, y0, x1, y1, max z) used by the
# module-level clearance check. Each box covers hills plus their tallest structures.
SURFACES = (
    ("town", -180.0, -12.0, 180.0, 260.0, 16.0),
    ("district", 180.0, -12.0, 360.0, 88.0, 16.0),
    ("city", 372.0, 6.0, 606.0, 238.0, 22.0),
    ("bus_park", 578.0, 250.0, 636.0, 298.0, 16.0),
    ("old_airport", 420.0, -165.0, 610.0, -55.0, 14.0),
    ("pox", 736.0, -270.0, 1010.0, 16.0, 34.0),
    ("gorge", 655.0, -520.0, 725.0, 340.0, 11.0),
    ("sarangkot", -478.0, -18.0, -286.0, 134.0, 82.0),
    ("peace", -622.0, -200.0, -498.0, -100.0, 50.0),
    ("pumdikot", -296.0, -301.0, -180.0, -209.0, 52.0),
    ("bindhyabasini", 460.0, 254.0, 560.0, 326.0, 38.0),
    ("kahun_danda", 785.0, 293.0, 1055.0, 417.0, 72.0),
)
LAND_Z = 0.06
# landmark top points (name, x, y, z) that must stay >= 8 m from the eye path
TOPS = (
    ("pumdikot_statue", -238.0, -255.0, 52.0),
    ("peace_stupa", -560.0, -150.0, 50.0),
    ("bindhyabasini_pagoda", 510.0, 290.0, 36.0),
    ("sarangkot_tower", -379.5, 56.0, 82.0),
    ("pox_tower", 964.0, -38.0, 34.0),
)
# organized-town prayer-flag cords across the street (x positions, y band, z band)
FLAG_CORD_X = (-20.0, -7.0, 7.0, 20.0)
FLAG_BAND_Y = (-8.0, 9.0)
FLAG_BAND_Z = (2.5, 6.0)
# bridge pylon / cable envelopes along the Seti gorge corridor
GORGE_Y = (-100.0, 54.0)
GORGE_X = (650.0, 730.0)
GORGE_MIN_Z = 18.0


def _ease(u):
    return u * u * (3.0 - 2.0 * u)


def _bob(t):
    return (0.05 * math.sin(2.0 * math.pi * 0.17 * t),
            0.04 * math.sin(2.0 * math.pi * 0.13 * t + 1.0),
            0.08 * math.sin(2.0 * math.pi * 0.27 * t))


def lens(t):
    """Vertical camera FOV in degrees at global time t."""
    t = max(0.0, min(float(t), DUR))
    for a, b in zip(LENS_KEYS, LENS_KEYS[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            return a[1] + (b[1] - a[1]) * _ease(u)
    return LENS_KEYS[-1][1]


def still_name(t):
    """Output name for a still at global time t (2 -> still_02s.png, 2.5 -> still_02.5s.png)."""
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
assert _EYE_TS == _LOOK_TS == _LENS_TS == list(KEYS_T), "EYE/LOOK/LENS key times must match KEYS_T"
assert EYE_KEYS[0][0] == 0.0 and EYE_KEYS[-1][0] == DUR, "EYE_KEYS must span 0..DUR"
assert all(42.0 <= k[1] <= 54.0 for k in LENS_KEYS), "LENS_KEYS vfov outside 42..54"
assert STILL_TIMES == sorted(STILL_TIMES) and STILL_TIMES[0] > 0.0 and STILL_TIMES[-1] < DUR


def surface_z(x, y):
    """Conservative ceiling of terrain + structures at world (x, y)."""
    z = LAND_Z
    for _nm, x0, y0, x1, y1, sz in SURFACES:
        if x0 <= x <= x1 and y0 <= y <= y1:
            z = max(z, sz)
    return z


# sample the actual bobbed path: clearance above terrain/structures, landmark tops, flag bands and pylons
_N = int(DUR * 20)
for _i in range(_N + 1):
    _t = _i / 20.0
    _e, _l = eye_look(_t)
    _surf = surface_z(_e[0], _e[1])
    assert _e[2] >= _surf + 8.0, f"eye z={_e[2]:.2f} only {_e[2] - _surf:.2f} m above surface {_surf:.1f} at t={_t}"
    assert 10.0 <= _e[2] <= 260.0, f"eye z={_e[2]:.2f} out of altitude limits at t={_t}"
    for _nm, _tx, _ty, _tz in TOPS:
        _d = math.dist(_e, (_tx, _ty, _tz))
        assert _d >= 8.0, f"eye {_d:.1f} m from {_nm} at t={_t}"
    for _fx in FLAG_CORD_X:
        if abs(_e[0] - _fx) < 1.5 and FLAG_BAND_Y[0] <= _e[1] <= FLAG_BAND_Y[1]:
            assert not (FLAG_BAND_Z[0] - 0.8 <= _e[2] <= FLAG_BAND_Z[1] + 0.8), (
                f"eye z={_e[2]:.2f} in organized-town flag band at t={_t}")
    if GORGE_X[0] <= _e[0] <= GORGE_X[1] and GORGE_Y[0] <= _e[1] <= GORGE_Y[1]:
        assert _e[2] >= GORGE_MIN_Z, f"eye z={_e[2]:.2f} inside gorge pylon/cable envelope at t={_t}"
    assert math.dist(_e, _l) > 1.0, f"degenerate look at t={_t}"
