import threading

import pytest

from pycozmo import event
from pycozmo import robot
from pycozmo import util
from pycozmo.behavior import BehaviorReactToRobotShaken
from pycozmo.behavior import react_to_robot_shaken

from tests.behavior.fakes import FakeClient


class FakeTime:

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now


class ShakingClient(FakeClient):
    """ Sends robot states shaken with peak_level for a number of shake animations, then still ones. """

    def __init__(self, clock: FakeTime, peak_level: float, loops: int) -> None:
        super().__init__()
        self.robot_picked_up = True
        self.clock = clock
        self.peak_level = peak_level
        self.loops = loops

    def play_anim_group(self, name: str) -> bool:
        assert self.behavior is not None
        if name == "DizzyShakeLoop":
            shaken = self.anims.count(name) < self.loops
            deviation = self.peak_level if shaken else 0.0
            self.accel = util.Vector3(0.0, 0.0, robot.GRAVITY + deviation)
            for _ in range(30):
                self.clock.now += 1.0 / 30.0
                self.behavior.dispatch(event.EvtRobotStateUpdated, self)
        return super().play_anim_group(name)


@pytest.mark.parametrize("peak_level,picked_up,anims", [
    (10000.0, True, ["DizzyReactionSoft", "DizzyStillPickedUp"]),
    (15000.0, True, ["DizzyReactionMedium", "DizzyStillPickedUp"]),
    (25000.0, False, ["DizzyReactionHard"]),
])
def test_shaken(peak_level: float, picked_up: bool, anims: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FakeTime()
    monkeypatch.setattr(react_to_robot_shaken, "time", clock)
    cli = ShakingClient(clock, peak_level, 2)
    cli.robot_picked_up = picked_up
    behavior = BehaviorReactToRobotShaken(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    try:
        assert cli.conn.done.wait(5.0)
    finally:
        behavior.deactivate()
    # Shaken for 2 loops, then still for 1.
    assert cli.anims == ["DizzyShakeLoop"] * 3 + ["DizzyShakeStop"] + anims
    assert behavior.shake_detector.peak == pytest.approx(peak_level)


class StoppingClient(FakeClient):
    """ The shake loop animation does not end by itself. The robot is still. """

    def __init__(self) -> None:
        super().__init__()
        self.cancels = 0

    def play_anim_group(self, name: str) -> bool:
        assert self.behavior is not None
        if name == "DizzyShakeLoop":
            self.anims.append(name)
            threading.Timer(0.05, self.behavior.dispatch, (event.EvtRobotStateUpdated, self)).start()
            return True
        return super().play_anim_group(name)

    def cancel_anim(self) -> None:
        self.cancels += 1


def test_shake_loop_stops_with_the_shaking() -> None:
    cli = StoppingClient()
    behavior = BehaviorReactToRobotShaken(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    try:
        # Much sooner than the animation timeout.
        assert cli.conn.done.wait(2.0)
        assert cli.cancels == 1
    finally:
        behavior.deactivate()
    assert cli.anims == ["DizzyShakeLoop", "DizzyShakeStop", "DizzyReactionSoft"]
