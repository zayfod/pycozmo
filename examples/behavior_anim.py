#!/usr/bin/env python
"""

Animation behavior example. A behavior that plays one of Cozmo's animations, chosen at random.

Cozmo's idle behaviors pick from a few animation groups, some more often than others. The Bored behavior does the
same: it picks one of four animation groups by weight, plays it, and is done when the animation ends. The animations
come from Cozmo's resources. See the pycozmo_resources tool.

"""

import random
import time
from typing import Any

import pycozmo


# Animation groups and their weights. A higher weight is picked more often.
ANIMATION_GROUPS = {
    "NothingToDoBoredEvent": 3,
    "HikingLookAround": 2,
    "CodeLabSneeze": 1,
    "Hiccup": 1,
}


class Bored(pycozmo.behavior.Behavior):
    """ Play one of the animation groups, chosen at random by weight. """

    def __init__(self, cli: pycozmo.Client, conf: dict[str, Any]) -> None:
        super().__init__(cli, conf)
        # A behavior receives client events while it is active.
        self.add_handler(pycozmo.event.EvtAnimationCompleted, self.on_animation_completed)

    def activate(self) -> None:
        name = random.choices(list(ANIMATION_GROUPS), weights=list(ANIMATION_GROUPS.values()))[0]
        print("Playing {}.".format(name))
        self.cli.play_anim_group(name)

    def deactivate(self) -> None:
        self.cli.cancel_anim()

    def on_animation_completed(self, cli: pycozmo.Client) -> None:
        self.cli.conn.post_event(pycozmo.event.EvtBehaviorDone, self.cli)


with pycozmo.connect() as cli:

    # Load Cozmo's animations - one time.
    cli.load_anims()

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        bored = Bored(cli, {"behaviorID": "Bored"})
        for i in range(5):
            cli.activate_behavior(bored)
            cli.wait_for(pycozmo.event.EvtBehaviorDone, timeout=30.0)
            cli.deactivate_behavior(bored)
            time.sleep(1.0)
