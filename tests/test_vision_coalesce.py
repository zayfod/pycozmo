from unittest.mock import Mock, patch

from PIL import Image

from pycozmo import Client
from pycozmo import robot
from pycozmo.motion_detector import MotionDetector


def test_coalesced_moving_frame_still_resets_detector() -> None:
    cli = Client()
    vision = cli.vision
    vision.settle_time = 0
    moving = robot.RobotStatusFlag.IS_MOVING
    still = robot.RobotStatusFlag.HEAD_IN_POS | robot.RobotStatusFlag.LIFT_IN_POS
    first = Image.new("L", (4, 4))
    latest = Image.new("L", (4, 4), 255)
    with cli.conn.sock, patch("pycozmo.vision.time.monotonic", side_effect=[1.0, 2.0]):
        cli.robot_status = moving
        vision._on_camera_image(cli, first)
        cli.robot_status = still
        vision._on_camera_image(cli, latest)
    detector = Mock(spec=MotionDetector)
    assert vision._image is not None
    image, was_moving = vision._image
    vision._detect_motion(detector, image, was_moving)
    detector.reset.assert_called_once_with()
    detector.detect.assert_not_called()
