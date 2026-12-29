"""

Base class for reactions to the robot orientation: lying on the back, a side or the face, and being returned to the
treads.

"""

from .. import robot

from .base import ThreadedBehavior


__all__ = [
    "BehaviorReactToRobotOrientation",
]


class BehaviorReactToRobotOrientation(ThreadedBehavior):
    """ Base class for reactions to an orientation. """

    #: The robot reports that it is picked up while it lies on its back, a side or its face.
    disabled_reaction_triggers = frozenset({
        "CliffDetected",
        "Hiccup",
        "RobotPickedUp",
    })

    #: Seconds to wait for the robot to be back on its treads after an animation.
    SETTLE_TIME = 1.0
    #: Seconds between checks of the robot state.
    POLL_INTERVAL = 0.05

    def _is_on_treads(self) -> bool:
        return self.cli.robot_orientation == robot.RobotOrientation.ON_THREADS

    def _wait_on_treads(self, timeout: float) -> bool:
        """ Wait for the robot to be on its treads. Return whether it is. """
        remaining = timeout
        while not self._is_on_treads() and remaining > 0.0 and not self.stop_event.is_set():
            self.stop_event.wait(self.POLL_INTERVAL)
            remaining -= self.POLL_INTERVAL
        return self._is_on_treads()
