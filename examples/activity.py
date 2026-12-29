#!/usr/bin/env python
"""

Activity example. An activity chooses which behavior to run next.

Three simple behaviors (LookUp, Nod and Wiggle) are chosen by an activity with a scoring behavior chooser: the
behavior with the highest score runs. A repetition penalty lowers a behavior's score for a while after it runs, so
LookUp, which scores highest, runs at most every 20 seconds, and Nod and Wiggle fill the time in between.

"""

import math
import threading
import time
from typing import Any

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


def penalty(seconds: float) -> dict[str, Any]:
    """ A repetition penalty that keeps a behavior from running again for a number of seconds. """
    return {"nodes": [{"x": 0.0, "y": 0.0}, {"x": seconds, "y": 0.0}, {"x": seconds + 0.1, "y": 1.0}]}


# An activity in the same format as Cozmo's activity files. The scoring behavior chooser picks the behavior with the
# highest score. LookUp scores highest, but its repetition penalty keeps it from running more often than every 20 s.
ACTIVITY = {
    "activityID": "Fidget",
    "activityType": "BehaviorsOnly",
    "activityStrategy": {"type": "Simple"},
    "behaviorChooser": {
        "type": "Scoring",
        "behaviors": [
            {"behaviorID": "LookUp", "scoring": {"flatScore": 2.0, "repetitionPenalty": penalty(20.0)}},
            {"behaviorID": "Nod", "scoring": {"flatScore": 1.0, "repetitionPenalty": penalty(5.0)}},
            {"behaviorID": "Wiggle", "scoring": {"flatScore": 1.0, "repetitionPenalty": penalty(5.0)}},
        ],
    },
}


with pycozmo.connect() as cli:

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        behaviors: dict[str, pycozmo.behavior.Behavior] = {
            "LookUp": LookUp(cli, {"behaviorID": "LookUp"}),
            "Nod": Nod(cli, {"behaviorID": "Nod"}),
            "Wiggle": Wiggle(cli, {"behaviorID": "Wiggle"}),
        }
        activity = pycozmo.activity.BehaviorsActivity.from_json(ACTIVITY)

        start_time = time.monotonic()
        activity.start(start_time)
        while time.monotonic() - start_time < 60.0:
            now = time.monotonic()
            behavior_id = activity.choose_behavior(behaviors, pycozmo.behavior.BehaviorContext(now))
            if behavior_id is None:
                # Every behavior is held back by its repetition penalty.
                time.sleep(0.5)
                continue
            print("{:4.0f} s: {}".format(now - start_time, behavior_id))
            behavior = behaviors[behavior_id]
            cli.activate_behavior(behavior)
            cli.wait_for(pycozmo.event.EvtBehaviorDone, timeout=30.0)
            cli.deactivate_behavior(behavior)
