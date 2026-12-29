import pytest

from pycozmo import robot
from pycozmo.behavior import BehaviorReactToRobotOnFace

from tests.behavior.orientation import RightingClient, run, speed_up


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    speed_up(monkeypatch)


@pytest.mark.parametrize("ratio,righted_after,anims", [
    (0.0, 1, ["FacePlantRoll"]),
    (1.0, 1, ["FacePlantRollArmUp"]),
    (0.0, 3, ["FacePlantRoll", "FailedToRightFromFace", "FacePlantRoll"]),
    (0.0, 7, ["FacePlantRoll", "FailedToRightFromFace"] * 3 + ["FacePlantRoll"]),
])
def test_on_face(ratio: float, righted_after: int | None, anims: list[str]) -> None:
    cli = RightingClient(robot.RobotOrientation.ON_FACE, righted_after)
    cli.lift_position = robot.LiftPosition(ratio=ratio)
    assert run(BehaviorReactToRobotOnFace, cli) == anims
