import math
import threading
import time
import unittest
from typing import Any

from pycozmo import event, robot
from pycozmo.behavior import BehaviorDriveOffCharger, BehaviorPounceOnMotion
from pycozmo.motion_detector import Motion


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
        self.behavior: BehaviorPounceOnMotion | None = None
        self.anims: list[str] = []
        self.turns: list[float] = []
        self.drives: list[float] = []

    def play_anim_group(self, name: str) -> None:
        self.anims.append(name)
        assert self.behavior is not None
        self.behavior.dispatch(event.EvtAnimationCompleted, self)

    def set_head_angle(self, angle: float) -> None:
        pass

    def set_lift_height(self, height: float) -> None:
        pass

    def cancel_anim(self) -> None:
        pass

    def turn_in_place(self, angle: float) -> None:
        self.turns.append(angle)

    def drive_straight(self, distance: float, speed: float) -> None:
        self.drives.append(distance)


def motion_at(x: float, y: float) -> Motion:
    return Motion(area=0.05, centroid=(x, y), box=(int(x) - 10, int(y) - 10, int(x) + 10, int(y) + 10))


class TestPounceOnMotion(unittest.TestCase):

    def setUp(self) -> None:
        self.cli = FakeClient()
        conf = {
            "behaviorClass": "PounceOnMotion",
            "behaviorID": "Test",
            "maxNoGroundMotionBeforeBored_running_Sec": 0.5,
            "backUpDistance": -50.0,
            "timeBeforeRotate_Sec": 100.0,
            "oddsOfPouncingOnTurn": 0.0,
        }
        self.behavior = BehaviorPounceOnMotion(self.cli, conf)  # type: ignore[arg-type]
        self.cli.behavior = self.behavior

    def tearDown(self) -> None:
        self.behavior.deactivate()

    def run_with_motion(self, motion: Motion) -> None:
        self.behavior.activate()
        # Wait for the robot to look down.
        time.sleep(0.4)
        self.behavior.dispatch(event.EvtMotionDetected, self.cli, motion)
        self.assertTrue(self.cli.conn.done.wait(5.0))

    def test_bored(self) -> None:
        self.behavior.activate()
        self.assertTrue(self.cli.conn.done.wait(5.0))
        self.assertEqual(self.cli.anims, ["PounceInitial", "PounceGetOut"])

    def test_pounce_miss(self) -> None:
        self.run_with_motion(motion_at(160, 200))
        self.assertEqual(self.cli.anims, ["PounceInitial", "PouncePounce", "PounceFail", "PounceGetOut"])
        self.assertEqual(self.cli.drives, [-50.0])

    def test_pounce_catch(self) -> None:
        # The lift stays up, on a finger.
        self.cli.lift_position = robot.LiftPosition(height=robot.MAX_LIFT_HEIGHT)
        self.run_with_motion(motion_at(160, 200))
        self.assertIn("PounceSuccess", self.cli.anims)

    def test_turn_toward_motion(self) -> None:
        self.run_with_motion(motion_at(20, 200))
        self.assertNotIn("PouncePounce", self.cli.anims)
        self.assertEqual(len(self.cli.turns), 1)
        # Motion at the left of the image: turn left by about 26 degrees.
        self.assertAlmostEqual(math.degrees(self.cli.turns[0]), 25.8, delta=0.5)

    def test_deactivate_is_quick(self) -> None:
        self.behavior.activate()
        start = time.monotonic()
        self.behavior.deactivate()
        self.assertLess(time.monotonic() - start, 1.0)

    def test_far_motion_is_ignored(self) -> None:
        self.run_with_motion(motion_at(160, 30))
        self.assertNotIn("PouncePounce", self.cli.anims)
        self.assertEqual(self.cli.turns, [])


class ChargerClient(FakeClient):
    """ Leaves the charger after driving for a while. """

    def __init__(self) -> None:
        super().__init__()
        self.robot_on_charger = True
        self.commands: list[str] = []

    def drive_wheels(self, left: float, right: float) -> None:
        self.commands.append("drive")
        threading.Timer(0.2, self.leave_charger).start()

    def leave_charger(self) -> None:
        self.robot_on_charger = False

    def stop_all_motors(self) -> None:
        self.commands.append("stop")


class TestDriveOffCharger(unittest.TestCase):

    def test_drive_off(self) -> None:
        cli = ChargerClient()
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test", "extraDistanceToDrive_mm": 45.0})  # type: ignore[arg-type]
        behavior.activate()
        self.assertTrue(cli.conn.done.wait(5.0))
        self.assertFalse(cli.robot_on_charger)
        self.assertEqual(cli.commands, ["drive", "stop"])
        self.assertEqual(cli.drives, [85.0])

    def test_not_on_charger(self) -> None:
        cli = ChargerClient()
        cli.robot_on_charger = False
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        behavior.activate()
        self.assertTrue(cli.conn.done.wait(5.0))
        self.assertEqual(cli.commands, [])
        self.assertEqual(cli.drives, [])
