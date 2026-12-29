"""

ReactToRobotOnSide behavior.

"""

from .. import robot

from .react_to_orientation import BehaviorReactToRobotOrientation


__all__ = [
    "BehaviorReactToRobotOnSide",
]


class BehaviorReactToRobotOnSide(BehaviorReactToRobotOrientation):
    """ React to lying on a side, then wait to be put back on the treads. The robot cannot right itself. """

    def _react(self) -> None:
        if self.cli.robot_orientation == robot.RobotOrientation.ON_LEFT_SIDE:
            self._play("ReactToOnLeftSide")
        elif self.cli.robot_orientation == robot.RobotOrientation.ON_RIGHT_SIDE:
            self._play("ReactToOnRightSide")
        else:
            return
        while not self.stop_event.is_set() and not self._is_on_treads():
            self._play("WaitOnSideLoop")
