#!/usr/bin/env python
"""

Behavior example. A behavior is a self-contained piece of robot activity that can be started and stopped.

The LookAround behavior turns Cozmo to a random heading, then looks up and down. It shows how a behavior starts,
receives events while it is active (being picked up stops it early), reports that it is done, and stops.

"""

import math
import random
import threading
import time
from typing import Any

import pycozmo


class LookAround(pycozmo.behavior.Behavior):
    """ Turn to a random heading, then look up and down. Stop early when picked up. """

    def __init__(self, cli: pycozmo.Client, conf: dict[str, Any]) -> None:
        super().__init__(cli, conf)
        self.stopped = threading.Event()
        self.thread: threading.Thread | None = None
        # A behavior receives client events while it is active.
        self.add_handler(pycozmo.event.EvtRobotPickedUpChange, self.on_picked_up)

    def activate(self) -> None:
        # Behaviors must not block. Do the work in a thread.
        self.stopped.clear()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def deactivate(self) -> None:
        self.stopped.set()
        if self.thread:
            self.thread.join()
        self.cli.stop_all_motors()
        self.cli.set_all_backpack_lights(pycozmo.lights.off_light)

    def on_picked_up(self, cli: pycozmo.Client, state: bool) -> None:
        if state:
            print("Picked up - stopping.")
            self.stopped.set()

    def run(self) -> None:
        self.cli.set_all_backpack_lights(pycozmo.lights.blue_light)
        angle = random.uniform(-math.pi / 2.0, math.pi / 2.0)
        print("Turning {:.0f} degrees.".format(math.degrees(angle)))
        self.cli.turn_in_place(angle)
        self.stopped.wait(2.0)
        for head_angle in (pycozmo.robot.MAX_HEAD_ANGLE, pycozmo.robot.MIN_HEAD_ANGLE):
            if self.stopped.is_set():
                break
            self.cli.set_head_angle(head_angle.radians)
            self.stopped.wait(1.0)
        # Tell whoever activated the behavior that it is done.
        self.cli.conn.post_event(pycozmo.event.EvtBehaviorDone, self.cli)


with pycozmo.connect() as cli:

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        look_around = LookAround(cli, {"behaviorID": "LookAround"})
        for i in range(3):
            cli.activate_behavior(look_around)
            cli.wait_for(pycozmo.event.EvtBehaviorDone, timeout=30.0)
            cli.deactivate_behavior(look_around)
            print("Done.")
