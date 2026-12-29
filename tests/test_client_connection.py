from unittest import mock

import pytest

import pycozmo
from pycozmo import event
from pycozmo import exception
from pycozmo import protocol_encoder


class TestWaitForRobot:

    def setup_method(self) -> None:
        self.cli = pycozmo.Client()
        self.cli.robot_fw_sig = {"version": "test"}

    def teardown_method(self) -> None:
        self.cli.conn.sock.close()

    def check_not_ready_during_initialization(self) -> None:
        assert self.cli.serial_number == 123
        with pytest.raises(exception.ConnectionTimeout):
            self.cli.wait_for_robot(timeout=0)

    def check_ready_in_notification(self, cli: pycozmo.Client) -> None:
        cli.wait_for_robot(timeout=0)

    def test_wait_for_robot_requires_initialization_to_finish(self) -> None:
        self.cli.add_handler(event.EvtRobotReady, self.check_ready_in_notification)
        self.cli.add_handler(event.EvtRobotFound, self.check_ready_in_notification)
        with mock.patch.object(self.cli, "_initialize_robot", side_effect=self.check_not_ready_during_initialization):
            self.cli._on_body_info(self.cli.conn, protocol_encoder.BodyInfo(serial_number=123))
        self.cli.wait_for_robot(timeout=0)

    def test_wait_for_robot_without_initialization_accepts_body_info(self) -> None:
        self.cli.auto_initialize = False
        self.cli._on_body_info(self.cli.conn, protocol_encoder.BodyInfo(serial_number=0))
        assert self.cli.serial_number == 0
        self.cli.wait_for_robot(timeout=0)

    def test_new_connection_attempt_requires_fresh_body_info(self) -> None:
        self.cli.auto_initialize = False
        self.cli._on_body_info(self.cli.conn, protocol_encoder.BodyInfo(serial_number=123))
        with mock.patch.object(self.cli.conn, "connect"):
            self.cli.connect()
        with pytest.raises(exception.ConnectionTimeout):
            self.cli.wait_for_robot(timeout=0)
        self.cli._on_body_info(self.cli.conn, protocol_encoder.BodyInfo(serial_number=123))
        self.cli.wait_for_robot(timeout=0)
