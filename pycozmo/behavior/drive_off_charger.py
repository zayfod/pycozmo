"""

DriveOffCharger behavior.

"""

from typing import Any
import time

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
    #: Seconds to wait for the robot to leave the charger.
    TIMEOUT = 5.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        self.extra_distance = float(conf.get("extraDistanceToDrive_mm", 60.0))

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the robot is on its charger. """
        return super().wants_to_run(context) and self._on_charger()

    def _on_charger(self) -> bool:
        return self.cli.robot_on_charger

    def run(self) -> None:
        """ Drive off the charger. """
        if not self._on_charger():
            return
        with self.lock:
            if self.stop_event.is_set():
                return
            self.cli.drive_wheels(self.SPEED, self.SPEED)
        try:
            deadline = time.monotonic() + self.TIMEOUT
            while self._on_charger() and time.monotonic() < deadline and not self.stop_event.is_set():
                self.stop_event.wait(0.05)
            if self._on_charger():
                logger.warning("Failed to drive off the charger.")
            elif not self.stop_event.is_set():
                distance = self.CHARGER_DISTANCE + self.extra_distance
                if distance < 0:
                    with self.lock:
                        if self.stop_event.is_set():
                            return
                        self.cli.drive_wheels(-self.SPEED, -self.SPEED)
                self.stop_event.wait(abs(distance) / self.SPEED)
        finally:
            self.cli.stop_all_motors()
