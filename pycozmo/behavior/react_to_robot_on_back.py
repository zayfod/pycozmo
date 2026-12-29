"""

ReactToRobotOnBack behavior.

"""

from ..logger import logger_behavior

from .react_to_orientation import BehaviorReactToRobotOrientation


__all__ = [
    "BehaviorReactToRobotOnBack",
]


class BehaviorReactToRobotOnBack(BehaviorReactToRobotOrientation):
    """ Roll off the back with the lift, until the robot is on its treads. """

    def _react(self) -> None:
        tries = 0
        while not self.stop_event.is_set() and not self._is_on_treads():
            tries += 1
            logger_behavior.debug("Rolling off the back, try {}.".format(tries))
            self._play("FlipDownFromBack")
            self._wait_on_treads(self.SETTLE_TIME)
