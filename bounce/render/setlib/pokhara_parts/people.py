"""Pedestrians on the sidewalks: varied ages, outfits and poses."""
import math

from sets import Batch, mat


def build(k):
    Bp = Batch("pct_people")
    _pcache = {}

    def pmat(col):
        m = _pcache.get(col)
        if m is None:
            m = _pcache[col] = mat("pct_pop_" + col.strip("#"), col, 0.86, spec=0.15)
        return m

    def person(x, y, z, yaw, shirt, pants, skin, h=1.68, hair="#1c1612", skirt=False,
               hat=False, bag=None, pose="stand", shawl=None, basket=False, stick=False,
               cap=None, dupatta=None, longhair=False, pack=None, headload=False):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        k = 1.22 if h < 1.4 else 1.0          # children get a larger head ratio
        lean = 0.0                            # forward (-ly) torso lean

        def P(lx, ly, lz):
            return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)

        def bx(lx, ly, lz, sx, sy, sz, col):
            Bp.box(P(lx, ly, lz), (sx, sy, sz), pmat(col), yaw=yaw)

        if pose == "sit":
            # seated on a low stool: hips at 0.46, bent thighs/shins, torso shifted down
            dz, seat = -0.42, True
            bx(0.0, 0.02, 0.21, 0.44, 0.40, 0.42, "#6b4a30")
            for sg in (-1.0, 1.0):
                bx(sg * 0.11, -0.20, 0.45, 0.16, 0.40, 0.14, pants)
                bx(sg * 0.11, -0.36, 0.21, 0.16, 0.16, 0.42, pants)
                bx(sg * 0.11, -0.42, 0.045, 0.17, 0.28, 0.09, "#2a2119")
        elif pose == "crouch":
            # squatting on the heels, no stool: folded thighs/shins, torso forward
            dz, seat = -0.42, True
            for sg in (-1.0, 1.0):
                bx(sg * 0.11, -0.17, 0.42, 0.16, 0.42, 0.14, pants)
                bx(sg * 0.11, -0.34, 0.21, 0.16, 0.16, 0.40, pants)
                bx(sg * 0.11, -0.40, 0.045, 0.17, 0.28, 0.09, "#2a2119")
            lean = 0.12
        else:
            dz, seat = 0.0, False
            if pose == "walk":
                stride = [(-0.13, h * 0.225, pants), (0.12, h * 0.235, pants)]
                lean = 0.05
            elif pose == "browse":
                stride = [(-0.06, h * 0.23, pants), (0.05, h * 0.23, pants)]
                lean = 0.14
            elif pose == "lean":
                stride = [(-0.16, h * 0.23, pants), (0.10, h * 0.23, pants)]
                lean = -0.07                     # back against a wall/pier
            elif pose == "serve":
                stride = [(0.0, h * 0.23, pants), (0.0, h * 0.23, pants)]
                lean = 0.08
            else:
                stride = [(0.0, h * 0.23, pants), (0.0, h * 0.23, pants)]
                lean = 0.10 if pose == "bike" else (0.05 if pose == "talk" else 0.0)
            for i, sg in enumerate((-1.0, 1.0)):
                ly, lz, col = stride[i]
                bx(sg * 0.11, ly, lz, 0.16, 0.19, h * 0.46, col)
                bx(sg * 0.11, ly - 0.05, 0.045, 0.17, 0.28, 0.09, "#2a2119")

        # torso
        tz = h * 0.66 + dz
        ty = -lean
        bx(0.0, ty, tz, 0.46, 0.25, h * 0.35, shirt)
        if skirt:
            bx(0.0, ty * 0.4, h * 0.40 + dz + (0.30 if seat else 0.0), 0.56, 0.36,
               (h * 0.34) if not seat else 0.24, shirt)
        if shawl:
            bx(0.0, ty - 0.01, h * 0.75 + dz, 0.60, 0.34, h * 0.17, shawl)
            bx(0.0, ty - 0.02, h * 0.61 + dz, 0.20, 0.30, h * 0.20, shawl)
        if dupatta:
            bx(0.0, ty, h * 0.79 + dz, 0.50, 0.31, h * 0.07, dupatta)
            bx(-0.17, ty - 0.17, h * 0.62 + dz, 0.15, 0.04, h * 0.36, dupatta)
            bx(0.19, ty + 0.17, h * 0.58 + dz, 0.17, 0.04, h * 0.40, dupatta)

        # arms
        for sg in (-1.0, 1.0):
            ax, az = sg * 0.29, h * 0.65 + dz
            ay = ty + (sg * 0.13 if pose == "walk" else 0.0)
            if pose == "talk" and sg > 0:
                bx(sg * 0.31, ty - 0.14, h * 0.73 + dz, 0.12, 0.15, h * 0.24, shirt)
                bx(sg * 0.32, ty - 0.30, h * 0.82 + dz, 0.11, 0.30, 0.11, skin)
                continue
            if pose in ("browse", "serve"):
                bx(ax, ty - 0.08, az, 0.12, 0.15, h * 0.32, shirt)
                bx(ax, ty - 0.24, h * 0.62 + dz, 0.11, 0.30, 0.11, skin)
                continue
            if pose == "sit":
                bx(ax, ty - 0.06, h * 0.74 + dz, 0.12, 0.15, h * 0.22, shirt)
                bx(ax, ty - 0.22, h * 0.66 + dz, 0.11, 0.28, 0.11, skin)
                continue
            if pose == "crouch":
                bx(ax, ty - 0.06, h * 0.72 + dz, 0.12, 0.15, h * 0.24, shirt)
                bx(ax, ty - 0.20, h * 0.60 + dz, 0.11, 0.26, 0.11, skin)
                continue
            if pose == "lean" and sg > 0:
                bx(ax, ty + 0.10, h * 0.70 + dz, 0.12, 0.16, h * 0.28, shirt)
                bx(ax, ty + 0.20, h * 0.55 + dz, 0.11, 0.26, 0.11, skin)
                continue
            if pose == "bike" and sg > 0:
                bx(ax, ty - 0.14, h * 0.74 + dz, 0.12, 0.30, 0.12, shirt)
                bx(ax, ty - 0.34, h * 0.78 + dz, 0.11, 0.14, 0.11, skin)
                continue
            bx(ax, ay, az, 0.12, 0.15, h * 0.32, shirt)
            bx(ax, ay, h * 0.49 + dz, 0.11, 0.13, h * 0.05, skin)

        # neck, head, hair (hair offset hints at a turned head)
        hz = h * 0.855 + dz
        hy = ty - (0.10 if pose in ("browse", "crouch") else 0.0)
        turn = {"talk": (0.05, 0.03), "browse": (0.0, 0.05), "walk": (-0.03, 0.04),
                "serve": (0.0, 0.04), "bike": (0.03, 0.04)}.get(pose, (0.0, 0.0))
        bx(0.0, hy, hz, 0.13, 0.13, 0.07, skin)
        bx(0.0, hy, h * 0.925 + dz, 0.28 * k, 0.28 * k, h * 0.145, skin)
        bx(turn[0], hy + 0.025 + turn[1], h * 0.985 + dz, 0.30 * k, 0.30 * k, 0.075, hair)
        if k > 1.0 or hat or longhair or cap:
            bx(turn[0], hy + 0.02 + turn[1], h * 0.935 + dz, 0.31 * k, 0.10 * k, h * 0.12, hair)
        if longhair:
            bx(0.0, hy + 0.14, h * 0.83 + dz, 0.30 * k, 0.08, h * 0.26, hair)
            for sg in (-1.0, 1.0):
                bx(sg * 0.145 * k, hy + 0.03, h * 0.86 + dz, 0.05, 0.20 * k, h * 0.20, hair)

        if hat:
            bx(0.0, hy, h * 1.015 + dz, 0.42 * k, 0.42 * k, 0.035, "#d9c59a")
            bx(0.0, hy, h * 1.045 + dz, 0.27 * k, 0.27 * k, 0.09, "#cdb582")
        if cap:
            bx(turn[0], hy, h * 1.005 + dz, 0.31 * k, 0.31 * k, 0.10, cap)
            bx(turn[0], hy - 0.21 * k, h * 0.995 + dz, 0.26 * k, 0.16, 0.03, cap)
        if bag:
            bx(0.34, ty + 0.02, h * 0.60 + dz, 0.13, 0.30, 0.28, bag)
            bx(0.30, ty, h * 0.78 + dz, 0.05, 0.06, h * 0.30, bag)
        if pack:
            bx(0.0, ty + 0.21, h * 0.70 + dz, 0.34, 0.16, h * 0.30, pack)
            for sg in (-1.0, 1.0):
                bx(sg * 0.13, ty - 0.13, h * 0.76 + dz, 0.05, 0.03, h * 0.26, pack)
        if basket:
            bx(-0.36, ty + 0.02, h * 0.44 + dz, 0.26, 0.26, 0.22, "#b08a4a")
        if headload:
            bx(0.0, hy, h * 1.05 + dz, 0.42, 0.42, 0.22, "#b08a4a")
            bx(0.0, hy, h * 1.165 + dz, 0.46, 0.46, 0.04, "#8a6a34")
        if stick:
            bx(0.40, ty - 0.10, h * 0.28, 0.05, 0.05, h * 0.58, "#5a3d24")

    S1, S2, S3 = "#a06a44", "#c58f66", "#7a4e30"
    GREY, WHITE = "#cfcac2", "#e2ddd4"
    # (x, y, z, yaw, shirt, pants, skin, h, hair, skirt, hat, bag, pose, shawl, basket, stick,
    #  cap, dupatta, longhair, pack, headload)
    people = (
        # camera-side sidewalk (+y)
        (-21.5, 8.7, 0.03, 250, "#c84b11", "#22262e", S1, 1.70, "#1c1612", False, False, None, "stand", None, False, False, "#2e4a7a", None, False, None, False),
        (-14.4, 8.85, 0.03, 160, "#2f7f8f", "#2b2b33", S2, 1.62, "#241a14", True, False, "#8a3b2c", "talk", None, False, False, None, "#e8b93a", True, None, False),
        (3.2, 9.4, 0.03, 300, "#d8b24a", "#334455", S3, 1.66, "#1c1612", False, True, None, "stand", None, False, False, None, None, False, None, False),
        (13.0, 9.8, 0.03, 40, "#8a4a6a", "#2c2c2c", S1, 1.60, "#241a14", True, False, None, "walk", "#3a5fa8", False, False, None, None, True, None, False),
        (-18.6, 8.4, 0.03, 200, "#3e5c3a", "#40352c", S2, 1.74, "#1c1612", False, False, "#4a3520", "walk", None, False, False, None, None, False, None, False),
        (0.4, 8.3, 0.03, 95, "#c94f2e", "#22262e", S1, 1.72, "#1c1612", False, False, None, "talk", None, False, False, "#2e4a7a", None, False, None, False),
        (1.0, 8.9, 0.03, 275, "#e0c35a", "#334455", S3, 1.60, "#241a14", False, False, None, "talk", None, False, False, None, "#c93a4a", True, None, False),
        # shop-side sidewalk (-y), street + shop frames (hero corridor)
        (-16.2, -8.7, 0.03, 90, "#c84b11", "#2b2b33", S2, 1.68, "#1c1612", False, False, "#8a3b2c", "walk", None, False, False, None, None, False, None, False),
        (-14.1, -8.85, 0.03, 15, "#2f7f8f", "#2b2b33", S1, 1.62, "#241a14", True, False, None, "browse", None, False, False, None, "#d98a2b", True, None, False),
        (-13.4, -8.5, 0.03, 270, "#e0b83a", "#334455", S3, 1.25, "#1c1612", False, False, None, "walk", None, False, False, None, None, False, None, False),
        (-12.3, -8.4, 0.03, 195, "#b23a3a", "#222a44", S3, 1.72, "#1c1612", False, False, None, "stand", None, False, False, "#3a6b4a", None, False, None, False),
        (-9.85, -9.35, 0.03, 320, "#2f6f5f", "#3b2d20", S1, 1.68, "#241a14", False, True, None, "stand", "#e0d8c8", False, True, None, None, False, None, False),
        (-6.2, -9.2, 0.03, 250, "#a2457a", "#2c2c2c", S2, 1.58, "#1c1612", True, False, None, "talk", None, False, False, None, None, True, None, False),
        (-3.9, -8.4, 0.03, 180, "#3aa0b0", "#3a3028", S1, 1.30, "#241a14", False, False, None, "stand", None, False, False, None, None, False, "#3a5a7a", False),
        (-2.5, -9.1, 0.03, 160, "#d8cfc0", "#cfc6b4", S3, 1.56, GREY, False, False, None, "stand", "#7a3b2c", False, True, None, None, False, None, False),
        (-1.5, -8.6, 0.03, 270, "#2f4f8f", "#3a3028", S2, 1.76, "#1c1612", False, False, "#4a3520", "walk", None, False, False, None, None, False, None, False),
        (7.6, -9.1, 0.03, 180, "#8a3b52", "#334455", S1, 1.62, "#241a14", True, False, None, "sit", "#e0d8c8", False, False, None, None, True, None, False),
        (6.7, -8.35, 0.03, 250, "#7aa03a", "#40352c", S2, 1.22, "#1c1612", False, False, None, "walk", None, False, False, "#c93a32", None, False, None, False),
        (3.35, -8.6, 0.03, 80, "#2f5fa8", "#22262e", S3, 1.74, "#1c1612", False, False, None, "talk", None, False, False, None, None, False, None, False),
        (1.4, -8.9, 0.03, 350, "#d98a2b", "#3b2d20", S2, 1.64, "#241a14", True, False, "#8a3b2c", "browse", None, False, False, None, None, True, None, False),
        (-0.4, -8.5, 0.03, 200, "#5a4a7a", "#2c2c2c", S1, 1.55, WHITE, True, False, None, "stand", "#8a2f6a", True, True, None, None, True, None, False),
        # talking pair + crouching vendor beside the parked cart
        (-17.6, -8.65, 0.03, 70, "#c94f2e", "#22262e", S1, 1.78, "#1c1612", False, False, None, "talk", None, False, False, None, None, False, None, False),
        (-16.95, -8.35, 0.03, 250, "#e0c35a", "#3b2d20", S2, 1.58, "#241a14", True, False, None, "talk", None, False, False, None, "#c93a4a", True, None, False),
        (-18.1, -9.3, 0.03, 20, "#6b8f4e", "#40352c", S3, 1.60, "#241a14", False, False, None, "crouch", "#d98a2b", True, False, None, None, True, None, False),
        # cyclist standing by the parked bicycle, leaning on the shop-side pier
        (-9.55, -7.45, 0.03, 335, "#3d7a8a", "#334455", S2, 1.72, "#1c1612", False, False, None, "bike", None, False, False, "#3a6b4a", None, False, None, False),
        (0.1, -10.55, 0.03, 180, "#7a3b5a", "#22262e", S1, 1.66, "#241a14", False, False, None, "lean", None, False, False, None, None, False, None, False),
        # shop-side near lane camera (lower-left of lane frame) and right-hand shops
        (9.2, -9.4, 0.03, 60, "#b64a5a", "#2b2b33", S2, 1.60, "#241a14", True, False, None, "walk", None, False, False, None, "#e8b93a", True, None, False),
        (11.3, -8.9, 0.03, 110, "#2f6b5a", "#22262e", S1, 1.70, "#1c1612", False, False, None, "talk", None, False, False, None, None, False, None, False),
        (11.8, -8.3, 0.03, 290, "#d9d2c4", "#3b2d20", S2, 1.55, "#241a14", True, False, None, "talk", None, False, False, None, "#2f7f8f", True, None, False),
        (14.2, -9.1, 0.03, 340, "#d8cfc0", "#cfc6b4", S3, 1.58, GREY, False, False, None, "stand", "#3a5fa8", False, True, None, None, False, None, False),
        (16.5, -8.4, 0.03, 250, "#3e5c3a", "#2c2c2c", S1, 1.76, "#1c1612", False, True, "#4a3520", "walk", None, False, False, None, None, False, "#7a3b2c", False),
        (18.2, -9.85, 0.03, 170, "#a2457a", "#334455", S2, 1.55, "#241a14", False, False, None, "crouch", "#e0d8c8", False, False, None, None, True, None, False),
        (20.4, -8.6, 0.03, 40, "#e0b83a", "#222a44", S3, 1.24, "#1c1612", False, False, None, "walk", None, False, False, None, None, False, "#3a6b4a", False),
        (22.6, -9.0, 0.03, 200, "#7a3b5a", "#3a3028", S1, 1.58, "#241a14", True, False, None, "sit", "#d98a2b", False, False, None, None, True, None, False),
        # cart vendor and kerb crossings on the road (lane edges, clear of centre)
        (9.55, -3.75, 0.02, 90, "#d9d2c4", "#2c2c2c", S3, 1.66, "#1c1612", False, False, None, "serve", "#2f7f8f", False, False, None, None, False, None, False),
        (-2.0, -5.2, 0.02, 160, "#8f5a9c", "#2b2b33", S1, 1.68, "#241a14", False, False, None, "walk", None, False, False, None, None, True, None, True),
        (7.9, -5.35, 0.02, 20, "#4a6fb0", "#3a3028", S2, 1.74, "#1c1612", False, False, None, "walk", None, False, False, "#e8e2d4", None, False, None, False),
        (14.9, -5.0, 0.02, 200, "#e08a3a", "#40352c", S3, 1.52, WHITE, False, True, None, "walk", "#7a3b2c", False, True, None, None, False, None, False),
    )
    for row in people:
        person(*row)
    Bp.build()
