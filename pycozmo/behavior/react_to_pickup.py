"""

ReactToPickup behavior.

"""

from typing import Any
import random
import time

from .. import client
from ..logger import logger_behavior

from .base import ThreadedBehavior


__all__ = [
    "BehaviorReactToPickup",
]


class BehaviorReactToPickup(ThreadedBehavior):
    """
    React while the robot is held, less and less often the longer it is held.

    The behavior completes when the robot is put down or placed on the charger. When the cliff sensor sees a surface
    while the robot is reported as picked up, it calibrates the head motor instead of reacting.
    """

    #: Seconds to wait before the first reaction.
    START_DELAY = 0.5
    #: Raw cliff sensor reading at or above which the robot sees a surface and is not really held.
    MIN_SURFACE_CLIFF_RAW = 400
    #: Range of seconds between reactions, multiplied by the repeat factor.
    REPEAT_DELAY = (3.0, 6.0)
    #: Increase of the repeat factor after each reaction.
    REPEAT_FACTOR_STEP = 0.33
    #: Seconds to wait for a motor calibration.
    CALIBRATION_TIME = 1.0
    #: Seconds between checks of the robot state.
    POLL_INTERVAL = 0.05

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        # Kept across activations, like in the Cozmo app.
        self.next_reaction_time = 0.0
        self.repeat_factor = 1.0

    def activate(self) -> None:
        """ Start reacting. """
        self.repeat_factor = 1.0
        super().activate()

    def _react(self) -> None:
        # TODO: Mark a carried cube as no longer attached to the lift.
        # TODO: Say the name of a recognized face, with the AcknowledgeFaceNamed animation trigger, or play
        #  AcknowledgeFaceUnnamed for an unknown face. Needs face detection and recognition.
        # TODO: Play PetDetectionShort_Cat or PetDetectionShort_Dog for a tracked pet. Needs pet detection.
        # TODO: Play HiccupRobotPickedUp instead when the robot has the hiccups.
        delay = random.uniform(self.REPEAT_DELAY[0] * self.repeat_factor, self.REPEAT_DELAY[1] * self.repeat_factor)
        self.next_reaction_time = time.monotonic() + delay
        self.repeat_factor += self.REPEAT_FACTOR_STEP
        self.play("ReactToPickup")

    def _calibrate_head(self, cliff_raw: int) -> None:
        logger_behavior.info("Calibrating the head motor. Cliff sensor reading {}.".format(cliff_raw))
        self.cli.calibrate_motors(head=True, lift=False)
        # TODO: Wait for the MotorCalibration message that reports the end of the calibration.
        self.stop_event.wait(self.CALIBRATION_TIME)

    def run(self) -> None:
        """ React until the robot is put down or placed on the charger. """
        self.stop_event.wait(self.START_DELAY)
        while not self.stop_event.is_set():
            if not self.cli.robot_picked_up:
                break
            if self.cli.robot_on_charger:
                logger_behavior.info("Stopping because the robot is on the charger.")
                break
            if time.monotonic() >= self.next_reaction_time:
                cliff_raw = self.cli.cliff_data_raw[0]
                if cliff_raw >= self.MIN_SURFACE_CLIFF_RAW:
                    self._calibrate_head(cliff_raw)
                else:
                    self._react()
            self.stop_event.wait(self.POLL_INTERVAL)
