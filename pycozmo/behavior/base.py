"""

Behavior base class.

"""

from dataclasses import dataclass
from threading import Event, RLock, Thread, current_thread
from typing import Any
import math

from .. import event
from .. import client
from ..logger import logger


__all__ = [
    "BehaviorContext",
    "Behavior",
    "ThreadedBehavior",
]


@dataclass(frozen=True)
class BehaviorContext:
    """ State that decides whether behaviors can run. Times are from time.monotonic(). """

    #: Current time.
    now: float
    #: Time the activity that chooses the behavior started.
    activity_start_time: float = -math.inf
    #: Time the robot last drove off its charger.
    drive_off_charger_time: float = -math.inf


class Behavior(event.Dispatcher):
    """
    Behavior representation class.

    The configuration is a behavior definition from Cozmo's resources. Without one, the behavior ID is the class name.
    """

    #: Reaction triggers that are disabled while the behavior runs.
    disabled_reaction_triggers: frozenset[str] = frozenset()

    def __init__(self, cli: client.Client, conf: Any = None) -> None:
        super().__init__()
        self.cli = cli
        self.conf = conf if conf is not None else {"behaviorID": type(self).__name__}

    def get_id(self) -> str:
        """ Return the behavior ID. """
        return str(self.conf["behaviorID"])

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the behavior can run now. Behaviors that are not implemented never run. """
        if type(self).activate is Behavior.activate:
            return False
        # Run strategies, e.g. ObstacleDetected, are not implemented.
        if "wantsToRunStrategyConfig" in self.conf:
            return False
        recent = self.conf.get("requiredRecentSwitchToParent_sec")
        if recent is not None and context.now - context.activity_start_time > float(recent):
            return False
        recent = self.conf.get("requiredRecentDriveOffCharger_sec")
        if recent is not None and context.now - context.drive_off_charger_time > float(recent):
            return False
        return True

    def activate(self) -> None:
        """ Start the behavior. Behaviors call done() when done. """
        logger.warning("Behavior '{}' not implemented.".format(self.get_id()))
        self.done()

    def deactivate(self) -> None:
        """ Stop the behavior. """
        pass

    def done(self) -> None:
        """ Report that the behavior has completed, with EvtBehaviorDone. """
        self.cli.conn.post_event(event.EvtBehaviorDone, self.cli, self)


class ThreadedBehavior(Behavior):
    """
    Behavior that runs run() in a thread, and completes when it returns, unless it was deactivated.

    run() can play animations with play(), which waits for them, and should end soon after stop_event is set.
    """

    #: Seconds to wait for an animation. The longest of Cozmo's animations in an animation group takes 25 s.
    ANIM_TIMEOUT = 30.0

    def __init__(self, cli: client.Client, conf: Any = None) -> None:
        super().__init__(cli, conf)
        #: Set when the behavior is deactivated.
        self.stop_event = Event()
        # Keeps deactivate() from running between the stop check and the start of an animation.
        self.lock = RLock()
        self.thread: Thread | None = None
        self.anim_done = Event()
        #: Animation trigger that is playing.
        self.playing: str | None = None
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the behavior can run now. Behaviors without run() never run. """
        return type(self).run is not ThreadedBehavior.run and super().wants_to_run(context)

    def activate(self) -> None:
        """ Start run() in a thread. """
        self.stop_event.clear()
        self.thread = Thread(daemon=True, name="{}Thread".format(type(self).__name__), target=self._run)
        self.thread.start()

    def deactivate(self) -> None:
        """ Stop the behavior, cancel its animation, if one plays, and wait for run() to return. """
        with self.lock:
            self.stop_event.set()
            if self.playing is not None:
                # Stop waiting for the animation.
                self.anim_done.set()
                self.cli.cancel_anim()
        thread = self.thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self.ANIM_TIMEOUT)
        self.thread = None

    def run(self) -> None:
        """ Run the behavior. Called in the behavior thread. """
        pass

    def play(self, anim_trigger: str) -> None:
        """
        Play an animation group and wait for it to complete, for up to ANIM_TIMEOUT seconds. Does nothing once the
        behavior is stopped.
        """
        with self.lock:
            if self._done():
                return
            self.anim_done.clear()
            self.playing = anim_trigger
            found = self.cli.play_anim_group(anim_trigger)
        if found:
            self.anim_done.wait(self.ANIM_TIMEOUT)
        with self.lock:
            self.playing = None

    def _done(self) -> bool:
        """ Return whether this behavior should stop issuing animations. """
        return self.stop_event.is_set()

    def _on_animation_completed(self, cli: Any) -> None:
        self.anim_done.set()

    def _run(self) -> None:
        try:
            self.run()
        except Exception:
            logger.exception("Behavior '{}' failed.".format(self.get_id()))
        if not self.stop_event.is_set():
            self.done()
