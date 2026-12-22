
import unittest

from pycozmo import protocol_encoder
from pycozmo.frame import Frame


class TestFrame(unittest.TestCase):

    def test_from_bytes_multi(self) -> None:
        f = Frame.from_bytes(
            b'COZ\x03RE\x01\x07\x9d\n\xa0\n\x8f\x00\x04\x01\x00\x8f\x04\x1d\x00\x97\x1a\x00\x15\xb0\xaa\x9c'
            b'\xac\xb2@\xa8\xba^\xac\xb2@\x02\xb4\xa2\xa0\xb0\xaa@\xac\xb2`\xb0\xaa\x1b\x04 \x00\x03\x1f\x80'
            b'\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00\x00'
            b'\x00\x00\x00\x00\x04\x16\x00\x11\x1f\x80\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00'
            b'\x00\x00\x00\x00\x00')
        self.assertEqual(f.type.value, 7)
        self.assertEqual(f.first_seq, 2716)
        self.assertEqual(f.seq, 2719)
        self.assertEqual(f.ack, 142)
        self.assertEqual([type(pkt) for pkt in f.pkts], [
            protocol_encoder.OutputSilence,
            protocol_encoder.DisplayImage,
            protocol_encoder.LightStateCenter,
            protocol_encoder.LightStateSide,
        ])
        image = f.pkts[1]
        assert isinstance(image, protocol_encoder.DisplayImage)
        self.assertEqual(bytes(image.image),
                         b'\x15\xb0\xaa\x9c\xac\xb2@\xa8\xba^\xac\xb2@\x02\xb4\xa2\xa0\xb0\xaa@\xac\xb2`\xb0\xaa\x1b')
        lights = f.pkts[2]
        assert isinstance(lights, protocol_encoder.LightStateCenter)
        self.assertEqual([state.on_color for state in lights.states], [0x801f] * 3)

    def test_encode_decode(self) -> None:
        expected = \
            b'COZ\x03RE\x01\x07\x9d\n\xa0\n\x8f\x00\x04\x01\x00\x8f\x04\x1d\x00\x97\x1a\x00\x15\xb0\xaa\x9c' \
            b'\xac\xb2@\xa8\xba^\xac\xb2@\x02\xb4\xa2\xa0\xb0\xaa@\xac\xb2`\xb0\xaa\x1b\x04 \x00\x03\x1f\x80' \
            b'\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00\x00' \
            b'\x00\x00\x00\x00\x04\x16\x00\x11\x1f\x80\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00' \
            b'\x00\x00\x00\x00\x00'
        f = Frame.from_bytes(expected)
        actual = f.to_bytes()
        self.assertEqual(expected, actual)

    def test_packet_length_exceeds_frame(self) -> None:
        # The last packet, LightStateSide, is cut short.
        with self.assertRaises(ValueError):
            Frame.from_bytes(
                b'COZ\x03RE\x01\x07\x9d\n\xa0\n\x8f\x00\x04\x01\x00\x8f\x04\x1d\x00\x97\x1a\x00\x15\xb0\xaa\x9c'
                b'\xac\xb2@\xa8\xba^\xac\xb2@\x02\xb4\xa2\xa0\xb0\xaa@\xac\xb2`\xb0\xaa\x1b\x04 \x00\x03\x1f\x80'
                b'\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80\x1f\x80\t\x00\x00'
                b'\x00\x00\x00\x00\x04\x16\x00\x11\x1f\x80\x1f\x80\t\x00\x00\x00\x00\x00\x1f\x80')

    def test_ignore_decode_failures(self) -> None:
        # v2214 AnimationState packet with no client_drop_count field is ignored.
        f = Frame.from_bytes(
            b'COZ\x03RE\x01\t\x00\x00\x00\x00\x13\x00\x0b\x11\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00'
            b'\x00\x00\x00\x00\x00\x00\x00\x05\x0f\x00\xf1y\x8bJO$\x00\x00\x00\x06\x00\x00\x00\xff\x00')
        self.assertEqual(len(f.pkts), 1)
        ping = f.pkts[0]
        assert isinstance(ping, protocol_encoder.Ping)
        self.assertEqual(ping.counter, 1)
