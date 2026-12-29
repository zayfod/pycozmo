from unittest import mock

import pytest

from pycozmo import Client
from pycozmo import protocol_encoder


@pytest.mark.parametrize("method, args, packet_type", [
    ("drive_wheels", (30.0, 30.0), protocol_encoder.DriveWheels),
    ("drive_arc", (30.0, 100), protocol_encoder.DriveArc),
    ("turn_in_place_at_speed", (1.0,), protocol_encoder.DriveArc),
])
def test_interrupted_timed_motion_stops_motors(
        method: str, args: tuple[float, ...], packet_type: type[protocol_encoder.Packet]) -> None:
    cli = Client()
    with cli.conn.sock, mock.patch.object(cli.conn, "send") as send, \
            mock.patch("time.sleep", side_effect=KeyboardInterrupt) as sleep, pytest.raises(KeyboardInterrupt):
        getattr(cli, method)(*args, duration=1.0)
    sleep.assert_called_once_with(1.0)
    assert [type(call.args[0]) for call in send.call_args_list] == [packet_type, protocol_encoder.StopAllMotors]
