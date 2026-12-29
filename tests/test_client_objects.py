"""Client object connection notifications."""

from unittest.mock import Mock, call, patch

import pycozmo
from pycozmo import event
from pycozmo import protocol_encoder as protocol


def test_object_connected_change() -> None:
    with patch("pycozmo.conn.Connection"):
        cli = pycozmo.Client()
    handler = Mock()
    cli.add_handler(event.EvtObjectConnectedChange, handler)
    cube = protocol.ObjectType.Block_LIGHTCUBE1
    connected = protocol.ObjectConnectionState(object_id=1, factory_id=123, object_type=cube, connected=True)
    disconnected = protocol.ObjectConnectionState(object_id=1, connected=False)

    for pkt in (connected, connected):
        cli._on_object_connection_state(cli, pkt)
    assert cli.connected_objects == {1: {"factory_id": 123, "object_type": cube}}
    for pkt in (disconnected, disconnected):
        cli._on_object_connection_state(cli, pkt)
    assert cli.connected_objects == {}
    cli._on_object_connection_state(cli, connected)

    assert handler.call_args_list == [
        call(cli, 1, 123, cube, True),
        call(cli, 1, 123, cube, False),
        call(cli, 1, 123, cube, True),
    ]


def test_object_tapped() -> None:
    with patch("pycozmo.conn.Connection"):
        cli = pycozmo.Client()
    handler = Mock()
    cli.add_handler(pycozmo.EvtObjectTapped, handler)

    # Decode a report with the wire format's signed tap readings.
    pkt = protocol.ObjectTapped.from_bytes(b"\x78\x56\x34\x12\x02\x00\x00\x00\x03\x04\x80\x7f")
    cli._on_object_tapped(cli, pkt)
    cli._on_object_tapped(cli, protocol.ObjectTapped(timestamp=123, object_id=1, num_taps=1,
                                                     tap_time=0, tap_neg=-1, tap_pos=0))

    assert handler.call_args_list == [
        call(cli, 2, 0x12345678, 3, 4, -128, 127),
        call(cli, 1, 123, 1, 0, -1, 0),
    ]
    assert cli.connected_objects == {}


def test_object_tapped_registration() -> None:
    with patch("pycozmo.conn.Connection"):
        cli = pycozmo.Client()
    handler = Mock()
    cli.add_handler(event.EvtObjectTapped, handler)
    cli.start()
    pkt = protocol.ObjectTapped(timestamp=123, object_id=2, num_taps=1)
    cli.dispatch(protocol.ObjectTapped, cli, pkt)

    handler.assert_called_once_with(cli, 2, 123, 1, 0, 0, 0)


def test_object_motion_events(cli: pycozmo.Client) -> None:
    handler = Mock()
    cli.add_handler(pycozmo.EvtObjectMovingStarted, handler.started)
    cli.add_handler(pycozmo.EvtObjectMoving, handler.moving)
    cli.add_handler(pycozmo.EvtObjectMovingStopped, handler.stopped)
    with patch.object(cli.conn, "start"):
        cli.start()

    moved = protocol.ObjectMoved(timestamp=1, object_id=2, active_accel_x=0.5, active_accel_y=-0.25,
                                 active_accel_z=0.125)
    cli.dispatch(protocol.ObjectMoved, cli, moved)
    cli.dispatch(protocol.ObjectMoved, cli, moved)
    cli.dispatch(protocol.ObjectStoppedMoving, cli, protocol.ObjectStoppedMoving(timestamp=2, object_id=3))
    cli.dispatch(protocol.ObjectStoppedMoving, cli, protocol.ObjectStoppedMoving(timestamp=3, object_id=2))
    cli.dispatch(protocol.ObjectMoved, cli, moved)
    cli.dispatch(protocol.ObjectConnectionState, cli, protocol.ObjectConnectionState(object_id=2, connected=False))
    cli.dispatch(protocol.ObjectMoved, cli, moved)

    assert handler.mock_calls == [
        call.started(cli, 2, 1, 0.5, -0.25, 0.125, moved.axis_of_accel),
        call.moving(cli, 2, 1, 0.5, -0.25, 0.125, moved.axis_of_accel),
        call.stopped(cli, 3, 2),
        call.stopped(cli, 2, 3),
        call.started(cli, 2, 1, 0.5, -0.25, 0.125, moved.axis_of_accel),
        call.started(cli, 2, 1, 0.5, -0.25, 0.125, moved.axis_of_accel),
    ]
