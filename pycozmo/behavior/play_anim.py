"""

PlayAnim behavior.

"""

from typing import Any

from .. import event
from .. import client

from .base import Behavior


__all__ = [
    "BehaviorPlayAnim",
]


class BehaviorPlayAnim(Behavior):
    """ Play a sequence of animation triggers. """

    def __init__(self, cli: client.Client, conf: Any):
        super().__init__(cli, conf)
        self.anim_triggers = conf.get("animTriggers", [])
        self.current_trigger = 0
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def activate(self) -> None:
        """ Play the animation triggers in sequence. Completes right away without any. """
        self.current_trigger = 0
        self._play_next()

    def _play_next(self) -> None:
        if self.current_trigger < len(self.anim_triggers):
            anim_trigger = self.anim_triggers[self.current_trigger]
            self.current_trigger += 1
            self.cli.play_anim_group(anim_trigger)
        else:
            self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)

    def _on_animation_completed(self, cli: Any) -> None:
        self._play_next()

    def deactivate(self) -> None:
        """ Cancel the animation. """
        self.cli.cancel_anim()
