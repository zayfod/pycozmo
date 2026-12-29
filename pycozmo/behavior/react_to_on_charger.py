"""

ReactToOnCharger behavior.

"""

from threading import Event
from typing import Any
import time

from .. import client
from .. import event
from .. import robot
from ..logger import logger_behavior

from .base import ThreadedBehavior


__all__ = [
    "BehaviorReactToOnCharger",
]


class BehaviorReactToOnCharger(ThreadedBehavior):
    """
    React to being placed on the charger and go to sleep there.

    The robot plays the PlacedOnCharger animation, and the go to sleep animations after timeTilSleepAnimation_s
    seconds. The behavior keeps running until wake() is called or the robot leaves the charger.
    """

    #: Reaction triggers that are disabled while the behavior runs.
    disabled_reaction_triggers = frozenset({
        "CubeMoved",
        "FacePositionUpdated",
        "FistBump",
        "Frustration",
        "Hiccup",
        "NoPreDockPoses",
        "ObjectPositionUpdated",
        "PetInitialDetection",
        "RobotFalling",
        "Sparked",
        "UnexpectedMovement",
    })

    #: Animation triggers that make the robot go to sleep, played in sequence.
    SLEEP_ANIM_TRIGGERS = ("GoToSleepGetIn", "GoToSleepSleeping", "GoToSleepOff")
    #: Seconds between checks of the robot state.
    POLL_INTERVAL = 0.1
    #: Seconds to wait for an animation.
    ANIM_TIMEOUT = 60.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        # Negative values disable the timeouts.
        self.sleep_time = float(conf.get("timeTilSleepAnimation_s", -1.0))
        # TODO: Disconnect from the robot after timeTilDisconnection_s, like the Cozmo app.
        self.disconnect_time = float(conf.get("timeTilDisconnection_s", -1.0))
        self.wake_event = Event()
        self.add_handler(event.EvtRobotOnChargerChange, self._on_charger_change)

    def activate(self) -> None:
        """ Start reacting to the charger. """
        self.wake_event.clear()
        super().activate()

    def wake(self) -> None:
        """ Cancel going to sleep and complete the behavior. """
        with self.lock:
            self.wake_event.set()
            if self.playing is not None:
                self.anim_done.set()
                self.cli.cancel_anim()

    def _on_charger_change(self, cli: client.Client, on_charger: bool) -> None:
        if not on_charger:
            self.wake()

    def _go_to_sleep(self) -> None:
        logger_behavior.info("Going to sleep on the charger.")
        with self.lock:
            if self._done():
                return
            self.cli.set_lift_height(robot.MIN_LIFT_HEIGHT.mm)
        for anim_trigger in self.SLEEP_ANIM_TRIGGERS:
            self.play(anim_trigger)

    def _done(self) -> bool:
        # The Cozmo app wakes the robot with the CancelIdleTimeout message. Without the app, leaving the charger
        # wakes it too.
        return self.stop_event.is_set() or self.wake_event.is_set() or not self.cli.robot_on_charger

    def run(self) -> None:
        """ React to the charger, and go to sleep, until woken or off the charger. """
        # TODO: Push an empty idle animation once the animation controller supports idle animations.
        # TODO: Play PlacedOnCharger with a lift-safe animation action, which keeps the lift from hitting the
        #  charger.
        sleep_deadline = time.monotonic() + self.sleep_time if self.sleep_time >= 0.0 else None
        self.play("PlacedOnCharger")
        while not self._done():
            if sleep_deadline is not None and time.monotonic() >= sleep_deadline:
                sleep_deadline = None
                self._go_to_sleep()
            self.stop_event.wait(self.POLL_INTERVAL)
