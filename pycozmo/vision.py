"""

Camera image processing.

Processes camera images on a separate thread and reports the results as events: EvtMotionDetected and
EvtPeripheralMotion. Processing is slower than the camera at times, so only the newest image is processed.

"""

from threading import Condition, Thread, current_thread
import math
import time
from typing import TYPE_CHECKING, Any

from PIL import Image

from .logger import logger
from . import event
from . import motion_detector
from . import robot

if TYPE_CHECKING:
    from . import client


__all__ = [
    "Vision",

    "get_image_point_angles",
]


# Camera focal length and image center, in pixels, used before the camera calibration is read from the robot.
DEFAULT_FOCAL_LENGTH = 290.0
DEFAULT_CENTER = (160.0, 120.0)
# Status flags that are set while the robot moves.
MOVING_FLAGS = robot.RobotStatusFlag.IS_MOVING | robot.RobotStatusFlag.ARE_WHEELS_MOVING
# Status flags that are cleared while the head or the lift moves.
IN_POSITION_FLAGS = robot.RobotStatusFlag.HEAD_IN_POS | robot.RobotStatusFlag.LIFT_IN_POS


class Vision:
    """
    Camera image processing, available as Client.vision .

    The camera must be enabled with Client.enable_camera(). While the robot, its head or its lift move, the whole
    image moves, so motion detection restarts settle_time seconds after the movement. Images arrive later than the
    robot status that reports the end of the movement.
    """

    def __init__(self, cli: "client.Client") -> None:
        self.cli = cli
        self.motion_detector: motion_detector.MotionDetector | None = None
        self.settle_time = 0.5
        self._moving_until = 0.0
        self._cv = Condition()
        self._image: tuple[Image.Image, bool] | None = None
        self._stop_flag = False
        self._thread: Thread | None = None

    def enable_motion_detection(self, enable: bool = True,
                                detector: motion_detector.MotionDetector | None = None) -> None:
        """ Enable or disable motion detection, optionally with a configured detector. """
        with self._cv:
            self.motion_detector = (detector or motion_detector.MotionDetector()) if enable else None
        if enable:
            self._start()
        else:
            self.stop()

    def _start(self) -> None:
        if self._thread is not None:
            return
        self._stop_flag = False
        self._thread = Thread(daemon=True, name="VisionThread", target=self._run)
        self._thread.start()
        self.cli.add_handler(event.EvtNewRawCameraImage, self._on_camera_image)

    def stop(self) -> None:
        """ Stop image processing. """
        thread = self._thread
        if thread is None:
            return
        self.cli.del_handler(event.EvtNewRawCameraImage, self._on_camera_image)
        with self._cv:
            self._stop_flag = True
            self._image = None
            self._cv.notify()
        if thread is not current_thread():
            thread.join()
        self._thread = None

    def is_robot_moving(self) -> bool:
        """ Return whether the robot, its head or its lift move, based on the robot status flags. """
        status = self.cli.robot_status
        return bool(status & MOVING_FLAGS) or (status & IN_POSITION_FLAGS) != IN_POSITION_FLAGS

    def _on_camera_image(self, cli: Any, image: Image.Image) -> None:
        del cli
        now = time.monotonic()
        moving = self.is_robot_moving()
        if moving:
            self._moving_until = now + self.settle_time
        else:
            moving = now < self._moving_until
        with self._cv:
            # Replace an image that was not processed yet.
            if self._image is not None:
                moving = moving or self._image[1]
            self._image = (image, moving)
            self._cv.notify()

    def _run(self) -> None:
        while True:
            with self._cv:
                while self._image is None and not self._stop_flag:
                    self._cv.wait()
                if self._stop_flag:
                    return
                assert self._image is not None
                image, moving = self._image
                self._image = None
                detector = self.motion_detector
            try:
                if detector is not None:
                    self._detect_motion(detector, image, moving)
            except Exception:
                logger.exception("Failed to process camera image.")

    def _detect_motion(self, detector: motion_detector.MotionDetector, image: Image.Image, moving: bool) -> None:
        if moving:
            detector.reset()
            return
        motion, peripheral = detector.detect(image)
        if motion is not None:
            self.cli.dispatch(event.EvtMotionDetected, self.cli, motion)
        for p in peripheral:
            self.cli.dispatch(event.EvtPeripheralMotion, self.cli, p)


def get_image_point_angles(cli: "client.Client", x: float, y: float) -> tuple[float, float]:
    """
    Return the angles, in radians, to turn the robot by (positive to the left) and to raise the head by (positive up),
    to look at a point of a 320x240 camera image.
    """
    config = cli.camera_config
    if config is not None:
        fx, fy = config.focal_length.x, config.focal_length.y
        cx, cy = config.center.x, config.center.y
    else:
        fx = fy = DEFAULT_FOCAL_LENGTH
        cx, cy = DEFAULT_CENTER
    return math.atan2(cx - x, fx), math.atan2(cy - y, fy)
