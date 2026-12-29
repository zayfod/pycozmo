"""

DriveOffCharger behavior.

"""

from threading import Thread, current_thread
from typing import Any
import time

from .. import event
from .. import client
from ..logger import logger

from .base import Behavior, BehaviorContext


__all__ = [
    "BehaviorDriveOffCharger",
]


class BehaviorDriveOffCharger(Behavior):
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
        self.stop_flag = False
        self.thread: Thread | None = None

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the robot is on its charger. """
        return super().wants_to_run(context) and self._on_charger()

    def activate(self) -> None:
        """ Start driving off the charger. """
        self.stop_flag = False
        self.thread = Thread(daemon=True, name="DriveOffChargerThread", target=self._run)
        self.thread.start()

    def deactivate(self) -> None:
        """ Stop driving. """
        self.stop_flag = True
        thread = self.thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self.TIMEOUT)
        self.thread = None

    def _on_charger(self) -> bool:
        return self.cli.robot_on_charger

    def _run(self) -> None:
        try:
            if self._on_charger():
                self.cli.drive_wheels(self.SPEED, self.SPEED)
                deadline = time.monotonic() + self.TIMEOUT
                while self._on_charger() and time.monotonic() < deadline and not self.stop_flag:
                    time.sleep(0.05)
                self.cli.stop_all_motors()
                if self._on_charger():
                    logger.warning("Failed to drive off the charger.")
                elif not self.stop_flag:
                    self.cli.drive_straight(self.CHARGER_DISTANCE + self.extra_distance, self.SPEED)
        except Exception:
            logger.exception("Driving off the charger failed.")
        if not self.stop_flag:
            self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)
