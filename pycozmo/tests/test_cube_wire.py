
import unittest

from pycozmo import protocol_encoder


class TestObjectConnect(unittest.TestCase):

    def test_connect_slot(self) -> None:
        pkt = protocol_encoder.ObjectConnect(factory_id=0x12345678, object_id=2)
        self.assertEqual(pkt.to_bytes(), b"\x78\x56\x34\x12\x02")
        decoded = protocol_encoder.ObjectConnect.from_bytes(pkt.to_bytes())
        self.assertEqual((decoded.factory_id, decoded.object_id), (0x12345678, 2))

    def test_disconnect_slot(self) -> None:
        pkt = protocol_encoder.ObjectConnect(factory_id=0, object_id=3)
        self.assertEqual(pkt.to_bytes(), b"\x00\x00\x00\x00\x03")
