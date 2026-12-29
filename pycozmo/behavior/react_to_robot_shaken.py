"""

ReactToRobotShaken behavior.

"""

from typing import Any
import time

from .. import event
from .. import client
from .. import handling
from ..logger import logger_behavior

from .react_to_orientation import BehaviorReactToRobotOrientation


__all__ = [
    "BehaviorReactToRobotShaken",
]


class BehaviorReactToRobotShaken(BehaviorReactToRobotOrientation):
    """
    Look dizzy while shaken, then react more or less strongly, by how hard the robot was shaken.

    The behavior is activated when the robot starts being shaken.
    """

    disabled_reaction_triggers = frozenset({
        "CliffDetected",
        "Hiccup",
        "RobotPickedUp",
        "RobotFalling",
        "RobotOnBack",
        "RobotOnFace",
        "RobotOnSide",
        "ReturnedToTreads",
    })

    #: Peak shake level in mm/s^2 from which the reaction is medium. A gentle shake reaches about 10000.
    MEDIUM_LEVEL = 12000.0
    #: Peak shake level in mm/s^2 from which the reaction is hard. A hard shake reaches 16000-22000.
    HARD_LEVEL = 16000.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        self.shake_detector = handling.ShakeDetector()
        self.add_handler(event.EvtRobotStateUpdated, self._on_robot_state_updated)

    def activate(self) -> None:
        """ Start reacting. The robot is shaken. """
        self.shake_detector = handling.ShakeDetector()
        self.shake_detector.shaken = True
        super().activate()

    def _on_robot_state_updated(self, cli: client.Client) -> None:
        if self.shake_detector.update(time.monotonic(), cli.accel) and not self.shake_detector.shaken:
            # The shake loop animation is 6 s long. Stop it once the shaking stops.
            with self.lock:
                if self.playing == "DizzyShakeLoop":
                    self.cli.cancel_anim()
                    self.anim_done.set()

    def _react(self) -> None:
        while self.shake_detector.shaken and not self.stop_event.is_set():
            self._play("DizzyShakeLoop")
        self._play("DizzyShakeStop")
        peak = self.shake_detector.peak
        logger_behavior.info("Shaken with a peak level of {:.0f} mm/s^2.".format(peak))
        if peak >= self.HARD_LEVEL:
            self._play("DizzyReactionHard")
        elif peak >= self.MEDIUM_LEVEL:
            self._play("DizzyReactionMedium")
        else:
            self._play("DizzyReactionSoft")
        if self.cli.robot_picked_up:
            self._play("DizzyStillPickedUp")
