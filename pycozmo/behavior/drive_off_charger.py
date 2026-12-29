"""

DriveOffCharger behavior.

"""

from typing import Any

from .. import client
from ..logger import logger

from .base import BehaviorContext, ThreadedBehavior


__all__ = [
    "BehaviorDriveOffCharger",
]


class BehaviorDriveOffCharger(ThreadedBehavior):
    """ Drive forward off the charger, and then for an extra distance. """

    #: Driving speed in mm/s.
    SPEED = 60.0
    #: Distance in mm to drive after the charger contacts separate, to leave the charger, before the extra distance.
    CHARGER_DISTANCE = 40.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        self.extra_distance = float(conf.get("extraDistanceToDrive_mm", 60.0))

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the robot is on its charger. """
        return super().wants_to_run(context) and self._on_charger()

    def _on_charger(self) -> bool:
        return self.cli.is_on_charger

    def run(self) -> None:
        """ Drive off the charger. """
        if not self._on_charger():
            return
        left_charger = self.cli.drive_off_charger_contacts(stop_event=self.stop_event)
        if self.stop_event.is_set():
            return
        if left_charger:
            self.cli.drive_straight(self.CHARGER_DISTANCE + self.extra_distance, self.SPEED)
        else:
            logger.warning("Failed to drive off the charger.")
