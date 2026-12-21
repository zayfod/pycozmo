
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

    def test_turn_to_recorded_heading_sends_parameters(self) -> None:
        keyframe = anim_encoder.AnimTurnToRecordedHeading(
            offset_deg=-90, speed_deg_per_sec=120, accel_deg_per_sec_2=500, decel_deg_per_sec_2=600,
            tolerance_deg=3, num_half_revs=2, use_shortest_dir=True)
        pkt = PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("turn", [keyframe])).keyframes[0][0]
        self.assertEqual(pkt.to_bytes(), b"\xa6\xff\x78\x00\xf4\x01\x58\x02\x03\x00\x02\x00\x01")
