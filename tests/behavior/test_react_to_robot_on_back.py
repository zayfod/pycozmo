import pytest

from pycozmo import robot
from pycozmo.behavior import BehaviorReactToRobotOnBack

from tests.behavior.orientation import RightingClient, run, speed_up


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    speed_up(monkeypatch)


@pytest.mark.parametrize("righted_after,anims", [
    (1, ["FlipDownFromBack"]),
    (4, ["FlipDownFromBack"] * 4),
])
def test_on_back(righted_after: int | None, anims: list[str]) -> None:
    cli = RightingClient(robot.RobotOrientation.ON_BACK, righted_after)
    assert run(BehaviorReactToRobotOnBack, cli) == anims
