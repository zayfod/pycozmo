"""

Brain class - high level behavior and emotion engine.

"""

from threading import Lock, Thread
from queue import Queue, Empty
from collections.abc import Callable, Mapping
from functools import partial
from typing import Any
import math
import os
import time

from .logger import logger, logger_reaction, logger_behavior
from . import client
from . import event
from . import emotions
from . import handling
from . import json_loader
from . import motion_detector
from . import needs as needs_module
from . import vision
from . import behavior
from . import activity as activity_module
from . import util
from . import robot


__all__ = [
    "Brain"
]


#: Behavior that pounces on motion.
POUNCE_BEHAVIOR_ID = "PounceOnMotion_Socialize"
#: Seconds after a behavior ends before pouncing on motion again.
POUNCE_COOLDOWN = 30.0
#: Smallest fraction of the image that has to move to pounce on it.
POUNCE_MIN_AREA = 0.01
#: Seconds between turns toward motion at the edges of the camera image.
TURN_INTERVAL = 3.0
#: Seconds between emotion updates.
HEARTBEAT_INTERVAL = 1.0
#: Seconds between hiccups.
HICCUP_INTERVAL = 60.0
#: Reaction triggers for orientations, once they have held.
ORIENTATION_TRIGGERS = {
    robot.RobotOrientation.ON_THREADS: "ReturnedToTreads",
    robot.RobotOrientation.ON_BACK: "RobotOnBack",
    robot.RobotOrientation.ON_FACE: "RobotOnFace",
    robot.RobotOrientation.ON_LEFT_SIDE: "RobotOnSide",
    robot.RobotOrientation.ON_RIGHT_SIDE: "RobotOnSide",
}
#: Reaction triggers that the brain posts.
REACTION_TRIGGERS = (
    "CliffDetected", "Hiccup", "PlacedOnCharger", "RobotFalling", "RobotOnBack", "RobotOnFace", "RobotOnSide",
    "RobotPickedUp", "RobotShaken", "ReturnedToTreads",
)


