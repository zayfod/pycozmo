"""

Event declaration and dispatching.

"""

from collections.abc import Callable
from typing import Any
import collections
import threading

from . import exception
from .logger import logger
from . import robot


__all__ = [
    "Event",

    "EvtRobotFound",
    "EvtRobotReady",
    "EvtPacketReceived",
    "EvtNewRawCameraImage",
    "EvtMotionDetected",
    "EvtPeripheralMotion",
    "EvtRobotMovingChange",
    "EvtRobotCarryingBlockChange",
    "EvtRobotPickingOrPlacingChange",
    "EvtRobotPickedUpChange",
    "EvtRobotBodyAccModeChange",
    "EvtRobotFallingChange",
    "EvtRobotAnimatingChange",
    "EvtRobotPathingChange",
    "EvtRobotLiftInPositionChange",
    "EvtRobotHeadInPositionChange",
    "EvtRobotAnimBufferFullChange",
    "EvtRobotAnimatingIdleChange",
    "EvtRobotOnChargerChange",
    "EvtRobotChargingChange",
    "EvtCliffDetectedChange",
    "EvtRobotWheelsMovingChange",
    "EvtChargerOOSChange",
    "EvtHeadMotorEnabledChange",
    "EvtLiftMotorEnabledChange",
    "EvtRobotStateUpdated",
    "EvtRobotOrientationChange",
    "EvtObjectConnectedChange",
    "EvtObjectTapped",
    "EvtObjectMovingStarted",
    "EvtObjectMoving",
    "EvtObjectMovingStopped",
    "EvtAudioCompleted",
    "EvtAnimationCompleted",
    "EvtReactionTrigger",
    "EvtBehaviorDone",

    "STATUS_EVENTS",

    "Handler",
    "Dispatcher",
]


class Event:
    """ Base class for events. """


class Handler:
    """ Event handler class. """
    def __init__(self, f: Callable[..., Any], one_shot: bool) -> None:
        self.f = f
        self.one_shot = one_shot


class EvtRobotFound(Event):
    """ Triggered when the robot has been first connected. """


class EvtRobotReady(Event):
    """ Triggered when the robot has been initialized and is ready for commands. """


class EvtPacketReceived(Event):
    """ Triggered when a new packet has been received from the robot. """


class EvtNewRawCameraImage(Event):
    """ Triggered when a new raw image is received from the robot's camera. """


class EvtMotionDetected(Event):
    """ Triggered when motion is detected in a camera image. Passes a motion_detector.Motion . """


class EvtPeripheralMotion(Event):
    """
    Triggered when motion builds up at the left, right or top edge of the camera image. Passes a
    motion_detector.PeripheralMotion .
    """


class EvtRobotMovingChange(Event):
    """ Triggered when the robot has started or stopped moving. """


class EvtRobotCarryingBlockChange(Event):
    """ Triggered when the robot has started or stopped carrying a cube. """


class EvtRobotPickingOrPlacingChange(Event):
    """ Triggered when the robot has started or stopped picking up or placing a cube. """


class EvtRobotPickedUpChange(Event):
    """ Triggered when the robot has been picked up or put down. """


class EvtRobotBodyAccModeChange(Event):
    """ Triggered when the IS_BODY_ACC_MODE status flag changes. """


class EvtRobotFallingChange(Event):
    """ Triggered when the robot has started or stopped falling. """


class EvtRobotAnimatingChange(Event):
    """ Triggered when the robot has started or stopped playing an animation. """


class EvtRobotPathingChange(Event):
    """ Triggered when the robot has started or stopped following a path. """


class EvtRobotLiftInPositionChange(Event):
    """ Triggered when the lift has reached or left its target position. """


class EvtRobotHeadInPositionChange(Event):
    """ Triggered when the head has reached or left its target position. """


class EvtRobotAnimBufferFullChange(Event):
    """ Triggered when the robot animation buffer has become full or has free space. """


class EvtRobotAnimatingIdleChange(Event):
    """ Triggered when the IS_ANIMATING_IDLE status flag changes. """


class EvtRobotOnChargerChange(Event):
    """ Triggered when the robot has moved on or off the charger. """


class EvtRobotChargingChange(Event):
    """ Triggered when the robot has started or stopped charging. """


class EvtCliffDetectedChange(Event):
    """ Triggered when the robot has detected a cliff or the cliff is gone. """


class EvtRobotWheelsMovingChange(Event):
    """ Triggered when the wheels have started or stopped moving. """


class EvtChargerOOSChange(Event):
    """ Triggered when the IS_CHARGER_OOS status flag changes. """


class EvtHeadMotorEnabledChange(Event):
    """ Triggered when the robot disables or re-enables the head motor, e.g. after it was forced out of position. """


class EvtLiftMotorEnabledChange(Event):
    """ Triggered when the robot disables or re-enables the lift motor, e.g. after it was forced out of position. """


