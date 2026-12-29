import math

import pytest

from pycozmo import util


@pytest.mark.parametrize("args", [dict(radians=0, degrees=0), dict(radians=0, degrees=1), dict(radians=1, degrees=0)])
def test_angle_rejects_both_units(args: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        util.Angle(**args)


@pytest.mark.parametrize("args", [dict(mm=0, inches=0), dict(mm=0, inches=1), dict(mm=1, inches=0)])
def test_distance_rejects_both_units(args: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        util.Distance(**args)


def test_single_zero_unit_is_valid() -> None:
    assert util.Angle(radians=0).radians == 0
    assert util.Angle(degrees=0).radians == 0
    assert util.Distance(mm=0).mm == 0
    assert util.Distance(inches=0).mm == 0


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


def test_frange_positive_and_negative_steps() -> None:
    assert list(util.frange(0, 1, 0.25)) == [0, 0.25, 0.5, 0.75]
    assert list(util.frange(1, 0, -0.25)) == [1, 0.75, 0.5, 0.25]
    assert list(util.frange(0, 1, -1)) == []
    assert list(util.frange(1, 0, 1)) == []
    assert list(util.frange(1, 1, -1)) == []


def test_frange_rejects_zero_step() -> None:
    with pytest.raises(ValueError, match="step"):
        next(util.frange(0, 1, 0))
