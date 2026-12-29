"""

ReactToReturnedToTreads behavior.

"""

from ..logger import logger_behavior

from .react_to_orientation import BehaviorReactToRobotOrientation


__all__ = [
    "BehaviorReactToReturnedToTreads",
]


class BehaviorReactToReturnedToTreads(BehaviorReactToRobotOrientation):
    """
    Back on the treads. When the robot still reports a high body pitch once it has settled, its head angle reading is
    probably off, e.g. after the head was pushed while the robot was handled, so calibrate the head motor.
    """

    #: Body pitch in degrees above which the robot seems tilted, once it has settled.
    MAX_PITCH = 15.0
    #: Seconds to wait for a motor calibration.
    CALIBRATION_TIME = 1.0

    def _react(self) -> None:
        self.stop_event.wait(self.SETTLE_TIME)
        if self.stop_event.is_set() or not self._is_on_treads():
            return
        pitch = self.cli.pose_pitch.degrees
        if abs(pitch) > self.MAX_PITCH:
            logger_behavior.info("Calibrating the head motor. Body pitch {:.1f} degrees.".format(pitch))
            self.cli.calibrate_motors(head=True, lift=False)
            # TODO: Wait for the MotorCalibration message that reports the end of the calibration.
            self.stop_event.wait(self.CALIBRATION_TIME)
