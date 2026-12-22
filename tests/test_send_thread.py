import logging
import threading
import time
from unittest.mock import Mock

import pytest

from pycozmo import protocol_encoder
from pycozmo.conn import SendThread
from pycozmo.frame import Frame


class TestSendThread:

    def test_audio_batch_splits_with_actual_last_sequence(self) -> None:
        sock = Mock()
        sender = SendThread(sock, ("127.0.0.1", 5551))
        packets: list[protocol_encoder.Packet] = [
            protocol_encoder.OutputAudio(samples=bytes([0x10]) * 744),
            protocol_encoder.SetRobotVolume(level=1234),
            protocol_encoder.OutputAudio(samples=bytes([0x90]) * 744),
            protocol_encoder.OutputSilence(),
            protocol_encoder.OutputAudio(samples=bytes(744)),
        ]
        sender._send_packets(list(enumerate(packets)), 42)
        frames = [Frame.from_bytes(call[0][0]) for call in sock.sendto.call_args_list]
        assert [(f.first_seq, f.seq, f.ack) for f in frames] == [(0, 1, 42), (2, 3, 42), (4, 4, 42)]
        assert [packet.id for frame in frames for packet in frame.pkts] == [packet.id for packet in packets]

    def test_empty_batch_sends_nothing(self) -> None:
        sock = Mock()
        sender = SendThread(sock, ("127.0.0.1", 5551))
        sender._send_packets([], 0)
        sock.sendto.assert_not_called()

    def test_errors_are_logged(self, caplog: pytest.LogCaptureFixture) -> None:
        sender = SendThread(Mock(), ("127.0.0.1", 5551))
        sender.send(protocol_encoder.SetHeadLight(enable=True))

        def fail(pkts: list[tuple[int, protocol_encoder.Packet]], last_ack: int) -> None:
            sender.stop_flag = True
            raise RuntimeError("Test error.")

        sender._send_packets = fail  # type: ignore[method-assign]
        with caplog.at_level(logging.ERROR, logger="pycozmo.general"):
            sender.run()
        errors = [record for record in caplog.records if record.levelno == logging.ERROR]
        assert "Failed to send packets SetHeadLight (seq 0)." in errors[0].getMessage()
        assert "Test error." in caplog.text

    def test_full_window_waits_for_acknowledgement(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(SendThread, "COLLECT_INTERVAL", 0.05)
        sender = SendThread(Mock(), ("127.0.0.1", 5551))
        while not sender.window.is_full():
            sender.window.put(protocol_encoder.OutputSilence())
        start = time.perf_counter()
        assert sender._collect_messages() == ([], 0)
        assert time.perf_counter() - start >= 0.04

        # An acknowledgement ends the wait early.
        monkeypatch.setattr(SendThread, "COLLECT_INTERVAL", 30.0)
        timer = threading.Timer(0.1, sender.ack, (0, 0))
        timer.start()
        start = time.perf_counter()
        sender._collect_messages()
        assert time.perf_counter() - start < 15.0
        timer.join()

    def test_disconnected_does_not_spin(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(SendThread, "COLLECT_INTERVAL", 0.05)
        sender = SendThread(Mock(), ("127.0.0.1", 5551))
        sender.disconnected = True
        start = time.perf_counter()
        assert sender._collect_messages() == ([], 0)
        assert time.perf_counter() - start >= 0.04
