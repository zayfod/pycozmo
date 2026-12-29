"""

PlayAnim behavior.

"""

from typing import Any

from .. import client

from .base import ThreadedBehavior


__all__ = [
    "BehaviorPlayAnim",
]


class BehaviorPlayAnim(ThreadedBehavior):
    """
    Play a sequence of animation triggers. Completes right away without any. Triggers without an animation group are
    skipped, and each animation is waited for up to ANIM_TIMEOUT seconds.
    """

    def __init__(self, cli: client.Client, conf: Any):
        super().__init__(cli, conf)
        self.anim_triggers = conf.get("animTriggers", [])

    def run(self) -> None:
        """ Play the animation triggers in sequence. """
        for anim_trigger in self.anim_triggers:
            self.play(anim_trigger)
