"""

Behavior reading from Cozmo's resources.

"""

from typing import Any
import os
import time

from .. import client
from ..json_loader import get_json_files, load_json_file
from ..logger import logger

from .base import Behavior
from .drive_off_charger import BehaviorDriveOffCharger
from .play_anim import BehaviorPlayAnim
from .play_arbitrary_anim import BehaviorPlayArbitraryAnim
from .pounce_on_motion import BehaviorPounceOnMotion
from .react_to_cliff import BehaviorReactToCliff
from .react_to_on_charger import BehaviorReactToOnCharger
from .react_to_pickup import BehaviorReactToPickup
from .react_to_returned_to_treads import BehaviorReactToReturnedToTreads
from .react_to_robot_on_back import BehaviorReactToRobotOnBack
from .react_to_robot_on_face import BehaviorReactToRobotOnFace
from .react_to_robot_on_side import BehaviorReactToRobotOnSide
from .react_to_robot_shaken import BehaviorReactToRobotShaken
from .reaction_trigger import ReactionTrigger
from .singing import BehaviorSinging


__all__ = [
    "get_behavior_class_from_dict",
    "load_behaviors",
    "load_reaction_trigger_behavior_map",
]


def get_behavior_class_from_dict(data: dict[str, Any]) -> type[Behavior]:
    """ Choose a behavior class, based on the behaviorClass JSON attribute. """
    class_map = {
        "PlayAnim": BehaviorPlayAnim,
        "PlayArbitraryAnim": BehaviorPlayArbitraryAnim,
        "ReactToCliff": BehaviorReactToCliff,
        "DriveOffCharger": BehaviorDriveOffCharger,
        "PounceOnMotion": BehaviorPounceOnMotion,
        "ReactToOnCharger": BehaviorReactToOnCharger,
        "ReactToPickup": BehaviorReactToPickup,
        "ReactToRobotOnBack": BehaviorReactToRobotOnBack,
        "ReactToRobotOnFace": BehaviorReactToRobotOnFace,
        "ReactToRobotOnSide": BehaviorReactToRobotOnSide,
        "ReactToReturnedToTreads": BehaviorReactToReturnedToTreads,
        "ReactToRobotShaken": BehaviorReactToRobotShaken,
        "Singing": BehaviorSinging,
    }
    cls = class_map.get(data["behaviorClass"], Behavior)
    return cls


def load_behaviors(resource_dir: str, cli: client.Client) -> dict[str, Behavior]:
    """ Load behaviors from Cozmo's resources, by behavior ID. """

    start_time = time.perf_counter()

    behavior_files = get_json_files(
        resource_dir, [os.path.join('cozmo_resources', 'config', 'engine', 'behaviorSystem', 'behaviors')])
    behaviors = {}
    for filename in behavior_files:
        data = load_json_file(filename)
        cls = get_behavior_class_from_dict(data)
        behaviors[data['behaviorID']] = cls(cli, data)

    logger.debug("Loaded {} behaviors in {:.02f} s.".format(len(behaviors), time.perf_counter() - start_time))

    return behaviors


def load_reaction_trigger_behavior_map(resource_dir: str) -> dict[str, ReactionTrigger]:
    """ Load the behaviors that react to reaction triggers, by reaction trigger name. """

    start_time = time.perf_counter()

    reaction_trigger_behavior_map = {}
    filename = os.path.join(resource_dir, 'cozmo_resources', 'config',
                            'engine', 'behaviorSystem', 'reactionTrigger_behavior_map.json')

    json_data = load_json_file(filename)
    for trigger in json_data['reactionTriggerBehaviorMap']:
        reaction_trigger_behavior_map[trigger['reactionTrigger']] = ReactionTrigger.from_json(trigger)

    logger.debug("Loaded {} entry reaction trigger behavior map in {:.02f} s.".format(
        len(reaction_trigger_behavior_map), time.perf_counter() - start_time))

    return reaction_trigger_behavior_map
