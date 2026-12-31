"""Eight-frame proof of the pokhara_ambience set at the ambience camera angles.

    python bounce/run.py bounce/clips/pokhara_ambience/proof_scene.py --fps 24 --res 540x960 --samples 8 --sheet-only --out /tmp/amb_proof
"""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402

SHOTS = [
    dict(tx=0.4, ty=-13.0, tz=6.0, dist=38.5, az=-3.0, el=4.2, fov=60.0),      # 1 wide vista
    dict(tx=-11.5, ty=-24.0, tz=1.8, dist=22.6, az=-27.7, el=2.0, fov=52.0),  # 2 ghat from the road edge
    dict(tx=-12.5, ty=9.5, tz=3.6, dist=19.5, az=-50.0, el=7.0, fov=52.0),    # 3 house row west
    dict(tx=4.0, ty=8.0, tz=3.0, dist=17.65, az=145.5, el=-1.95, fov=52.0),    # 4 promenade: stall + houses + road
    dict(tx=4.8, ty=7.6, tz=3.0, dist=16.2, az=143.0, el=-1.6, fov=52.0),      # 5 same, pushed in
    dict(tx=-3.9, ty=4.75, tz=1.35, dist=9.6, az=-28.0, el=5.2, fov=42.0),    # 6 parked Bullet hero
    dict(tx=-11.5, ty=-22.0, tz=2.2, dist=22.5, az=4.5, el=1.6, fov=45.0),    # 7 ghat low
    dict(tx=0.2, ty=-13.0, tz=6.2, dist=41.0, az=2.0, el=4.6, fov=60.0),      # 8 final wide
]


def build():
    S = anim.Scene("pokhara_ambience_proof", duration=len(SHOTS) / 24.0, set_name="pokhara_ambience")
    for i, cam in enumerate(SHOTS):
        S.cut(i / 24.0, **cam)
    return S
