"""

Behavior base class.

"""

from dataclasses import dataclass
from typing import Any
import math

from .. import event
from .. import client
from ..logger import logger


__all__ = [
    "BehaviorContext",
    "Behavior",
]


@dataclass(frozen=True)
class BehaviorContext:
    """ State that decides whether behaviors can run. Times are from time.monotonic(). """

    #: Current time.
    now: float
    #: Time the activity that chooses the behavior started.
    activity_start_time: float = -math.inf
    #: Time the robot last drove off its charger.
    drive_off_charger_time: float = -math.inf


class Behavior(event.Dispatcher):
    """
    Behavior representation class.

    The configuration is a behavior definition from Cozmo's resources. Without one, the behavior ID is the class name.
    """

    #: Reaction triggers that are disabled while the behavior runs.
    disabled_reaction_triggers: frozenset[str] = frozenset()

    def __init__(self, cli: client.Client, conf: Any = None) -> None:
        super().__init__()
        self.cli = cli
        self.conf = conf if conf is not None else {"behaviorID": type(self).__name__}

    def get_id(self) -> str:
        """ Return the behavior ID. """
        return str(self.conf["behaviorID"])

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the behavior can run now. Behaviors that are not implemented never run. """
        if type(self).activate is Behavior.activate:
            return False
        # Run strategies, e.g. ObstacleDetected, are not implemented.
        if "wantsToRunStrategyConfig" in self.conf:
            return False
        recent = self.conf.get("requiredRecentSwitchToParent_sec")
        if recent is not None and context.now - context.activity_start_time > float(recent):
            return False
        recent = self.conf.get("requiredRecentDriveOffCharger_sec")
        if recent is not None and context.now - context.drive_off_charger_time > float(recent):
            return False
        return True

    def activate(self) -> None:
        """ Start the behavior. Behaviors trigger EvtBehaviorDone when done. """
        logger.warning("Behavior '{}' not implemented.".format(self.get_id()))
        self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)

    def deactivate(self) -> None:
        """ Stop the behavior. """
        pass
