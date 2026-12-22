"""

ReactToCliff behavior.

"""

from .play_anim import BehaviorPlayAnim


__all__ = [
    "BehaviorReactToCliff",
]


class BehaviorReactToCliff(BehaviorPlayAnim):
    """ ReactToCliff behavior - currently, just plays animation. """

    def activate(self) -> None:
        """ Play the ReactToCliff animation trigger. """
        self.anim_triggers = ("ReactToCliff", )
        super().activate()
