import socket
import time
from threading import Event
from typing import Any

import pycozmo


class TestConnection:

    @classmethod
    def setup_class(cls) -> None:
        pycozmo.setup_basic_logging(log_level="DEBUG", protocol_log_level="DEBUG")

    def setup_method(self) -> None:
        self.s_conn_e = Event()
        self.c_conn_e = Event()
        self.s_e = Event()
        self.c_e = Event()
        self.s = pycozmo.conn.Connection(server=True)
        self.s.add_handler(pycozmo.protocol_encoder.Connect, lambda cli, pkt: self.s_conn_e.set())
        self.c = pycozmo.conn.Connection(("127.0.0.1", 5551))
        self.c.add_handler(pycozmo.protocol_encoder.Connect, lambda cli, pkt: self.c_conn_e.set())
        self.started = False

    def teardown_method(self) -> None:
        # Stop even if the test fails, so that threads and the port are released.
        if self.started:
            self.stop()

    def start(self) -> None:
        self.s.start()
        self.c.start()
        self.started = True

    def stop(self) -> None:
        self.c.stop()
        self.s.stop()

    def connect(self) -> None:
        self.c.connect()
        assert self.s_conn_e.wait(2.0)
        assert self.c_conn_e.wait(2.0)

    def disconnect(self) -> None:
        self.c.disconnect()

    def test_connect(self) -> None:
        self.start()
        self.connect()
        self.disconnect()

    def test_ping(self) -> None:
        self.s.add_handler(pycozmo.protocol_encoder.Ping, lambda cli, pkt: self.s_e.set())
        self.c.add_handler(pycozmo.protocol_encoder.Ping, lambda cli, pkt: self.c_e.set())
        self.start()
        self.connect()
        # Pings are sent every Connection.PING_INTERVAL seconds.
        assert self.c_e.wait(2.0)
        assert self.s_e.wait(2.0)

    def test_send_30(self) -> None:
        COUNT = 30
        counts = []

        def on_set_robot_volume(cli: Any, pkt: pycozmo.protocol_encoder.SetRobotVolume) -> None:
            counts.append(pkt.level)
            if pkt.level == COUNT - 1:
                self.s_e.set()

        self.s.add_handler(pycozmo.protocol_encoder.SetRobotVolume, on_set_robot_volume)
        self.start()
        self.connect()
        for i in range(COUNT):
            self.c.send(pycozmo.protocol_encoder.SetRobotVolume(i))
        assert self.s_e.wait(5.0)
        assert counts == list(range(COUNT))


class TestRetransmission:

    def setup_method(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.thread = pycozmo.conn.SendThread(self.sock, ("127.0.0.1", 5551))

    def teardown_method(self) -> None:
        self.sock.close()

    def test_repeated_ack_does_not_postpone_retransmission(self) -> None:
        thread = self.thread
        for _ in range(3):
            thread.window.put(pycozmo.protocol_encoder.Ping())
        # The robot acknowledges the first packet, then keeps repeating that acknowledgement while it waits for the
        # second one.
        thread.ack(0, 0)
        first_ack_time = thread.last_ack_time
        time.sleep(thread.ACK_TIMEOUT * 1.5)
        thread.ack(0, 1)
        assert thread.last_ack_time == first_ack_time
        resent = thread._resend_messages()
        assert [seq for seq, _ in resent] == [1, 2]

    def test_progress_restarts_retransmission_timer(self) -> None:
        thread = self.thread
        for _ in range(3):
            thread.window.put(pycozmo.protocol_encoder.Ping())
        thread.ack(0, 0)
        time.sleep(thread.ACK_TIMEOUT * 1.5)
        thread.ack(1, 1)
        assert thread._resend_messages() == []

    def test_ping_bypasses_full_window(self) -> None:
        thread = self.thread
        while not thread.window.is_full():
            thread.window.put(pycozmo.protocol_encoder.Ping())
        sent_frames = thread.sent_frames
        thread.send(pycozmo.protocol_encoder.Ping(0.0, 1, 0))
        assert thread.sent_frames == sent_frames + 1
        assert thread.queue.empty()
