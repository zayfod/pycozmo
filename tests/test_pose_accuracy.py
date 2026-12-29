import pytest

from pycozmo.util import Angle, Pose


@pytest.mark.parametrize("base_accurate,relative_accurate", [(True, True), (True, False), (False, True)])
def test_relative_pose_preserves_accuracy(base_accurate: bool, relative_accurate: bool) -> None:
    base = Pose(1, 2, 3, angle_z=Angle(radians=0), origin_id=42, is_accurate=base_accurate)
    relative = Pose(4, 5, 6, angle_z=Angle(radians=0), is_accurate=relative_accurate)
    result = base.define_pose_relative_this(relative)
    assert result.origin_id == 42
    assert result.is_accurate is (base_accurate and relative_accurate)
