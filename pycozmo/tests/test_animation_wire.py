
import unittest

from pycozmo import anim_encoder, protocol_encoder
from pycozmo.anim import PreprocessedClip


class TestAnimationWire(unittest.TestCase):

    def test_head_duration_uses_both_bytes(self) -> None:
        pkt = protocol_encoder.AnimHead(duration_ms=1000, angle_deg=-20)
        self.assertEqual(pkt.to_bytes(), b"\xe8\x03\xec")
        decoded = protocol_encoder.AnimHead.from_bytes(b"\xe8\x03\xec")
        self.assertEqual((decoded.duration_ms, decoded.angle_deg), (1000, -20))

    def test_lift_duration_uses_both_bytes(self) -> None:
        pkt = protocol_encoder.AnimLift(duration_ms=1500, height_mm=60)
        self.assertEqual(pkt.to_bytes(), b"\xdc\x05\x3c")
        decoded = protocol_encoder.AnimLift.from_bytes(b"\xdc\x05\x3c")
        self.assertEqual((decoded.duration_ms, decoded.height_mm), (1500, 60))

    def test_variability_does_not_change_duration(self) -> None:
        clip = anim_encoder.AnimClip("duration", [
            anim_encoder.AnimHeadAngle(duration_ms=1000, angle_deg=-20, variability_deg=4),
            anim_encoder.AnimLiftHeight(duration_ms=1500, height_mm=60, variability_mm=7),
        ])
        pkts = PreprocessedClip.from_anim_clip(clip).keyframes[0]
        self.assertEqual([pkt.to_bytes() for pkt in pkts], [b"\xe8\x03\xec", b"\xdc\x05\x3c"])
