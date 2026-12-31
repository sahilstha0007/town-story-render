"""One-frame test of the Harley rider prop from the promenade stall camera."""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402


def build():
    S = anim.Scene("rider_test", duration=1 / 24.0, set_name="pokhara_ambience")
    S.cut(0.0, tx=4.0, ty=8.0, tz=3.0, dist=17.65, az=145.5, el=-1.95, fov=52.0)
    S.props.append(dict(kind="lib", prop="harley_rider_olive", pos=(-1.2, -1.6, 0.05), yaw=-90.0, scale=1.0))
    S.props.append(dict(kind="lib", prop="harley_rider_red", pos=(2.6, -2.9, 0.05), yaw=-90.0, scale=1.0))
    return S
