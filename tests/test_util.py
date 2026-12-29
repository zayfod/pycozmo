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
