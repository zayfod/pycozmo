"""

Base class for reactions to the robot orientation: lying on the back, a side or the face, and being returned to the
treads.

"""

from threading import Event, RLock, Thread, current_thread
from typing import Any

from .. import event
from .. import client
from .. import robot
from ..logger import logger

from .base import Behavior


__all__ = [
    "BehaviorReactToRobotOrientation",
]


class BehaviorReactToRobotOrientation(Behavior):
    """ Base class for reactions to an orientation. Runs _react() in a thread. """

    #: The robot reports that it is picked up while it lies on its back, a side or its face.
    disabled_reaction_triggers = frozenset({
        "CliffDetected",
        "Hiccup",
        "RobotPickedUp",
    })

    #: Seconds to wait for the robot to be back on its treads after an animation.
    SETTLE_TIME = 1.0
    #: Seconds between checks of the robot state.
    POLL_INTERVAL = 0.05
    #: Seconds to wait for an animation.
    ANIM_TIMEOUT = 10.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        self.stop_event = Event()
        # Keeps deactivate() from running between the stop check and the start of an animation.
        self.lock = RLock()
        self.thread: Thread | None = None
        self.anim_done = Event()
        #: Animation trigger that is playing.
        self.playing: str | None = None
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def activate(self) -> None:
        """ Start reacting. """
        self.stop_event.clear()
        self.thread = Thread(daemon=True, name="{}Thread".format(type(self).__name__), target=self._run)
        self.thread.start()

    def deactivate(self) -> None:
        """ Stop reacting. """
        with self.lock:
            self.stop_event.set()
            # Stop waiting for an animation.
            self.anim_done.set()
            self.cli.cancel_anim()
        thread = self.thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self.ANIM_TIMEOUT)
        self.thread = None

    def _on_animation_completed(self, cli: Any) -> None:
        self.anim_done.set()

    def _play(self, anim_trigger: str) -> None:
        with self.lock:
            if self.stop_event.is_set():
                return
            self.anim_done.clear()
            self.playing = anim_trigger
            self.cli.play_anim_group(anim_trigger)
        self.anim_done.wait(self.ANIM_TIMEOUT)
        self.playing = None

    def _is_on_treads(self) -> bool:
        return self.cli.robot_orientation == robot.RobotOrientation.ON_THREADS

    def _wait_on_treads(self, timeout: float) -> bool:
        """ Wait for the robot to be on its treads. Return whether it is. """
        remaining = timeout
        while not self._is_on_treads() and remaining > 0.0 and not self.stop_event.is_set():
            self.stop_event.wait(self.POLL_INTERVAL)
            remaining -= self.POLL_INTERVAL
        return self._is_on_treads()

    def _react(self) -> None:
        pass

    def _run(self) -> None:
        try:
            self._react()
        except Exception:
            logger.exception("Reacting to the robot orientation failed.")
        if not self.stop_event.is_set():
            self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)
