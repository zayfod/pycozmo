"""

PlayArbitraryAnim behavior.

"""

from .play_anim import BehaviorPlayAnim


__all__ = [
    "BehaviorPlayArbitraryAnim",
]


class BehaviorPlayArbitraryAnim(BehaviorPlayAnim):
    """ Play a random animation trigger. """

    def activate(self) -> None:
        """ Play the first animation trigger. """
        # TODO: Pick random animation trigger and put it in sequence
        super().activate()
