from threading import Event
from unittest.mock import Mock

from pycozmo.behavior import BehaviorDriveOffCharger

from tests.behavior.fakes import FakeClient


class ChargerClient(FakeClient):
    def __init__(self) -> None:
        super().__init__()
        self.is_on_charger = True
        self.drive_off_charger_contacts = Mock(return_value=True)


class TestDriveOffCharger:

    def test_drive_off(self) -> None:
        cli = ChargerClient()
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test", "extraDistanceToDrive_mm": 45.0})  # type: ignore[arg-type]
        behavior.run()
        cli.drive_off_charger_contacts.assert_called_once_with(stop_event=behavior.stop_event)
        assert cli.drives == [85.0]

    def test_not_on_charger(self) -> None:
        cli = ChargerClient()
        cli.is_on_charger = False
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        behavior.run()
        cli.drive_off_charger_contacts.assert_not_called()
        assert cli.drives == []

    def test_failed_contact_maneuver_skips_extra_drive(self) -> None:
        cli = ChargerClient()
        cli.drive_off_charger_contacts.return_value = False
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        behavior.run()
        assert cli.drives == []

    def test_canceled_contact_maneuver_skips_extra_drive(self) -> None:
        cli = ChargerClient()
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        cli.drive_off_charger_contacts.side_effect = self.cancel_on_departure
        behavior.run()
        assert cli.drives == []

    @staticmethod
    def cancel_on_departure(stop_event: Event) -> bool:
        stop_event.set()
        return True
