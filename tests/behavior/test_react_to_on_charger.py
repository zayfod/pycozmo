import threading
import time
from unittest.mock import patch

import pytest

from pycozmo import event
from pycozmo import robot
from pycozmo.behavior import BehaviorReactToOnCharger

from tests.behavior.fakes import FakeClient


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

    def play_with_stall(self, name: str) -> bool:
        if name == self.stall_trigger:
            self.cli.anims.append(name)
            self.started.set()
            return True
        return FakeClient.play_anim_group(self.cli, name)

    @pytest.mark.parametrize("leave_charger", [False, True])
    def test_wake_during_placed_animation(self, leave_charger: bool) -> None:
        self.create(300.0)
        self.started = threading.Event()
        self.stall_trigger = "PlacedOnCharger"
        with patch.object(self.cli, "play_anim_group", side_effect=self.play_with_stall), \
                patch.object(self.cli, "cancel_anim") as cancel:
            self.behavior.activate()
            assert self.started.wait(2.0)
            if leave_charger:
                self.behavior.dispatch(event.EvtRobotOnChargerChange, self.cli, False)
            else:
                self.behavior.wake()
            assert self.cli.conn.done.wait(1.0)
            assert self.cli.anims == ["PlacedOnCharger"]
            cancel.assert_called_once_with()

    def test_wake_during_sleep_does_not_start_next_stage(self) -> None:
        self.create(0.0)
        self.started = threading.Event()
        self.stall_trigger = "GoToSleepGetIn"
        with patch.object(self.cli, "play_anim_group", side_effect=self.play_with_stall), \
                patch.object(self.cli, "cancel_anim") as cancel:
            self.behavior.activate()
            assert self.started.wait(2.0)
            self.behavior.wake()
            assert self.cli.conn.done.wait(1.0)
            assert self.cli.anims == ["PlacedOnCharger", "GoToSleepGetIn"]
            cancel.assert_called_once_with()

