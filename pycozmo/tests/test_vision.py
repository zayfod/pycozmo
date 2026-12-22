import math
import threading
import time
import unittest
from unittest import mock

import pycozmo
from pycozmo import event, robot
from pycozmo.motion_detector import Motion, PeripheralMotion
from pycozmo.tests.test_motion_detector import make_image
from pycozmo.vision import get_image_point_angles


STILL = robot.RobotStatusFlag.HEAD_IN_POS | robot.RobotStatusFlag.LIFT_IN_POS


class TestVision(unittest.TestCase):

    def setUp(self) -> None:
        self.cli = pycozmo.Client()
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

    def tearDown(self) -> None:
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
        self.assertTrue(self.received.wait(2.0))
        self.assertAlmostEqual(self.motions[0].centroid[0], 160, delta=4)

    def test_disabled(self) -> None:
        self.cli.vision.enable_motion_detection()
        self.cli.vision.enable_motion_detection(False)
        self.send(make_image(), make_image(square=(140, 100)))
        self.assertFalse(self.received.wait(0.2))

    def test_no_motion_while_moving(self) -> None:
        self.cli.vision.enable_motion_detection()
        for status in (STILL | robot.RobotStatusFlag.IS_MOVING, robot.RobotStatusFlag.LIFT_IN_POS):
            self.cli.robot_status = status
            self.send(make_image(), make_image(square=(140, 100)))
        # The first image after moving only sets the reference.
        self.cli.robot_status = STILL
        self.send(make_image(square=(140, 100)))
        self.assertFalse(self.received.wait(0.2))
        self.send(make_image())
        self.assertTrue(self.received.wait(2.0))

    def test_settle_time(self) -> None:
        self.cli.vision.settle_time = 0.3
        self.cli.vision.enable_motion_detection()
        self.cli.robot_status = STILL | robot.RobotStatusFlag.IS_MOVING
        self.send(make_image())
        # Images that arrive right after the movement still show it.
        self.cli.robot_status = STILL
        self.send(make_image(square=(140, 100)), make_image())
        self.assertFalse(self.received.wait(0.2))
        time.sleep(0.2)
        self.send(make_image(), make_image(square=(140, 100)))
        self.assertTrue(self.received.wait(2.0))

    def test_peripheral_motion_event(self) -> None:
        self.cli.vision.enable_motion_detection()
        self.send(make_image())
        for i in range(10):
            self.send(make_image(square=(16, 100 + (i % 2) * 48), size=16))
        self.cli.vision.stop()
        self.assertTrue(self.peripheral)
        self.assertEqual(self.peripheral[0].region, "left")

    def test_client_stop(self) -> None:
        self.cli.vision.enable_motion_detection()
        thread = self.cli.vision._thread
        assert thread is not None
        # The connection and animation threads were not started.
        with mock.patch.object(self.cli.conn, "stop"), mock.patch.object(self.cli.anim_controller, "stop"):
            self.cli.stop()
        self.assertFalse(thread.is_alive())


class TestImagePointAngles(unittest.TestCase):

    def test_center(self) -> None:
        cli = pycozmo.Client()
        self.assertEqual(get_image_point_angles(cli, 160, 120), (0.0, 0.0))

    def test_directions(self) -> None:
        cli = pycozmo.Client()
        turn, head = get_image_point_angles(cli, 0, 0)
        # Top left: turn left and raise the head.
        self.assertAlmostEqual(math.degrees(turn), 28.9, delta=0.1)
        self.assertAlmostEqual(math.degrees(head), 22.5, delta=0.1)
