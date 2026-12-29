import math

import pytest

from pycozmo import util


@pytest.mark.parametrize("quaternion, expected", [
    ((1, 0, 0, 0), (0, 0, 0)),
    ((math.sqrt(0.5), math.sqrt(0.5), 0, 0), (math.pi / 2, 0, 0)),
    ((math.sqrt(0.5), 0, math.sqrt(0.5), 0), (0, math.pi / 2, 0)),
    ((math.sqrt(0.5), 0, 0, math.sqrt(0.5)), (0, 0, math.pi / 2)),
])
def test_quaternion_euler_angles(quaternion: tuple[float, float, float, float],
                                 expected: tuple[float, float, float]) -> None:
    rotation = util.Quaternion(*quaternion)
    assert rotation.euler_angles == pytest.approx(expected)


@pytest.mark.parametrize("sign_y", [-1, 1])
def test_gimbal_lock_is_invariant_to_quaternion_sign(sign_y: int) -> None:
    # A 60-degree x rotation combined with a 90-degree y rotation.
    w = math.cos(math.pi / 6) / math.sqrt(2)
    x = math.sin(math.pi / 6) / math.sqrt(2)
    q = (w, x, sign_y * w, -sign_y * x)
    assert util.Quaternion(*q).euler_angles == pytest.approx((math.pi / 3, sign_y * math.pi / 2, 0))
    assert util.Quaternion(-q[0], -q[1], -q[2], -q[3]).euler_angles == pytest.approx(
        util.Quaternion(*q).euler_angles)
