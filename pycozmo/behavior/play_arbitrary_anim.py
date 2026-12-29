"""

PlayArbitraryAnim behavior.

"""

from .play_anim import BehaviorPlayAnim


__all__ = [
    "BehaviorPlayArbitraryAnim",
]


class BehaviorPlayArbitraryAnim(BehaviorPlayAnim):
    """
    Play animation triggers chosen by the application, in anim_triggers. Its JSON lists none: the Cozmo app sets them
    before it plays the behavior. No activity uses it.
    """
