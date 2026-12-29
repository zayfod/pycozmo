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