STATUS_EVENTS = {
    robot.RobotStatusFlag.IS_MOVING: EvtRobotMovingChange,
    robot.RobotStatusFlag.IS_CARRYING_BLOCK: EvtRobotCarryingBlockChange,
    robot.RobotStatusFlag.IS_PICKING_OR_PLACING: EvtRobotPickingOrPlacingChange,
    robot.RobotStatusFlag.IS_PICKED_UP: EvtRobotPickedUpChange,
    robot.RobotStatusFlag.IS_BODY_ACC_MODE: EvtRobotBodyAccModeChange,
    robot.RobotStatusFlag.IS_FALLING: EvtRobotFallingChange,
    robot.RobotStatusFlag.IS_ANIMATING: EvtRobotAnimatingChange,
    robot.RobotStatusFlag.IS_PATHING: EvtRobotPathingChange,
    robot.RobotStatusFlag.LIFT_IN_POS: EvtRobotLiftInPositionChange,
    robot.RobotStatusFlag.HEAD_IN_POS: EvtRobotHeadInPositionChange,
    robot.RobotStatusFlag.IS_ANIM_BUFFER_FULL: EvtRobotAnimBufferFullChange,
    robot.RobotStatusFlag.IS_ANIMATING_IDLE: EvtRobotAnimatingIdleChange,
    robot.RobotStatusFlag.IS_ON_CHARGER: EvtRobotOnChargerChange,
    robot.RobotStatusFlag.IS_CHARGING: EvtRobotChargingChange,
    robot.RobotStatusFlag.CLIFF_DETECTED: EvtCliffDetectedChange,
    robot.RobotStatusFlag.ARE_WHEELS_MOVING: EvtRobotWheelsMovingChange,
    robot.RobotStatusFlag.IS_CHARGER_OOS: EvtChargerOOSChange,
}


class EvtRobotStateUpdated(Event):
    """ Triggered after updating robot state, including orientation, from a new packet. """


class EvtRobotOrientationChange(Event):
    """ Triggered when the robot orientation changes. """


class EvtObjectConnectedChange(Event):
    """ Triggered after an object connection changes. Passes client, object ID, factory ID, object type and state. """


class EvtObjectTapped(Event):
    """ Triggered by an ObjectTapped report.

    Passes client, object ID, robot timestamp, tap count, tap time, negative and positive tap readings.
    The numeric values are the original protocol fields, without unit conversions.
    """


class EvtObjectMovingStarted(Event):
    """ First movement report for a cube. Passes client, object ID, timestamp, acceleration x/y/z and axis. """


class EvtObjectMoving(Event):
    """ Further movement report for a moving cube. Passes the same fields as EvtObjectMovingStarted. """


class EvtObjectMovingStopped(Event):
    """ A cube stopped moving. Passes client, object ID and timestamp. """


class EvtAudioCompleted(Event):
    """ Triggered when audio playback has completed. """


class EvtAnimationCompleted(Event):
    """ Triggered when an animation has completed. """


class EvtReactionTrigger(Event):
    """ Triggered to start a reaction. Not used yet. """


class EvtBehaviorDone(Event):
    """ Triggered when a behavior has completed. Passes client and, if given, the behavior. See Behavior.done(). """


class Dispatcher:
    """ Event dispatcher class. """

    def __init__(self) -> None:
        super().__init__()
        self.dispatch_children: list[Dispatcher] = []
        self.dispatch_handlers: collections.defaultdict[Any, list[Handler]] = collections.defaultdict(list)

    def add_child_dispatcher(self, child: "Dispatcher") -> None:
        """ Add a dispatcher that receives all events dispatched by this one. """
        self.dispatch_children.append(child)

    def del_child_dispatcher(self, child: "Dispatcher") -> None:
        """ Remove a child dispatcher. """
        try:
            self.dispatch_children.remove(child)
        except ValueError:
            pass

    def add_handler(self, event: Any, f: Callable[..., Any], one_shot: bool = False) -> Handler:
        """ Add a function that handles an event. One-shot handlers are removed after their first call. """
        handler = Handler(f, one_shot=one_shot)
        self.dispatch_handlers[event].append(handler)
        return handler

    def del_handler(self, event: Any, handler: Handler | Callable[..., Any]) -> None:
        """ Remove an event handler, given either the Handler returned by add_handler() or the handler function. """
        handlers = self.dispatch_handlers[event]
        for i, _handler in enumerate(handlers):
            # Bound methods are compared by equality, as each attribute access creates a new object.
            if _handler is handler or _handler.f == handler:
                del handlers[i]
                return

    def del_all_handlers(self) -> None:
        """ Remove all event handlers. """
        self.dispatch_handlers = collections.defaultdict(list)

    def dispatch(self, event: Any, *args: Any, **kwargs: Any) -> None:
        """
        Call the handlers of an event with the given arguments, then dispatch it to child dispatchers. Exceptions
        raised by handlers are logged.
        """
        # Dispatch to the handlers registered at this point. Handlers may add or remove handlers.
        handlers = list(self.dispatch_handlers[event])
        if any(handler.one_shot for handler in handlers):
            # Delete one-shot handlers prior to actual dispatch.
            self.dispatch_handlers[event] = [handler for handler in self.dispatch_handlers[event]
                                             if not handler.one_shot]
        for handler in handlers:
            # A failing handler must not keep the event from the other handlers, e.g. from wait_for().
            try:
                handler.f(*args, **kwargs)
            except Exception:
                logger.exception("Failed to handle {} in {}.".format(
                    getattr(event, "__name__", event), getattr(handler.f, "__qualname__", handler.f)))
        # A child may detach itself while it handles the event.
        for child in self.dispatch_children.copy():
            child.dispatch(event, *args, **kwargs)

    def wait_for(self, evt: Any, timeout: float | None = None) -> None:
        """ Wait for an event without returning its payload. Raise Timeout if the limit expires. """
        e = threading.Event()
        handler = self.add_handler(evt, lambda *args, **kwargs: e.set(), one_shot=True)
        try:
            e.wait(timeout)
        finally:
            self.del_handler(evt, handler)
        if not e.is_set():
            raise exception.Timeout("Failed to receive event in time.")