class Brain:
    """
    Cozmo robot brain class.

    The brain runs an activity, which chooses the next behavior whenever no behavior runs, and reactions, which
    interrupt it. Reactions are behaviors that run on reaction triggers, given by name. See REACTION_TRIGGERS.
    While running, the reaction thread activates and deactivates behaviors.

    Without an activity, the brain runs Cozmo's Freeplay activity, with Cozmo's behaviors, reactions, emotions and
    motion detection, loaded from Cozmo's resources. With an activity, it uses only the activity and the reactions.
    """

    def __init__(self, cli: client.Client, activity: activity_module.Activity | None = None,
                 reactions: Mapping[str, behavior.Behavior] | None = None) -> None:
        super().__init__()

        self.cli = cli

        #: Activities by ID, from Cozmo's resources.
        self.activities: dict[str, activity_module.Activity] = {}
        #: Behaviors by ID, from Cozmo's resources.
        self.behaviors: dict[str, behavior.Behavior] = {}
        #: Reaction behaviors by reaction trigger.
        self.reactions: dict[str, behavior.Behavior] = dict(reactions or {})
        self.emotion_types: dict[str, emotions.EmotionType] = {}
        self.emotion_events: dict[str, emotions.EmotionEvent] = {}
        self.vision_config: dict[str, Any] = {}
        #: Repair, energy and play levels. Full, without decay, unless changed.
        self.needs = needs_module.Needs()
        if activity is None:
            activity = self.load_resources()
        #: Activity that chooses the next behavior when no behavior runs.
        self.activity = activity

        # Reaction triggers, and calls to make, for the reaction thread. None wakes it up, e.g. to stop it.
        self.reaction_queue: Queue[str | Callable[[], None] | None] = Queue()

        self.stop_flag = False
        self._peripheral_turn_lock = Lock()
        self.reaction_thread = Thread(daemon=True, name="ReactionThread", target=self.reaction_thread_run)
        self.next_hiccup_time = 0.0

        # Current behavior
        self.behavior: behavior.Behavior | None = None
        self.behavior_end_time = 0.0
        self.last_turn_time = 0.0
        self.drive_off_charger_time = -math.inf
        # Whether the robot was put on its charger, rather than starting on it. Freeplay pauses until it leaves.
        self.placed_on_charger = False
        # Robot state messages received. Freeplay waits for the first one, e.g. to know whether the robot is on its
        # charger.
        self.robot_states = 0
        self.shake_detector = handling.ShakeDetector()
        # Whether RobotShaken was posted for the current shake.
        self.shake_posted = False
        self.orientation_filter = handling.OrientationFilter()

        self._event_handlers = {
            evt: self.cli.add_handler(evt, handler)
            for evt, handler in (
                (event.EvtBehaviorDone, self.on_behavior_done),
                (event.EvtRobotStateUpdated, self.on_robot_state_updated),
                (event.EvtCliffDetectedChange, self.on_cliff_detected),
                (event.EvtRobotPickedUpChange, self.on_robot_picked_up_change),
                (event.EvtRobotFallingChange, self.on_robot_falling_change),
                (event.EvtRobotOnChargerChange, self.on_robot_on_charger_change),
                (event.EvtMotionDetected, self.on_motion_detected),
                (event.EvtPeripheralMotion, self.on_peripheral_motion),
            )
        }

    def load_resources(self) -> activity_module.Activity:
        """ Load Cozmo's activities, behaviors, reactions, emotions and needs, and return the Freeplay activity. """
        util.check_assets()

        start_time = time.perf_counter()
        resource_dir = str(util.get_cozmo_asset_dir())
        self.activities = activity_module.load_activities(resource_dir)
        self.behaviors = behavior.load_behaviors(resource_dir, self.cli)
        for trigger, reaction in behavior.load_reaction_trigger_behavior_map(resource_dir).items():
            b = self.behaviors.get(reaction.behavior_id)
            if b is not None:
                self.reactions.setdefault(trigger, b)
        self.emotion_types = emotions.load_emotion_types(resource_dir)
        self.emotion_events = emotions.load_emotion_events(resource_dir)
        self.needs = needs_module.Needs(needs_module.load_needs_config(resource_dir))
        for act in self.activities.values():
            if isinstance(act, activity_module.NeedBasedCooldownActivity):
                act.needs = self.needs
        self.cli.load_anims()
        self.vision_config = json_loader.load_json_file(
            os.path.join(resource_dir, "cozmo_resources", "config", "engine", "vision_config.json"))
        logger.info("Loaded resources in {:.02f} s.".format(time.perf_counter() - start_time))

        freeplay = self.activities.get("Freeplay")
        if not isinstance(freeplay, activity_module.FreeplayActivity):
            raise ValueError("Failed to find the Freeplay activity.")
        return freeplay

    def start(self) -> None:
        """ Start the brain thread. """
        # Connect to robot
        self.reaction_thread.start()

        self.cli.enable_stop_on_cliff(True)

        vision_modes = self.vision_config.get("InitialVisionModes", {})
        if vision_modes.get("DetectingMotion"):
            detector = motion_detector.MotionDetector.from_config(self.vision_config.get("MotionDetector", {}))
            self.cli.vision.enable_motion_detection(detector=detector)
            self.cli.enable_camera(enable=True, color=False)

    def stop(self) -> None:
        """ Stop the brain thread and deactivate its current behavior. """
        with self._peripheral_turn_lock:
            self.stop_flag = True
            for evt, handler in self._event_handlers.items():
                self.cli.del_handler(evt, handler)
            self._event_handlers.clear()
        self.cli.vision.stop()
        self.reaction_queue.put(None)
        if self.reaction_thread.is_alive():
            self.reaction_thread.join()
        self.deactivate_behavior()

    def on_behavior_done(self, cli: client.Client, b: behavior.Behavior | None = None) -> None:
        """ Have the reaction thread deactivate the behavior that has completed and choose the next one. """
        self.reaction_queue.put(partial(self.complete_behavior, b))

    def complete_behavior(self, b: behavior.Behavior | None = None) -> None:
        """
        Deactivate the active behavior, which has completed. A completion reported by another behavior, given as b,
        e.g. by one that was replaced since, is ignored.
        """
        if b is not None and b is not self.behavior:
            logger_behavior.debug("Ignoring the completion of {}, which is not active.".format(b.get_id()))
            return
        now = time.monotonic()
        if self.behavior:
            logger_behavior.info("Completed {}".format(self.behavior.get_id()))
            if isinstance(self.behavior, behavior.BehaviorDriveOffCharger):
                self.drive_off_charger_time = now
            self.deactivate_behavior()
        self.behavior_end_time = now

    def on_robot_state_updated(self, cli: client.Client) -> None:
        """ Count robot state messages, and detect shaking and orientation changes. """
        self.robot_states += 1
        now = time.monotonic()
        if self.shake_detector.update(now, cli.accel):
            self.shake_posted = False
        # The robot reports that it is picked up up to 0.6 s after shaking starts.
        if self.shake_detector.shaken and cli.robot_picked_up and not self.shake_posted:
            self.shake_posted = True
            self.post_reaction("RobotShaken")
        if self.orientation_filter.update(now, cli.robot_orientation, steady=not self.shake_detector.shaken):
            self.post_reaction(ORIENTATION_TRIGGERS[self.orientation_filter.orientation])

    def on_cliff_detected(self, cli: client.Client, state: bool) -> None:
        """ React to a cliff while moving. """
        if state and not cli.robot_picked_up and cli.are_wheels_moving:
            self.post_reaction("CliffDetected")

    def on_robot_picked_up_change(self, cli: client.Client, state: bool) -> None:
        """ React to being picked up. """
        if state:
            self.post_reaction("RobotPickedUp")

    def on_robot_falling_change(self, cli: client.Client, state: bool) -> None:
        """ React to falling. """
        if state:
            self.post_reaction("RobotFalling")

    def on_robot_on_charger_change(self, cli: client.Client, state: bool) -> None:
        """ React to being placed on the charger. """
        if self.robot_states <= 1:
            # The first robot state reports where the robot starts, e.g. on its charger.
            return
        self.placed_on_charger = state
        if state:
            self.post_reaction("PlacedOnCharger")

    def can_move(self) -> bool:
        """ Return whether the robot is free to move: idle, not picked up and not on the charger. """
        return self.behavior is None and not self.cli.robot_on_charger and not self.cli.robot_picked_up

    def on_motion_detected(self, cli: client.Client, motion: motion_detector.Motion) -> None:
        """ Pounce on motion when idle. """
        logger.debug("Motion: {:.1%} at ({:.0f}, {:.0f}).".format(motion.area, motion.centroid[0], motion.centroid[1]))
        pounce = self.behaviors.get(POUNCE_BEHAVIOR_ID)
        if pounce is not None and motion.area >= POUNCE_MIN_AREA and self.can_move() and \
                time.monotonic() - self.behavior_end_time > POUNCE_COOLDOWN:
            self.reaction_queue.put(partial(self.pounce, pounce))

    def pounce(self, b: behavior.Behavior) -> None:
        """ Activate a behavior that pounces on motion, if the robot is still free to move. """
        if self.can_move():
            self.activate_behavior(b)

    def on_peripheral_motion(self, cli: client.Client, motion: motion_detector.PeripheralMotion) -> None:
        """ Turn toward motion at the edges of the camera image when idle. """
        logger.debug("Peripheral motion at the {} edge.".format(motion.region))
        with self._peripheral_turn_lock:
            now = time.monotonic()
            if self.stop_flag or not self.can_move() or now - self.last_turn_time < TURN_INTERVAL:
                return
            self.last_turn_time = now
            turn_angle, head_angle = vision.get_image_point_angles(cli, *motion.centroid)
            logger_reaction.info("Turning toward motion at the {} edge.".format(motion.region))
            cli.turn_in_place(turn_angle)
            head_angle = min(max(cli.head_angle.radians + head_angle, robot.MIN_HEAD_ANGLE.radians),
                             robot.MAX_HEAD_ANGLE.radians)
            cli.set_head_angle(head_angle)

    def post_reaction(self, reaction_trigger: str) -> None:
        """ Post a reaction trigger to the reaction trigger queue. """
        logger_reaction.debug("Posting {}".format(reaction_trigger))
        self.reaction_queue.put(reaction_trigger)

    def reaction_thread_run(self) -> None:
        """ Reaction thread loop. Reaction trigger queue processing and heartbeat. """

        # Raise head.
        angle = (robot.MAX_HEAD_ANGLE.radians - robot.MIN_HEAD_ANGLE.radians) / 2.0
        self.cli.set_head_angle(angle)

        next_heartbeat_time = time.monotonic()
        self.activity.start(next_heartbeat_time)
        self.next_hiccup_time = next_heartbeat_time + HICCUP_INTERVAL
        while not self.stop_flag:
            now = time.monotonic()
            if now >= next_heartbeat_time:
                next_heartbeat_time = now + HEARTBEAT_INTERVAL
                try:
                    self.heartbeat()
                except Exception as e:
                    logger.error("Failed to process heartbeat. {}".format(e))

            try:
                self.update_activity()
            except Exception as e:
                logger.error("Failed to choose a behavior. {}".format(e))

            try:
                reaction_trigger = self.reaction_queue.get(timeout=max(0.0, next_heartbeat_time - time.monotonic()))
            except Empty:
                continue
            except Exception as e:
                logger.error("Failed to get from reaction trigger queue. {}".format(e))
                continue
            if reaction_trigger is None or self.stop_flag:
                continue
            if not isinstance(reaction_trigger, str):
                try:
                    reaction_trigger()
                except Exception as e:
                    logger.error("Failed to update the behavior. {}".format(e))
                continue

            try:
                logger_reaction.info("Processing {}".format(reaction_trigger))
                self.process_emotion_event(reaction_trigger)
                self.process_reaction(reaction_trigger)
            except Exception as e:
                logger.error("Failed to dispatch reaction trigger '{}'. {}".format(reaction_trigger, e))
                continue

    def process_emotion_event(self, reaction_trigger: str) -> None:
        """ Process emotion events by applying affectors to emotion types. """
        emotion_event = self.emotion_events.get(reaction_trigger)
        if emotion_event:
            for affector, delta in emotion_event.affectors.items():
                self.emotion_types[affector].add(delta)
        else:
            logger_reaction.debug("No emotion event for {}.".format(reaction_trigger))

    def process_reaction(self, reaction_trigger: str) -> None:
        """ Activate the behavior for a reaction trigger. """
        behavior = self.behavior
        if behavior and reaction_trigger in behavior.disabled_reaction_triggers:
            logger_reaction.info("{} is disabled by {}.".format(reaction_trigger, behavior.get_id()))
            return
        reaction = self.reactions.get(reaction_trigger)
        if reaction:
            # TODO: Handle should_resume_last.
            self.activate_behavior(reaction)
        else:
            logger_reaction.debug("No reaction for {}.".format(reaction_trigger))

    def activate_behavior(self, b: behavior.Behavior) -> None:
        """ Activate a behavior, deactivating the active behavior. """
        self.deactivate_behavior()
        logger_behavior.info("Activating {}".format(b.get_id()))
        self.behavior = b
        try:
            self.cli.activate_behavior(b)
        except BaseException:
            if self.behavior is b:
                self.behavior = None
            raise

    def deactivate_behavior(self) -> None:
        """ Deactivate the active behavior. """
        if self.behavior:
            logger_behavior.info("Deactivating {}".format(self.behavior.get_id()))
            self.cli.deactivate_behavior(self.behavior)
            self.behavior = None

    def update_activity(self) -> None:
        """ Start the behavior that the activity chooses, when no behavior runs and the robot is free. """
        if self.robot_states == 0 or self.behavior is not None or self.cli.robot_picked_up:
            return
        if self.cli.robot_on_charger and self.placed_on_charger:
            return
        context = behavior.BehaviorContext(time.monotonic(), self.activity.start_time, self.drive_off_charger_time)
        b = self.activity.choose_behavior(context, self.behaviors)
        if b is not None:
            self.activate_behavior(b)

    def heartbeat(self) -> None:
        """ Update emotions and needs, and post timed reactions. """
        self.update_emotion_types()
        self.needs.update(time.monotonic())

        now = time.monotonic()
        if now >= self.next_hiccup_time:
            self.next_hiccup_time = now + HICCUP_INTERVAL
            self.post_reaction("Hiccup")

    def update_emotion_types(self) -> None:
        """ Update emotion types from their decay functions. """
        for emotion_type in self.emotion_types.values():
            emotion_type.update()
