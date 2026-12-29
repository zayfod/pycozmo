#!/usr/bin/env python
"""

Activity example. An activity chooses which behavior to run next.

Three simple behaviors (LookUp, Nod and Wiggle) are chosen by an activity with a scoring behavior chooser: the
behavior with the highest score runs. A cooldown keeps a behavior from being chosen for a while after it runs, so
LookUp, which scores highest, runs at most every 20 seconds, and Nod and Wiggle fill the time in between.

"""

import math
import threading
import time

import pycozmo


class Gesture(pycozmo.behavior.Behavior):
    """ A short gesture, done in a thread. Reports that the behavior is done when the gesture ends. """

    def activate(self) -> None:
        threading.Thread(target=self.run_gesture, daemon=True).start()

    def run_gesture(self) -> None:
        self.gesture()
        self.cli.conn.post_event(pycozmo.event.EvtBehaviorDone, self.cli)

    def gesture(self) -> None:
        pass


class LookUp(Gesture):
    def gesture(self) -> None:
        self.cli.set_all_backpack_lights(pycozmo.lights.blue_light)
        self.cli.set_head_angle(pycozmo.robot.MAX_HEAD_ANGLE.radians)
        time.sleep(2.0)
        self.cli.set_head_angle(0.0)
        self.cli.set_all_backpack_lights(pycozmo.lights.off_light)
        time.sleep(1.0)


class Nod(Gesture):
    def gesture(self) -> None:
        for angle in (0.4, -0.2, 0.4, -0.2, 0.0):
            self.cli.set_head_angle(angle)
            time.sleep(0.4)


class Wiggle(Gesture):
    def gesture(self) -> None:
        for angle in (20.0, -40.0, 20.0):
            self.cli.turn_in_place(math.radians(angle))
            time.sleep(1.0)


with pycozmo.connect() as cli:

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        # The scoring behavior chooser picks the behavior with the highest score. LookUp scores highest, but its
        # cooldown keeps it from running more often than every 20 s.
        chooser = pycozmo.activity.BehaviorChooser("Scoring")
        chooser.add(LookUp(cli), score=2.0, cooldown=20.0)
        chooser.add(Nod(cli), score=1.0, cooldown=5.0)
        chooser.add(Wiggle(cli), score=1.0, cooldown=5.0)
        activity = pycozmo.activity.BehaviorsActivity("Fidget", chooser)

        start_time = time.monotonic()
        activity.start(start_time)
        while time.monotonic() - start_time < 60.0:
            now = time.monotonic()
            behavior = activity.choose_behavior(pycozmo.behavior.BehaviorContext(now))
            if behavior is None:
                # Every behavior is cooling down.
                time.sleep(0.5)
                continue
            print("{:4.0f} s: {}".format(now - start_time, behavior.get_id()))
            cli.activate_behavior(behavior)
            cli.wait_for(pycozmo.event.EvtBehaviorDone, timeout=30.0)
            cli.deactivate_behavior(behavior)
