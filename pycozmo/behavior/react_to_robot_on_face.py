"""

ReactToRobotOnFace behavior.

"""

from ..logger import logger_behavior

from .react_to_orientation import BehaviorReactToRobotOrientation


__all__ = [
    "BehaviorReactToRobotOnFace",
]


class BehaviorReactToRobotOnFace(BehaviorReactToRobotOrientation):
    """ Roll over from the face with the lift, until the robot is on its treads. """

    #: Lift position, from 0.0 (down) to 1.0 (up), above which the lift is up.
    LIFT_UP_RATIO = 0.5

    def _react(self) -> None:
        tries = 0
        while not self.stop_event.is_set() and not self._is_on_treads():
            if tries:
                self._play("FailedToRightFromFace")
            tries += 1
            logger_behavior.debug("Rolling over from the face, try {}.".format(tries))
            if self.cli.lift_position.ratio > self.LIFT_UP_RATIO:
                self._play("FacePlantRollArmUp")
            else:
                self._play("FacePlantRoll")
            self._wait_on_treads(self.SETTLE_TIME)
