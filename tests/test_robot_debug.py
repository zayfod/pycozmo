import logging

from pycozmo.robot_debug import get_log_level, get_debug_message


class TestLogLevel:

    def test_invalid(self) -> None:
        level = get_log_level(-1)
        assert level == logging.DEBUG

    def test_debug(self) -> None:
        level = get_log_level(1)
        assert level == logging.DEBUG

    def test_debug2(self) -> None:
        level = get_log_level(2)
        assert level == logging.DEBUG

    def test_info(self) -> None:
        level = get_log_level(3)
        assert level == logging.INFO

    def test_warning(self) -> None:
        level = get_log_level(4)
        assert level == logging.WARNING

    def test_error(self) -> None:
        level = get_log_level(5)
        assert level == logging.ERROR


class TestDebugMessage:

    def test_no_name_no_format(self) -> None:
        msg = get_debug_message(-1, -1, [])
        assert msg == ""

    def test_no_format(self) -> None:
        msg = get_debug_message(0, -1, [])
        assert msg == "ASSERT"

    def test_no_name(self) -> None:
        msg = get_debug_message(-1, 0, [])
        assert msg == "Invalid format ID"

    def test_name_format(self) -> None:
        msg = get_debug_message(7, 3, [])
        assert msg == "HeadController: Initializing"

    def test_name_format_args(self) -> None:
        msg = get_debug_message(409, 624, [0, 0x11, 0x22, 0x33, 0x44, 0x55])
        assert msg == "macaddr.soft_ap: 00:11:22:33:44:55"

    def test_name_format_invalid_args(self) -> None:
        # Mismatched arguments are reported instead of raising.
        msg = get_debug_message(409, 624, [1, 2])
        assert msg == "macaddr.soft_ap: %02x:%02x:%02x:%02x:%02x:%02x [1, 2]"
