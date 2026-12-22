
import unittest
from unittest import mock

import pycozmo
from pycozmo import anim, anim_encoder, event, protocol_encoder, robot


class FakeConnection:
    """ Records sent packets instead of sending them to a robot. """

    def __init__(self) -> None:
        self.sent: list[protocol_encoder.Packet] = []

    def send(self, pkt: protocol_encoder.Packet) -> None:
        self.sent.append(pkt)


class TestClientMotion(unittest.TestCase):

    def setUp(self) -> None:
        self.cli = pycozmo.Client()
        self.conn = FakeConnection()
        self.cli.conn = self.conn  # type: ignore[assignment]

    def test_turn_in_place_at_speed(self) -> None:
        self.cli.turn_in_place_at_speed(-1.5)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.DriveArc)
        self.assertEqual(pkt.radius_mm, robot.RADIUS_TURN_IN_PLACE)
        self.assertAlmostEqual(pkt.speed, -1.5)

    def test_drive_arc(self) -> None:
        self.cli.drive_arc(50.0, -100)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.DriveArc)
        self.assertEqual(pkt.radius_mm, -100)
        with self.assertRaises(ValueError):
            self.cli.drive_arc(50.0, robot.RADIUS_TURN_IN_PLACE)

    def test_turn_in_place_default_speed_within_limit(self) -> None:
        self.cli.turn_in_place(1.0)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.TurnInPlace)
        self.assertLessEqual(pkt.speed_rad_per_sec, robot.MAX_TURN_SPEED.radians)
        self.assertAlmostEqual(pkt.angle_rad, 1.0)

    def test_drive_straight(self) -> None:
        with mock.patch("time.sleep") as sleep:
            self.cli.drive_straight(-100.0, 50.0)
        sleep.assert_called_once_with(2.0)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.DriveWheels)
        self.assertAlmostEqual(pkt.lwheel_speed_mmps, -50.0)
        self.assertAlmostEqual(pkt.rwheel_speed_mmps, -50.0)
        self.assertIsInstance(self.conn.sent[1], protocol_encoder.StopAllMotors)
        for speed in (0.0, -50.0):
            with self.assertRaises(ValueError):
                self.cli.drive_straight(100.0, speed)

    def test_charger_state(self) -> None:
        self.cli.add_handler(event.EvtRobotOnChargerChange, self.cli._on_robot_on_charger)
        self.cli.add_handler(event.EvtRobotChargingChange, self.cli._on_robot_charging)
        status = robot.RobotStatusFlag.IS_ON_CHARGER | robot.RobotStatusFlag.IS_CHARGING
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0)))
        self.assertTrue(self.cli.robot_on_charger)
        self.assertTrue(self.cli.robot_charging)
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(status=0, cliff_data_raw=(0, 0, 0, 0)))
        self.assertFalse(self.cli.robot_on_charger)
        self.assertFalse(self.cli.robot_charging)

    def test_lift_position(self) -> None:
        # RobotState reports the lift arm angle in radians.
        for angle in (robot.MIN_LIFT_ANGLE, robot.MAX_LIFT_ANGLE):
            pkt = protocol_encoder.RobotState(lift_angle_rad=angle.radians, cliff_data_raw=(0, 0, 0, 0))
            self.cli._on_robot_state(self.cli, pkt)
            self.assertAlmostEqual(self.cli.lift_position.angle.radians, angle.radians, places=5)
        self.assertAlmostEqual(self.cli.lift_position.height.mm, robot.MAX_LIFT_HEIGHT.mm, places=3)
        self.assertAlmostEqual(self.cli.lift_position.ratio, 1.0, places=5)

    def test_anim_id_wraps(self) -> None:
        # The animation ID is one byte.
        self.cli._next_anim_id = 255
        anim_ids = []
        for _ in range(2):
            self.cli.play_anim_ppclip(anim.PreprocessedClip())
            while not self.cli.anim_controller.queue.is_empty():
                _, _, pkts = self.cli.anim_controller.queue.get()
                anim_ids += [pkt.anim_id for pkt in pkts or () if isinstance(pkt, protocol_encoder.StartAnimation)]
        self.assertEqual(anim_ids, [255, 1])


class TestMotorAutoEnabled(unittest.TestCase):

    def test_decode(self) -> None:
        pkt = protocol_encoder.MotorAutoEnabled.from_bytes(b"\x02\x00")
        self.assertEqual(pkt.motor_id, protocol_encoder.MotorID.MOTOR_LIFT)
        self.assertFalse(pkt.enabled)
        self.assertEqual(protocol_encoder.PACKETS_BY_ID[0xd8], protocol_encoder.MotorAutoEnabled)

    def test_client_state_and_events(self) -> None:
        cli = pycozmo.Client()
        self.addCleanup(cli.conn.sock.close)
        changes = []
        cli.add_handler(event.EvtLiftMotorEnabledChange, lambda _, state: changes.append(("lift", state)))
        cli.add_handler(event.EvtHeadMotorEnabledChange, lambda _, state: changes.append(("head", state)))
        for data in (b"\x02\x00", b"\x02\x01", b"\x03\x00"):
            cli._on_motor_auto_enabled(cli, protocol_encoder.MotorAutoEnabled.from_bytes(data))
        self.assertTrue(cli.lift_motor_enabled)
        self.assertFalse(cli.head_motor_enabled)
        self.assertEqual(changes, [("lift", False), ("lift", True), ("head", False)])


class TestAnimBodyMotion(unittest.TestCase):

    def _body_pkt(self, radius_mm: float | str, speed: int) -> protocol_encoder.AnimBody:
        kf = anim_encoder.AnimBodyMotion(trigger_time_ms=0, duration_ms=100, radius_mm=radius_mm, speed=speed)
        ppclip = anim.PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("test", [kf]))
        pkt = ppclip.keyframes[0][0]
        assert isinstance(pkt, protocol_encoder.AnimBody)
        return pkt

    def test_turn_in_place(self) -> None:
        pkt = self._body_pkt("TURN_IN_PLACE", -90)
        self.assertEqual(pkt.radius_mm, robot.RADIUS_TURN_IN_PLACE)
        self.assertEqual(pkt.speed, -90)

    def test_straight(self) -> None:
        self.assertEqual(self._body_pkt("STRAIGHT", 50).radius_mm, robot.RADIUS_STRAIGHT)

    def test_arc(self) -> None:
        self.assertEqual(self._body_pkt(150.0, 50).radius_mm, 150)
        self.assertEqual(self._body_pkt(0.4, 50).radius_mm, 1)
        self.assertEqual(self._body_pkt(1e6, 50).radius_mm, 32766)
