"""

PounceOnMotion behavior.

"""

from threading import Event, Lock, Thread, current_thread
from typing import Any
import math
import random
import time

from .. import event
from .. import client
from .. import motion_detector
from .. import robot
from .. import vision
from ..logger import logger, logger_behavior

from .base import Behavior


__all__ = [
    "BehaviorPounceOnMotion",
]


class BehaviorPounceOnMotion(Behavior):
    """
    Pounce on motion on the ground in front of the robot, e.g. a finger.

    The robot looks down, turns toward motion and pounces on it with the lift when it is in front of it. It succeeds
    when the lift is stopped by something. It gets bored when it sees no motion for a while.
    """

    #: Head angle for looking at the ground in front of the robot.
    HEAD_ANGLE = robot.MIN_HEAD_ANGLE.radians
    #: Largest turn angle to motion that the robot pounces on without turning first.
    POUNCE_ANGLE = math.radians(12.0)
    #: Smallest fraction of the image height, from the top, that the bottom of motion has to reach, to be near
    #: enough to pounce on.
    POUNCE_MIN_Y = 0.25
    #: Lift height above which a pounce caught something.
    CAUGHT_LIFT_HEIGHT = robot.MIN_LIFT_HEIGHT.mm + 8.0
    #: Seconds to wait for an animation.
    ANIM_TIMEOUT = 10.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        self.bored_time = float(conf.get("maxNoGroundMotionBeforeBored_running_Sec", 20.0))
        self.back_up_distance = float(conf.get("backUpDistance", -50.0))
        self.time_before_rotate = float(conf.get("timeBeforeRotate_Sec", 6.0))
        self.search_amplitude = math.radians(float(conf.get("searchAmplitudeDeg", 90.0)))
        self.odds_of_pouncing_on_turn = float(conf.get("oddsOfPouncingOnTurn", 0.0))
        self.stop_flag = False
        self.thread: Thread | None = None
        self.lock = Lock()
        self.motion: motion_detector.Motion | None = None
        self.anim_done = Event()
        self.add_handler(event.EvtMotionDetected, self._on_motion)
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def activate(self) -> None:
        """ Start pouncing on motion. """
        self.stop_flag = False
        with self.lock:
            self.motion = None
        self.thread = Thread(daemon=True, name="PounceOnMotionThread", target=self._run)
        self.thread.start()

    def deactivate(self) -> None:
        """ Stop pouncing. """
        self.stop_flag = True
        # Stop waiting for an animation.
        self.anim_done.set()
        self.cli.cancel_anim()
        thread = self.thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self.ANIM_TIMEOUT)
        self.thread = None

    def _on_motion(self, cli: Any, motion: motion_detector.Motion) -> None:
        with self.lock:
            self.motion = motion

    def _take_motion(self) -> motion_detector.Motion | None:
        with self.lock:
            motion = self.motion
            self.motion = None
        return motion

    def _on_animation_completed(self, cli: Any) -> None:
        self.anim_done.set()

    def _play(self, anim_trigger: str) -> None:
        if self.stop_flag:
            return
        self.anim_done.clear()
        self.cli.play_anim_group(anim_trigger)
        self.anim_done.wait(self.ANIM_TIMEOUT)

    def _wait_still(self, timeout: float = 5.0) -> None:
        """ Wait for the robot to start and stop moving. """
        time.sleep(0.2)
        deadline = time.monotonic() + timeout
        while self.cli.vision.is_robot_moving() and time.monotonic() < deadline and not self.stop_flag:
            time.sleep(0.05)
        # Forget motion seen while moving.
        self._take_motion()

    def _look_down(self) -> None:
        self.cli.set_head_angle(self.HEAD_ANGLE)
        self.cli.set_lift_height(robot.MAX_LIFT_HEIGHT.mm)
        self._wait_still()

    def _pounce(self) -> None:
        self._play("PouncePounce")
        caught = self.cli.lift_position.height.mm > self.CAUGHT_LIFT_HEIGHT
        logger.info("Pounce {}.".format("caught something" if caught else "missed"))
        self._play("PounceSuccess" if caught else "PounceFail")
        if self.back_up_distance and not self.stop_flag:
            self.cli.drive_straight(self.back_up_distance, 50.0)
        self._look_down()

    def _run(self) -> None:
        try:
            self._play("PounceInitial")
            self._look_down()
            last_motion_time = time.monotonic()
            last_search_time = last_motion_time
            while not self.stop_flag:
                now = time.monotonic()
                if now - last_motion_time > self.bored_time:
                    break
                motion = self._take_motion()
                if motion is None:
                    if now - last_search_time > self.time_before_rotate:
                        # Look around for motion.
                        self.cli.turn_in_place(random.uniform(-self.search_amplitude, self.search_amplitude) / 2.0)
                        self._wait_still()
                        last_search_time = time.monotonic()
                    time.sleep(0.05)
                    continue
                turn_angle, _ = vision.get_image_point_angles(self.cli, *motion.centroid)
                # The bottom of the moving area is closest to the robot.
                near = motion.box[3] >= self.POUNCE_MIN_Y * 240
                logger_behavior.debug("Motion {:.1%} at ({:.0f}, {:.0f}), bottom {}, turn {:.0f} degrees, {}.".format(
                    motion.area, motion.centroid[0], motion.centroid[1], motion.box[3], math.degrees(turn_angle),
                    "near" if near else "far"))
                if not near:
                    # Only motion on the ground near the robot keeps it interested.
                    continue
                last_motion_time = last_search_time = now
                if abs(turn_angle) > self.POUNCE_ANGLE:
                    logger.info("Turning {:.0f} degrees toward motion.".format(math.degrees(turn_angle)))
                    self.cli.turn_in_place(turn_angle)
                    self._wait_still()
                    if random.random() < self.odds_of_pouncing_on_turn:
                        self._pounce()
                else:
                    self._pounce()
            self._play("PounceGetOut")
        except Exception:
            logger.exception("Pounce on motion failed.")
        if not self.stop_flag:
            self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)
