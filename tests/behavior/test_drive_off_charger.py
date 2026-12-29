import threading
from unittest.mock import patch

from pycozmo.behavior import BehaviorDriveOffCharger

from tests.behavior.fakes import FakeClient


class ChargerClient(FakeClient):
    """ Leaves the charger after driving for a while. """

    def __init__(self) -> None:
        super().__init__()
        self.robot_on_charger = True
        self.commands: list[str] = []

    def drive_wheels(self, left: float, right: float) -> None:
        self.commands.append("drive")
        threading.Timer(0.2, self.leave_charger).start()

    def leave_charger(self) -> None:
        self.robot_on_charger = False

    def stop_all_motors(self) -> None:
        self.commands.append("stop")


class TestDriveOffCharger:

    def test_drive_off(self) -> None:
        cli = ChargerClient()
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test", "extraDistanceToDrive_mm": 45.0})  # type: ignore[arg-type]
        behavior.activate()
        assert cli.conn.done.wait(5.0)
        assert not cli.robot_on_charger
        assert cli.commands == ["drive", "stop"]

    def test_not_on_charger(self) -> None:
        cli = ChargerClient()
        cli.robot_on_charger = False
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        behavior.activate()
        assert cli.conn.done.wait(5.0)
        assert cli.commands == []
        assert cli.drives == []


class ImmediateChargerClient(ChargerClient):
    def __init__(self) -> None:
        super().__init__()
        self.speeds: list[tuple[float, float]] = []
        self.started = threading.Event()

    def drive_wheels(self, left: float, right: float) -> None:
        self.speeds.append((left, right))
        self.robot_on_charger = False
        self.started.set()


def test_stopped_before_start_does_not_drive() -> None:
    cli = ImmediateChargerClient()
    behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    behavior.stop_event.set()
    behavior.run()
    assert not cli.speeds


def test_extra_drive_uses_interruptible_wait() -> None:
    cli = ImmediateChargerClient()
    behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test", "extraDistanceToDrive_mm": 45})  # type: ignore[arg-type]
    with patch.object(behavior.stop_event, "wait", return_value=True) as wait:
        behavior.run()
    wait.assert_called_once_with(85.0 / 60.0)
    assert cli.speeds == [(60.0, 60.0)]
    assert cli.commands == ["stop"]


def test_deactivate_stops_extra_drive() -> None:
    cli = ImmediateChargerClient()
    behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    behavior.activate()
    assert cli.started.wait(2.0)
    behavior.deactivate()
    assert cli.speeds == [(60.0, 60.0)]
    assert cli.commands == ["stop"]


def test_negative_extra_distance_reverses() -> None:
    cli = ImmediateChargerClient()
    behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test", "extraDistanceToDrive_mm": -50})  # type: ignore[arg-type]
    with patch.object(behavior.stop_event, "wait", return_value=False) as wait:
        behavior.run()
    wait.assert_called_once_with(10.0 / 60.0)
    assert cli.speeds == [(60.0, 60.0), (-60.0, -60.0)]
    assert cli.commands == ["stop"]
