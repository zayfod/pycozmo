import threading
import time
import pytest

from pycozmo import event
from pycozmo import robot
from pycozmo.behavior import BehaviorReactToOnCharger

from tests.behavior.fakes import FakeClient


class SlowChargerClient(FakeClient):
    def __init__(self, stall_trigger: str = "PlacedOnCharger") -> None:
        super().__init__()
        self.started = threading.Event()
        self.cancel_count = 0
        self.stall_trigger = stall_trigger

    def cancel_anim(self) -> None:
        self.cancel_count += 1

    def play_anim_group(self, name: str) -> bool:
        if name == self.stall_trigger:
            self.anims.append(name)
            self.started.set()
            return True
        return super().play_anim_group(name)


class TestReactToOnCharger:

    def setup_method(self) -> None:
        self.cli = FakeClient()
        self.cli.robot_on_charger = True

    def teardown_method(self) -> None:
        self.behavior.deactivate()

    def create(self, sleep_time: float) -> None:
        conf = {"behaviorID": "Test", "timeTilSleepAnimation_s": sleep_time, "timeTilDisconnection_s": 330.0}
        self.behavior = BehaviorReactToOnCharger(self.cli, conf)  # type: ignore[arg-type]
        self.cli.behavior = self.behavior

    def test_wake(self) -> None:
        self.create(300.0)
        self.behavior.activate()
        time.sleep(0.2)
        assert not self.cli.conn.done.is_set()
        self.behavior.wake()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == ["PlacedOnCharger"]

    def test_leave_charger(self) -> None:
        self.create(300.0)
        threading.Timer(0.2, setattr, (self.cli, "robot_on_charger", False)).start()
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == ["PlacedOnCharger"]

    def test_go_to_sleep(self) -> None:
        self.create(0.1)
        self.behavior.activate()
        deadline = time.monotonic() + 5.0
        while len(self.cli.anims) < 4 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert self.cli.anims == ["PlacedOnCharger", "GoToSleepGetIn", "GoToSleepSleeping", "GoToSleepOff"]
        assert self.cli.lift_heights == [robot.MIN_LIFT_HEIGHT.mm]
        # Sleeps until woken.
        assert not self.cli.conn.done.is_set()
        self.behavior.wake()
        assert self.cli.conn.done.wait(5.0)

    def test_disabled_reaction_triggers(self) -> None:
        self.create(300.0)
        assert "Hiccup" in self.behavior.disabled_reaction_triggers
        assert "RobotPickedUp" not in self.behavior.disabled_reaction_triggers

    def test_deactivate(self) -> None:
        self.create(300.0)
        self.behavior.activate()
        time.sleep(0.1)
        self.behavior.deactivate()
        assert not self.cli.conn.done.is_set()


@pytest.mark.parametrize("leave_charger", [False, True])
def test_wake_during_placed_animation(leave_charger: bool) -> None:
    cli = SlowChargerClient()
    cli.robot_on_charger = True
    behavior = BehaviorReactToOnCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    try:
        assert cli.started.wait(2.0)
        if leave_charger:
            cli.robot_on_charger = False
            behavior.dispatch(event.EvtRobotOnChargerChange, cli, False)
        else:
            behavior.wake()
        assert cli.conn.done.wait(1.0)
        assert cli.anims == ["PlacedOnCharger"]
        assert cli.cancel_count == 1
    finally:
        behavior.deactivate()


def test_wake_during_sleep_does_not_start_next_stage() -> None:
    cli = SlowChargerClient("GoToSleepGetIn")
    cli.robot_on_charger = True
    behavior = BehaviorReactToOnCharger(cli, {"behaviorID": "Test", "timeTilSleepAnimation_s": 0})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    try:
        assert cli.started.wait(2.0)
        behavior.wake()
        assert cli.conn.done.wait(1.0)
        assert cli.anims == ["PlacedOnCharger", "GoToSleepGetIn"]
        assert cli.cancel_count == 1
    finally:
        behavior.deactivate()

