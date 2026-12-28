from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import runpy
import time
from unittest.mock import Mock

import pytest

import pycozmo
from pycozmo import protocol_encoder as protocol


class OfflineCube:

    factory_id = 0x12345678
    object_type = protocol.ObjectType.Block_LIGHTCUBE3
    object_id = 2

    def __init__(self, cli: pycozmo.Client) -> None:
        self.cli = cli
        self.sent: list[protocol.Packet] = []

    @contextmanager
    def connect(self, *, enable_animations: bool) -> Iterator[pycozmo.Client]:
        assert not enable_animations
        try:
            yield self.cli
        except KeyboardInterrupt:
            pass  # pycozmo.connect also handles Ctrl+C.

    def send(self, pkt: protocol.Packet) -> None:
        self.sent.append(pkt)
        if isinstance(pkt, protocol.ObjectConnect) and pkt.factory_id == self.factory_id:
            self.cli.conn._on_packet_received(protocol.ObjectConnectionState(
                object_id=self.object_id, factory_id=pkt.factory_id, object_type=self.object_type, connected=True))
        if isinstance(pkt, protocol.StreamObjectAccel) and pkt.enable:
            self.cli.conn._on_packet_received(protocol.ObjectAccel(object_id=1, accel_x=99))
            self.cli.conn._on_packet_received(protocol.ObjectAccel(
                object_id=pkt.object_id, accel_x=1.25, accel_y=-2.5, accel_z=3.75))

    def interrupt(self, seconds: float) -> None:
        raise KeyboardInterrupt


def test_cube_acceleration_example(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    cli = pycozmo.Client(enable_animations=False)
    cube = OfflineCube(cli)
    with cli.conn.sock:
        monkeypatch.setattr(cli.conn, "start", Mock())
        monkeypatch.setattr(cli.conn, "send", cube.send)
        cli.start()
        cli.conn._on_packet_received(protocol.ObjectAvailable(
            factory_id=0xCAFEBABE, object_type=protocol.ObjectType.Charger_Basic))
        cli.conn._on_packet_received(protocol.ObjectAvailable(factory_id=cube.factory_id, object_type=cube.object_type))

        path = Path(__file__).resolve().parents[1] / "examples" / "cube_acceleration.py"
        with monkeypatch.context() as patch:
            patch.setattr(pycozmo, "connect", cube.connect)
            patch.setattr(time, "sleep", cube.interrupt)
            runpy.run_path(str(path), run_name="__main__")

    assert [(type(pkt), pkt.to_bytes()) for pkt in cube.sent] == [
        (protocol.ObjectConnect, protocol.ObjectConnect(factory_id=cube.factory_id, object_id=0).to_bytes()),
        (protocol.StreamObjectAccel, protocol.StreamObjectAccel(object_id=cube.object_id, enable=True).to_bytes()),
        (protocol.StreamObjectAccel, protocol.StreamObjectAccel(object_id=cube.object_id, enable=False).to_bytes()),
        (protocol.ObjectConnect, protocol.ObjectConnect(factory_id=0, object_id=0).to_bytes()),
    ]
    output = capsys.readouterr().out
    assert "Cube 2: x=1.250 y=-2.500 z=3.750" in output
    assert "99.000" not in output
    assert not cli.dispatch_handlers[protocol.ObjectAccel]
