#!/usr/bin/env python
"""

Brain example. The brain runs an activity whenever nothing else runs, and reactions that interrupt it.

The activity chooses between two simple behaviors, Nod and Wiggle. Picking Cozmo up interrupts them with the Surprised
reaction, which raises the lift and lights the backpack red until Cozmo is put down. Then the activity continues.

"""

import math
import time

import pycozmo


# A ThreadedBehavior runs run() in a thread, since behaviors must not block, and is done when run() returns. A
# reaction can stop it at any time, which sets stop_event.
class Nod(pycozmo.behavior.ThreadedBehavior):
    def run(self) -> None:
        for angle in (0.4, -0.2, 0.4, -0.2, 0.0):
            if self.stop_event.wait(0.4):
                break
            self.cli.set_head_angle(angle)
        self.stop_event.wait(1.0)


class Wiggle(pycozmo.behavior.ThreadedBehavior):
    def run(self) -> None:
        for angle in (20.0, -40.0, 20.0):
            if self.stop_event.is_set():
                break
            self.cli.turn_in_place(math.radians(angle))
            self.stop_event.wait(1.0)


class Surprised(pycozmo.behavior.Behavior):
    """ Raise the lift and light the backpack red until put down. """

    def __init__(self, cli: pycozmo.Client) -> None:
        super().__init__(cli)
        # A behavior receives client events while it is active.
        self.add_handler(pycozmo.event.EvtRobotPickedUpChange, self.on_picked_up)

    def activate(self) -> None:
        print("Picked up!")
        self.cli.set_all_backpack_lights(pycozmo.lights.red_light)
        self.cli.set_lift_height(pycozmo.robot.MAX_LIFT_HEIGHT.mm)

    def deactivate(self) -> None:
        self.cli.set_all_backpack_lights(pycozmo.lights.off_light)
        self.cli.set_lift_height(pycozmo.robot.MIN_LIFT_HEIGHT.mm)

    def on_picked_up(self, cli: pycozmo.Client, state: bool) -> None:
        if not state:
            print("Put down.")
            self.done()


with pycozmo.connect() as cli:

    # The activity: Nod and Wiggle, chosen at random, since they score the same.
    chooser = pycozmo.activity.BehaviorChooser("Scoring")
    chooser.add(Nod(cli))
    chooser.add(Wiggle(cli))
    activity = pycozmo.activity.BehaviorsActivity("Fidget", chooser)

    # Reactions, by reaction trigger. See pycozmo.brain.REACTION_TRIGGERS.
    reactions = {"RobotPickedUp": Surprised(cli)}

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        brain = pycozmo.brain.Brain(cli, activity=activity, reactions=reactions)
        brain.start()
        print("Running for 60 seconds. Pick Cozmo up to surprise it.")
        time.sleep(60.0)
        brain.stop()
