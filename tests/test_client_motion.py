from threading import Event
from unittest import mock

import pytest

import pycozmo
from pycozmo import anim
from pycozmo import anim_encoder
from pycozmo import event
from pycozmo import protocol_encoder
from pycozmo import robot


class FakeConnection:
    """ Records sent packets instead of sending them to a robot. """

    def __init__(self) -> None:
        self.sent: list[protocol_encoder.Packet] = []

    def send(self, pkt: protocol_encoder.Packet) -> None:
        self.sent.append(pkt)


class ImmediatePathConnection(FakeConnection):

    def __init__(self, cli: pycozmo.Client) -> None:
        super().__init__()
        self.cli = cli

    def send(self, pkt: protocol_encoder.Packet) -> None:
        super().send(pkt)
        if isinstance(pkt, protocol_encoder.ExecutePath):
            path_event = protocol_encoder.PathFollowingEvent
            assert self.cli.dispatch_handlers[path_event], "ExecutePath was sent before registering its result handler"
            result = path_event(pkt.event_id, protocol_encoder.PathEventType.PATH_COMPLETED)
            self.cli.dispatch(path_event, self, result)


class TestClientMotion:

    @pytest.fixture(autouse=True)
    def use_client(self, cli: pycozmo.Client) -> None:
        self.cli = cli
        self.conn = FakeConnection()
        self.cli.conn = self.conn  # type: ignore[assignment]

    def test_turn_in_place_at_speed(self) -> None:
        self.cli.turn_in_place_at_speed(-1.5)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.DriveArc)
        assert pkt.radius_mm == robot.RADIUS_TURN_IN_PLACE
        assert pkt.speed == pytest.approx(-1.5)

    @pytest.mark.parametrize("left_acc, right_acc, expected", [
        (None, None, (-30.0, 50.0)),
        (0.0, None, (0.0, 50.0)),
        (None, 20.0, (-30.0, 20.0)),
    ])
    def test_drive_wheel_motors(self, left_acc: float | None, right_acc: float | None,
                                expected: tuple[float, float]) -> None:
        with mock.patch("time.sleep") as sleep:
            self.cli.drive_wheel_motors(-30.0, 50.0, l_wheel_acc=left_acc, r_wheel_acc=right_acc)
        sleep.assert_not_called()
        pkt, = self.conn.sent
        assert isinstance(pkt, protocol_encoder.DriveWheels)
        assert (pkt.lwheel_speed_mmps, pkt.rwheel_speed_mmps) == (-30.0, 50.0)
        assert (pkt.lwheel_accel_mmps2, pkt.rwheel_accel_mmps2) == expected

    @pytest.mark.parametrize("method, args, packet_type", [
        ("drive_wheels", (30.0, 30.0), protocol_encoder.DriveWheels),
        ("drive_arc", (30.0, 100), protocol_encoder.DriveArc),
        ("turn_in_place_at_speed", (1.0,), protocol_encoder.DriveArc),
    ])
    def test_interrupted_timed_motion_stops_motors(
            self, method: str, args: tuple[float, ...], packet_type: type[protocol_encoder.Packet]) -> None:
        with mock.patch("time.sleep", side_effect=KeyboardInterrupt) as sleep, pytest.raises(KeyboardInterrupt):
            getattr(self.cli, method)(*args, duration=1.0)
        sleep.assert_called_once_with(1.0)
        assert [type(pkt) for pkt in self.conn.sent] == [packet_type, protocol_encoder.StopAllMotors]

    def test_drive_arc(self) -> None:
        self.cli.drive_arc(50.0, -100)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.DriveArc)
        assert pkt.radius_mm == -100
        with pytest.raises(ValueError):
            self.cli.drive_arc(50.0, robot.RADIUS_TURN_IN_PLACE)

    def test_turn_in_place_default_speed_within_limit(self) -> None:
        self.cli.turn_in_place(1.0)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.TurnInPlace)
        assert pkt.speed_rad_per_sec <= robot.MAX_TURN_SPEED.radians
        assert pkt.angle_rad == pytest.approx(1.0)

    @pytest.mark.parametrize("on_charger, speed", [(True, 60.0), (False, -30.0)])
    def test_drive_until_charger_change(self, on_charger: bool, speed: float) -> None:
        self.cli.is_on_charger = on_charger
        drive = self.cli.drive_off_charger_contacts if on_charger else self.cli.backup_onto_charger
        stop = Event()
        with mock.patch.object(stop, "wait", side_effect=lambda _: setattr(self.cli, "is_on_charger", not on_charger)):
            assert drive(stop_event=stop)
        motion, stopped = self.conn.sent
        assert isinstance(motion, protocol_encoder.DriveWheels)
        assert motion.lwheel_speed_mmps == motion.rwheel_speed_mmps == speed
        assert isinstance(stopped, protocol_encoder.StopAllMotors)
        assert drive()
        assert len(self.conn.sent) == 2

    def test_backup_timeout(self) -> None:
        with mock.patch("time.monotonic", side_effect=[0.0, 3.0]):
            assert not self.cli.backup_onto_charger()
        assert isinstance(self.conn.sent[-1], protocol_encoder.StopAllMotors)

    def test_backup_canceled(self) -> None:
        stop = Event()
        with mock.patch.object(stop, "wait", return_value=True) as wait:
            assert not self.cli.backup_onto_charger(stop_event=stop)
        wait.assert_called_once()
        assert isinstance(self.conn.sent[-1], protocol_encoder.StopAllMotors)
        stop.set()
        assert not self.cli.backup_onto_charger(stop_event=stop)
        assert len(self.conn.sent) == 2

    def test_backup_interrupted(self) -> None:
        stop = Event()
        with mock.patch.object(stop, "wait", side_effect=KeyboardInterrupt), pytest.raises(KeyboardInterrupt):
            self.cli.backup_onto_charger(stop_event=stop)
        assert isinstance(self.conn.sent[-1], protocol_encoder.StopAllMotors)

    def test_drive_straight(self) -> None:
        with mock.patch("time.sleep") as sleep:
            self.cli.drive_straight(-100.0, 50.0)
        sleep.assert_called_once_with(2.0)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.DriveWheels)
        assert pkt.lwheel_speed_mmps == pytest.approx(-50.0)
        assert pkt.rwheel_speed_mmps == pytest.approx(-50.0)
        assert isinstance(self.conn.sent[1], protocol_encoder.StopAllMotors)
        for speed in (0.0, -50.0):
            with pytest.raises(ValueError):
                self.cli.drive_straight(100.0, speed)

    def test_motion_status_flags(self) -> None:
        wheels_changed = mock.Mock()
        self.cli.add_handler(event.EvtRobotWheelsMovingChange, wheels_changed)
        assert not self.cli.is_moving
        assert not self.cli.are_wheels_moving
        for status, moving, wheels_moving in (
            (robot.RobotStatusFlag.IS_MOVING, True, False),
            (robot.RobotStatusFlag.ARE_WHEELS_MOVING, False, True),
            (robot.RobotStatusFlag.IS_MOVING | robot.RobotStatusFlag.ARE_WHEELS_MOVING, True, True),
            (robot.RobotStatusFlag.IS_ON_CHARGER, False, False),
        ):
            pkt = protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0))
            self.cli._on_robot_state(self.cli, pkt)
            assert self.cli.is_moving is moving
            assert self.cli.are_wheels_moving is wheels_moving
        assert wheels_changed.call_args_list == [mock.call(self.cli, True), mock.call(self.cli, False)]

    def test_animation_buffer_status_flag(self) -> None:
        assert not self.cli.is_anim_buffer_full
        for status, full in (
            (robot.RobotStatusFlag.IS_ANIM_BUFFER_FULL, True),
            (robot.RobotStatusFlag.IS_ANIM_BUFFER_FULL | robot.RobotStatusFlag.IS_MOVING, True),
            (robot.RobotStatusFlag.IS_MOVING, False),
            (0, False),
        ):
            pkt = protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0))
            self.cli._on_robot_state(self.cli, pkt)
            assert self.cli.is_anim_buffer_full is full

    def test_reported_status_properties(self) -> None:
        flags = robot.RobotStatusFlag
        for status, expected in (
            (flags.IS_FALLING, (True, False, False, False, False)),
            (flags.IS_PATHING, (False, True, False, False, False)),
            (flags.HEAD_IN_POS, (False, False, True, False, False)),
            (flags.LIFT_IN_POS, (False, False, False, True, False)),
            (flags.CLIFF_DETECTED, (False, False, False, False, True)),
            (flags.HEAD_IN_POS | flags.LIFT_IN_POS, (False, False, True, True, False)),
            (flags.IS_MOVING, (False, False, False, False, False)),
        ):
            pkt = protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0))
            self.cli._on_robot_state(self.cli, pkt)
            assert (self.cli.is_falling, self.cli.is_pathing, self.cli.is_head_in_pos,
                    self.cli.is_lift_in_pos, self.cli.is_cliff_detected) == expected

    def test_go_to_pose_handles_immediate_result(self) -> None:
        self.cli.conn = ImmediatePathConnection(self.cli)  # type: ignore[assignment]
        self.cli.go_to_pose(self.cli.pose)
        assert not self.cli.dispatch_handlers[protocol_encoder.PathFollowingEvent]

    def test_path_wait_ignores_nonmatching_events(self) -> None:
        completion = Event()
        path_event = protocol_encoder.PathFollowingEvent
        event_id = 1
        started = path_event(event_id, protocol_encoder.PathEventType.PATH_STARTED)
        self.cli._mark_path_finished(completion, event_id, self.cli.conn, started)
        assert not completion.is_set()
        unrelated = path_event(event_id + 1, protocol_encoder.PathEventType.PATH_COMPLETED)
        self.cli._mark_path_finished(completion, event_id, self.cli.conn, unrelated)
        assert not completion.is_set()

    def test_go_to_pose_removes_handler_when_execute_fails(self) -> None:
        with mock.patch.object(self.conn, "send", side_effect=[None, None, OSError("Send failed")]), \
                pytest.raises(OSError, match="Send failed"):
            self.cli.go_to_pose(self.cli.pose)
        assert not self.cli.dispatch_handlers[protocol_encoder.PathFollowingEvent]

    def test_charger_state(self) -> None:
        self.cli.add_handler(event.EvtRobotOnChargerChange, self.cli._on_robot_on_charger)
        self.cli.add_handler(event.EvtRobotChargingChange, self.cli._on_robot_charging)
        status = robot.RobotStatusFlag.IS_ON_CHARGER | robot.RobotStatusFlag.IS_CHARGING
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0)))
        assert (self.cli.is_on_charger, self.cli.is_charging) == (True, True)
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(status=0, cliff_data_raw=(0, 0, 0, 0)))
        assert (self.cli.is_on_charger, self.cli.is_charging) == (False, False)

    def test_picked_up_state(self) -> None:
        self.cli.add_handler(event.EvtRobotPickedUpChange, self.cli._on_robot_picked_up)
        status = robot.RobotStatusFlag.IS_PICKED_UP
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0)))
        assert (self.cli.is_picked_up, len(self.conn.sent)) == (True, 0)
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(status=0, cliff_data_raw=(0, 0, 0, 0)))
        assert (self.cli.is_picked_up, len(self.conn.sent)) == (False, 1)
        set_origin, = self.conn.sent
        assert isinstance(set_origin, protocol_encoder.SetOrigin)
        assert set_origin.pose_frame_id == self.cli.pose_frame_id + 1
        assert set_origin.pose_origin_id == self.cli.pose.origin_id + 1

    def test_lift_position(self) -> None:
        # RobotState reports the lift arm angle in radians.
        for angle in (robot.MIN_LIFT_ANGLE, robot.MAX_LIFT_ANGLE):
            pkt = protocol_encoder.RobotState(lift_angle_rad=angle.radians, cliff_data_raw=(0, 0, 0, 0))
            self.cli._on_robot_state(self.cli, pkt)
            assert self.cli.lift_position.angle.radians == pytest.approx(angle.radians, abs=5e-6)
        assert self.cli.lift_position.height.mm == pytest.approx(robot.MAX_LIFT_HEIGHT.mm, abs=5e-4)
        assert self.cli.lift_position.ratio == pytest.approx(1.0, abs=5e-6)

    def test_orientation_ignores_heading(self) -> None:
        # Turning used to be taken for lying on a side.
        events = []
        self.cli.add_handler(event.EvtRobotOrientationChange, lambda cli, orientation: events.append(orientation))
        pkt = protocol_encoder.RobotState(pose_angle_rad=1.0, accel_z=robot.GRAVITY, cliff_data_raw=(0, 0, 0, 0))
        self.cli._on_robot_state(self.cli, pkt)
        assert events == []
        pkt = protocol_encoder.RobotState(accel_y=robot.GRAVITY, cliff_data_raw=(0, 0, 0, 0))
        self.cli._on_robot_state(self.cli, pkt)
        assert events == [robot.RobotOrientation.ON_RIGHT_SIDE]
        assert self.cli.robot_orientation == robot.RobotOrientation.ON_RIGHT_SIDE

    def test_cliff_data_raw(self) -> None:
        self.cli._on_robot_state(self.cli, protocol_encoder.RobotState(cliff_data_raw=(412, 0, 0, 0)))
        assert self.cli.cliff_data_raw == (412, 0, 0, 0)

    def test_calibrate_motors(self) -> None:
        self.cli.calibrate_motors(head=True, lift=False)
        pkt = self.conn.sent[0]
        assert isinstance(pkt, protocol_encoder.StartMotorCalibration)
        assert (pkt.head, pkt.lift) == (True, False)

    def test_anim_id_wraps(self) -> None:
        # The animation ID is one byte.
        self.cli._next_anim_id = 255
        anim_ids = []
        for _ in range(2):
            self.cli.play_anim_ppclip(anim.PreprocessedClip())
            while not self.cli.anim_controller.queue.is_empty():
                _, _, pkts = self.cli.anim_controller.queue.get()
                anim_ids += [pkt.anim_id for pkt in pkts or () if isinstance(pkt, protocol_encoder.StartAnimation)]
        assert anim_ids == [255, 1]
        # Only the end of the last animation started completes it.
        assert self.cli.anim_controller.anim_id == 1


