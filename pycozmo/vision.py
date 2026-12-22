"""

Camera image processing.

Processes camera images on a separate thread and reports the results as events: EvtMotionDetected and
EvtPeripheralMotion. Processing is slower than the camera at times, so only the newest image is processed.

"""

from threading import Condition, Thread, current_thread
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
]


# Status flags that are set while the robot moves.
MOVING_FLAGS = robot.RobotStatusFlag.IS_MOVING | robot.RobotStatusFlag.ARE_WHEELS_MOVING
# Status flags that are cleared while the head or the lift moves.
IN_POSITION_FLAGS = robot.RobotStatusFlag.HEAD_IN_POS | robot.RobotStatusFlag.LIFT_IN_POS


class Vision:
    """
    Camera image processing, available as Client.vision .

    The camera must be enabled with Client.enable_camera(). While the robot, its head or its lift move, the whole
    image moves, so motion detection restarts after the movement.
    """

    def __init__(self, cli: "client.Client") -> None:
        self.cli = cli
        self.motion_detector: motion_detector.MotionDetector | None = None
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
        moving = self.is_robot_moving()
        with self._cv:
            # Replace an image that was not processed yet.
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
