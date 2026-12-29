import time

import pytest

from pycozmo import robot
from pycozmo.behavior import BehaviorReactToRobotOnSide

from tests.behavior.orientation import RightingClient, run, speed_up


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    speed_up(monkeypatch)


@pytest.mark.parametrize("orientation,anim", [
    (robot.RobotOrientation.ON_LEFT_SIDE, "ReactToOnLeftSide"),
    (robot.RobotOrientation.ON_RIGHT_SIDE, "ReactToOnRightSide"),
])
def test_on_side_waits_until_righted(orientation: robot.RobotOrientation, anim: str) -> None:
    cli = RightingClient(orientation, 3)
    assert run(BehaviorReactToRobotOnSide, cli) == [anim, "WaitOnSideLoop", "WaitOnSideLoop"]


def test_deactivate_stops_waiting_on_side() -> None:
    cli = RightingClient(robot.RobotOrientation.ON_LEFT_SIDE, None)
    behavior = BehaviorReactToRobotOnSide(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    time.sleep(0.05)
    behavior.deactivate()
    assert behavior.thread is None
    assert not cli.conn.done.is_set()
    assert cli.anims[0] == "ReactToOnLeftSide"
