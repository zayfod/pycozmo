"""

Behavior base class.

"""

from typing import Any

from .. import event
from .. import client
from ..logger import logger


__all__ = [
    "Behavior",
]


class Behavior(event.Dispatcher):
    """ Behavior representation class. """

    #: Reaction triggers that are disabled while the behavior runs.
    disabled_reaction_triggers: frozenset[str] = frozenset()

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__()
        self.cli = cli
        self.conf = conf

    def get_id(self) -> str:
        """ Return the behavior ID. """
        return str(self.conf["behaviorID"])

    def activate(self) -> None:
        """ Start the behavior. Behaviors trigger EvtBehaviorDone when done. """
        logger.warning("Behavior '{}' not implemented.".format(self.get_id()))
        self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)

    def deactivate(self) -> None:
        """ Stop the behavior. """
        pass