class TestMotorAutoEnabled:

    def test_decode(self) -> None:
        pkt = protocol_encoder.MotorAutoEnabled.from_bytes(b"\x02\x00")
        assert pkt.motor_id == protocol_encoder.MotorID.MOTOR_LIFT
        assert not pkt.enabled
        assert protocol_encoder.PACKETS_BY_ID[0xd8] == protocol_encoder.MotorAutoEnabled

    def test_client_state_and_events(self, cli: pycozmo.Client) -> None:
        changes = []
        cli.add_handler(event.EvtLiftMotorEnabledChange, lambda _, state: changes.append(("lift", state)))
        cli.add_handler(event.EvtHeadMotorEnabledChange, lambda _, state: changes.append(("head", state)))
        for data in (b"\x02\x00", b"\x02\x01", b"\x03\x00"):
            cli._on_motor_auto_enabled(cli, protocol_encoder.MotorAutoEnabled.from_bytes(data))
        assert cli.lift_motor_enabled
        assert not cli.head_motor_enabled
        assert changes == [("lift", False), ("lift", True), ("head", False)]


class TestAnimBodyMotion:

    def _body_pkt(self, radius_mm: float | str, speed: int) -> protocol_encoder.AnimBody:
        kf = anim_encoder.AnimBodyMotion(trigger_time_ms=0, duration_ms=100, radius_mm=radius_mm, speed=speed)
        ppclip = anim.PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("test", [kf]))
        pkt = ppclip.keyframes[0][0]
        assert isinstance(pkt, protocol_encoder.AnimBody)
        return pkt

    def test_turn_in_place(self) -> None:
        pkt = self._body_pkt("TURN_IN_PLACE", -90)
        assert pkt.radius_mm == robot.RADIUS_TURN_IN_PLACE
        assert pkt.speed == -90

    def test_straight(self) -> None:
        assert self._body_pkt("STRAIGHT", 50).radius_mm == robot.RADIUS_STRAIGHT

    def test_arc(self) -> None:
        assert self._body_pkt(150.0, 50).radius_mm == 150
        assert self._body_pkt(0.4, 50).radius_mm == 1
        assert self._body_pkt(1e6, 50).radius_mm == 32766
