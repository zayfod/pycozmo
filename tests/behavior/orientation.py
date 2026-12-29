"""

Helpers for tests of reactions to the robot orientation.

"""

import pytest

from pycozmo import robot
from pycozmo.behavior import BehaviorReactToRobotOrientation

from tests.behavior.fakes import FakeClient


class RightingClient(FakeClient):
    """ Puts the robot back on its treads after a number of animations. """

    def __init__(self, orientation: robot.RobotOrientation, righted_after: int | None) -> None:
        super().__init__()
        self.robot_orientation = orientation
        self.robot_picked_up = True
        self.righted_after = righted_after

    def play_anim_group(self, name: str) -> bool:
        if len(self.anims) + 1 == self.righted_after:
            self.robot_orientation = robot.RobotOrientation.ON_THREADS
        return super().play_anim_group(name)


def speed_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """ Shorten the waits of reactions to the robot orientation. """
    monkeypatch.setattr(BehaviorReactToRobotOrientation, "SETTLE_TIME", 0.05)
    monkeypatch.setattr(BehaviorReactToRobotOrientation, "POLL_INTERVAL", 0.01)


def run(behavior_class: type[BehaviorReactToRobotOrientation], cli: FakeClient) -> list[str]:
    """ Run a behavior until it is done. Return the animations that it played. """
    behavior = behavior_class(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    try:
        assert cli.conn.done.wait(5.0)
    finally:
        behavior.deactivate()
    return cli.anims
