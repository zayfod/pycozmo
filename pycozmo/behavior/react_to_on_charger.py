"""

ReactToOnCharger behavior.

"""

from threading import Event, Thread, current_thread
from typing import Any
import time

from .. import event
from .. import client
from .. import robot
from ..logger import logger, logger_behavior

from .base import Behavior


__all__ = [
    "BehaviorReactToOnCharger",
]


class BehaviorReactToOnCharger(Behavior):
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
        self.stop_event = Event()
        self.wake_event = Event()
        self.thread: Thread | None = None
        self.anim_done = Event()
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def activate(self) -> None:
        """ Start reacting to the charger. """
        self.stop_event.clear()
        self.wake_event.clear()
        self.thread = Thread(daemon=True, name="ReactToOnChargerThread", target=self._run)
        self.thread.start()

    def deactivate(self) -> None:
        """ Stop the behavior. """
        self.stop_event.set()
        # Stop waiting for an animation.
        self.anim_done.set()
        self.cli.cancel_anim()
        thread = self.thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self.ANIM_TIMEOUT)
        self.thread = None

    def wake(self) -> None:
        """ Cancel going to sleep and complete the behavior. """
        self.wake_event.set()

    def _on_animation_completed(self, cli: Any) -> None:
        self.anim_done.set()

    def _play(self, anim_trigger: str) -> None:
        if self.stop_event.is_set():
            return
        self.anim_done.clear()
        self.cli.play_anim_group(anim_trigger)
        self.anim_done.wait(self.ANIM_TIMEOUT)

    def _go_to_sleep(self) -> None:
        logger_behavior.info("Going to sleep on the charger.")
        self.cli.set_lift_height(robot.MIN_LIFT_HEIGHT.mm)
        for anim_trigger in self.SLEEP_ANIM_TRIGGERS:
            self._play(anim_trigger)

    def _done(self) -> bool:
        # The Cozmo app wakes the robot with the CancelIdleTimeout message. Without the app, leaving the charger
        # wakes it too.
        return self.stop_event.is_set() or self.wake_event.is_set() or not self.cli.robot_on_charger

    def _run(self) -> None:
        try:
            # TODO: Push an empty idle animation once the animation controller supports idle animations.
            # TODO: Play PlacedOnCharger with a lift-safe animation action, which keeps the lift from hitting the
            #  charger.
            sleep_deadline = time.monotonic() + self.sleep_time if self.sleep_time >= 0.0 else None
            self._play("PlacedOnCharger")
            while not self._done():
                if sleep_deadline is not None and time.monotonic() >= sleep_deadline:
                    sleep_deadline = None
                    self._go_to_sleep()
                self.stop_event.wait(self.POLL_INTERVAL)
        except Exception:
            logger.exception("Reacting to the charger failed.")
        if not self.stop_event.is_set():
            self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)
