import math
import threading
import time
from unittest import mock

import pytest

import pycozmo
from pycozmo import event
from pycozmo import robot
from pycozmo.motion_detector import Motion, PeripheralMotion
from pycozmo.vision import get_image_point_angles

from tests.images import make_image


STILL = robot.RobotStatusFlag.HEAD_IN_POS | robot.RobotStatusFlag.LIFT_IN_POS


class TestVision:

    @pytest.fixture(autouse=True)
    def use_client(self, cli: pycozmo.Client) -> None:
        self.cli = cli
        self.cli.robot_status = STILL
        self.cli.vision.settle_time = 0.0
        self.motions: list[Motion] = []
        self.peripheral: list[PeripheralMotion] = []
        self.received = threading.Event()
        self.cli.add_handler(event.EvtMotionDetected, self.on_motion)
        self.cli.add_handler(event.EvtPeripheralMotion, self.on_peripheral)

    def on_motion(self, cli: pycozmo.Client, motion: Motion) -> None:
        self.motions.append(motion)
        self.received.set()

    def on_peripheral(self, cli: pycozmo.Client, motion: PeripheralMotion) -> None:
        self.peripheral.append(motion)

    def teardown_method(self) -> None:
        self.cli.vision.stop()

    def send(self, *images: object) -> None:
        """ Send camera images one by one, waiting for each to be processed. """
        for image in images:
            self.cli.dispatch(event.EvtNewRawCameraImage, self.cli, image)
            # Wait for the vision thread to take the image.
            for _ in range(200):
                if self.cli.vision._image is None:
                    break
                threading.Event().wait(0.005)

    def test_motion_event(self) -> None:
        self.cli.vision.enable_motion_detection()
        self.send(make_image(), make_image(square=(140, 100)))
        assert self.received.wait(2.0)
        assert self.motions[0].centroid[0] == pytest.approx(160, abs=4)

    def test_disabled(self) -> None:
        self.cli.vision.enable_motion_detection()
        self.cli.vision.enable_motion_detection(False)
        self.send(make_image(), make_image(square=(140, 100)))
        assert not self.received.wait(0.2)

    def test_no_motion_while_moving(self) -> None:
        self.cli.vision.enable_motion_detection()
        for status in (STILL | robot.RobotStatusFlag.IS_MOVING, robot.RobotStatusFlag.LIFT_IN_POS):
            self.cli.robot_status = status
            self.send(make_image(), make_image(square=(140, 100)))
        # The first image after moving only sets the reference.
        self.cli.robot_status = STILL
        self.send(make_image(square=(140, 100)))
        assert not self.received.wait(0.2)
        self.send(make_image())
        assert self.received.wait(2.0)

    def test_coalesced_frames_keep_movement(self) -> None:
        self.cli.robot_status = STILL | robot.RobotStatusFlag.IS_MOVING
        self.cli.vision._on_camera_image(self.cli, make_image())
        self.cli.robot_status = STILL
        self.cli.vision._on_camera_image(self.cli, make_image())
        assert self.cli.vision._image is not None and self.cli.vision._image[1]

    def test_settle_time(self) -> None:
        self.cli.vision.settle_time = 0.3
        self.cli.vision.enable_motion_detection()
        self.cli.robot_status = STILL | robot.RobotStatusFlag.IS_MOVING
        self.send(make_image())
        # Images that arrive right after the movement still show it.
        self.cli.robot_status = STILL
        self.send(make_image(square=(140, 100)), make_image())
        assert not self.received.wait(0.2)
        time.sleep(0.2)
        self.send(make_image(), make_image(square=(140, 100)))
        assert self.received.wait(2.0)

    def test_peripheral_motion_event(self) -> None:
        self.cli.vision.enable_motion_detection()
        self.send(make_image())
        for i in range(10):
            self.send(make_image(square=(16, 100 + (i % 2) * 48), size=16))
        self.cli.vision.stop()
        assert self.peripheral
        assert self.peripheral[0].region == "left"

    def test_client_stop(self) -> None:
        self.cli.vision.enable_motion_detection()
        thread = self.cli.vision._thread
        assert thread is not None
        # The connection and animation threads were not started.
        with mock.patch.object(self.cli.conn, "stop"), mock.patch.object(self.cli.anim_controller, "stop"):
            self.cli.stop()
        assert not thread.is_alive()


class TestImagePointAngles:

    def test_center(self, cli: pycozmo.Client) -> None:
        assert get_image_point_angles(cli, 160, 120) == (0.0, 0.0)

    def test_directions(self, cli: pycozmo.Client) -> None:
        turn, head = get_image_point_angles(cli, 0, 0)
        # Top left: turn left and raise the head.
        assert math.degrees(turn) == pytest.approx(28.9, abs=0.1)
        assert math.degrees(head) == pytest.approx(22.5, abs=0.1)
