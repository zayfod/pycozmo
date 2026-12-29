"""

Fake client for behavior tests.

"""

import threading
from typing import Any

from pycozmo import event
from pycozmo import robot
from pycozmo import util
from pycozmo.behavior import Behavior


class FakeVision:

    def is_robot_moving(self) -> bool:
        return False


class FakeConn:

    def __init__(self) -> None:
        self.events: list[Any] = []
        self.done = threading.Event()

    def post_event(self, evt: Any, *args: Any) -> None:
        self.events.append(evt)
        if evt is event.EvtBehaviorDone:
            self.done.set()


class FakeClient:
    """ Records robot commands. Animations complete immediately. """

    def __init__(self) -> None:
        self.conn = FakeConn()
        self.vision = FakeVision()
        self.camera_config = None
        self.lift_position = robot.LiftPosition(height=robot.MIN_LIFT_HEIGHT)
        self.behavior: Behavior | None = None
        self.anims: list[str] = []
        self.turns: list[float] = []
        self.drives: list[float] = []
        self.robot_picked_up = False
        self.robot_on_charger = False
        self.robot_orientation = robot.RobotOrientation.ON_THREADS
        self.accel = util.Vector3(0.0, 0.0, robot.GRAVITY)
        self.pose_pitch = util.Angle(degrees=0.0)
        self.cliff_data_raw: tuple[int, ...] = (0, 0, 0, 0)
        self.calibrations: list[tuple[bool, bool]] = []
        self.lift_heights: list[float] = []

    def play_anim_group(self, name: str) -> bool:
        self.anims.append(name)
        assert self.behavior is not None
        self.behavior.dispatch(event.EvtAnimationCompleted, self)
        return True

    def set_head_angle(self, angle: float) -> None:
        pass

    def set_lift_height(self, height: float) -> None:
        self.lift_heights.append(height)

    def calibrate_motors(self, head: bool = True, lift: bool = True) -> None:
        self.calibrations.append((head, lift))

    def cancel_anim(self) -> None:
        pass

    def turn_in_place(self, angle: float) -> None:
        self.turns.append(angle)

    def drive_straight(self, distance: float, speed: float) -> None:
        self.drives.append(distance)
