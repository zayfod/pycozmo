from typing import Any

import numpy as np
import pytest

import pycozmo
from pycozmo import anim_encoder
from pycozmo import audio
from pycozmo import protocol_encoder
from pycozmo.anim import PreprocessedClip


class TestAnimationWire:

    @pytest.mark.parametrize("second_start", [50, 100, 150])
    def test_body_motion_stops_only_when_no_replacement_has_started(self, second_start: int) -> None:
        first = anim_encoder.AnimBodyMotion(trigger_time_ms=0, duration_ms=100, speed=30)
        second = anim_encoder.AnimBodyMotion(trigger_time_ms=second_start, duration_ms=200, speed=50)
        clip = anim_encoder.AnimClip("drive", [second, first])
        packets = PreprocessedClip.from_anim_clip(clip).keyframes

        assert isinstance(packets[0][0], protocol_encoder.AnimBody)
        assert isinstance(packets[second_start][0], protocol_encoder.AnimBody)
        stop_times = {time for time, group in packets.items()
                      if any(isinstance(packet, protocol_encoder.AnimBody) and packet.speed == 0 for packet in group)}
        assert stop_times == ({100, second_start + 200} if second_start > 100 else {second_start + 200})

    def test_head_duration_uses_both_bytes(self) -> None:
        pkt = protocol_encoder.AnimHead(duration_ms=1000, angle_deg=-20)
        assert pkt.to_bytes() == b"\xe8\x03\xec"
        decoded = protocol_encoder.AnimHead.from_bytes(b"\xe8\x03\xec")
        assert (decoded.duration_ms, decoded.angle_deg) == (1000, -20)

    def test_lift_duration_uses_both_bytes(self) -> None:
        pkt = protocol_encoder.AnimLift(duration_ms=1500, height_mm=60)
        assert pkt.to_bytes() == b"\xdc\x05\x3c"
        decoded = protocol_encoder.AnimLift.from_bytes(b"\xdc\x05\x3c")
        assert (decoded.duration_ms, decoded.height_mm) == (1500, 60)

    def test_variability_does_not_change_duration(self) -> None:
        clip = anim_encoder.AnimClip("duration", [
            anim_encoder.AnimHeadAngle(duration_ms=1000, angle_deg=-20, variability_deg=4),
            anim_encoder.AnimLiftHeight(duration_ms=1500, height_mm=60, variability_mm=7),
        ])
        pkts = PreprocessedClip.from_anim_clip(clip).keyframes[0]
        assert [pkt.to_bytes() for pkt in pkts] == [b"\xe8\x03\xec", b"\xdc\x05\x3c"]

    def test_turn_to_recorded_heading_sends_parameters(self) -> None:
        keyframe = anim_encoder.AnimTurnToRecordedHeading(
            offset_deg=-90, speed_deg_per_sec=120, accel_deg_per_sec_2=500, decel_deg_per_sec_2=600,
            tolerance_deg=3, num_half_revs=2, use_shortest_dir=True)
        pkt = PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("turn", [keyframe])).keyframes[0][0]
        assert pkt.to_bytes() == b"\xa6\xff\x78\x00\xf4\x01\x58\x02\x03\x00\x02\x00\x01"


class FakeAnimationController:

    def __init__(self) -> None:
        self.frames: list[tuple[Any, Any, Any]] = []

    def play_anim_frame(self, audio_pkt: Any, image_pkt: Any, pkts: Any) -> None:
        self.frames.append((audio_pkt, image_pkt, pkts))

    def cancel_anim(self) -> None:
        pass


class TestPlayAnimEnd:

    def test_head_and_lift_in_one_frame(self, cli: pycozmo.Client) -> None:
        clip = anim_encoder.AnimClip("timing", [
            anim_encoder.AnimLiftHeight(trigger_time_ms=20, duration_ms=100, height_mm=60),
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=100, angle_deg=10),
        ])
        controller = FakeAnimationController()
        cli.anim_controller = controller  # type: ignore[assignment]
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip))
        _, _, packets = controller.frames[1]
        assert [type(packet) for packet in packets] == [protocol_encoder.AnimHead, protocol_encoder.AnimLift]

    def test_last_keyframe_finishes_before_end(self, cli: pycozmo.Client) -> None:
        clip = anim_encoder.AnimClip("end", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=100, angle_deg=0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=330, duration_ms=990, angle_deg=-20),
        ])
        ppclip = PreprocessedClip.from_anim_clip(clip)
        assert ppclip.duration_ms == 1320

        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.play_anim_ppclip(ppclip)
        frames = cli.anim_controller.frames  # type: ignore[attr-defined]
        pkts = [pkt for _, _, pkts in frames for pkt in pkts or ()]
        assert isinstance(pkts[-1], protocol_encoder.EndAnimation)
        # Frames from the last head keyframe up to, but not including, EndAnimation must cover its 990 ms.
        last_head = max(i for i, (_, _, pkts) in enumerate(frames)
                        if any(isinstance(pkt, protocol_encoder.AnimHead) for pkt in pkts or ()))
        assert (len(frames) - 1 - last_head) * 33 >= 990

    def test_keyframe_timing(self, cli: pycozmo.Client) -> None:
        clip = anim_encoder.AnimClip("timing", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=33, duration_ms=33, angle_deg=10),
            anim_encoder.AnimHeadAngle(trigger_time_ms=330, duration_ms=33, angle_deg=20),
        ])
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip))
        frames = cli.anim_controller.frames  # type: ignore[attr-defined]
        # The first frame starts the animation. Each keyframe is sent in the frame that contains its trigger time.
        head_frames = [i - 1 for i, (_, _, pkts) in enumerate(frames)
                       if any(isinstance(pkt, protocol_encoder.AnimHead) for pkt in pkts or ())]
        assert head_frames == [0, 1, 10]


class TestPlayAnimAudio:

    @pytest.fixture(autouse=True)
    def use_client(self, cli: pycozmo.Client) -> None:
        self.cli = cli

    def play(self, clip: anim_encoder.AnimClip, num_audio_pkts: int) -> list[tuple[Any, Any, Any]]:
        cli = self.cli
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        audio_pkts = audio.encode_pcm(np.zeros(num_audio_pkts * audio.SAMPLES_PER_FRAME, dtype=np.int16))
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip), audio_pkts)
        frames: list[tuple[Any, Any, Any]] = cli.anim_controller.frames  # type: ignore[attr-defined]
        # The first frame starts the animation and the last one ends it.
        assert frames[0][0] is None and frames[-1][0] is None
        assert [audio_pkt for audio_pkt, _, _ in frames[1:-1] if audio_pkt] == audio_pkts
        return frames

    def test_audio_starts_with_the_clip(self) -> None:
        clip = anim_encoder.AnimClip("audio", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=33, angle_deg=0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=330, duration_ms=330, angle_deg=10),
        ])
        frames = self.play(clip, 5)
        # One audio packet per frame from the first animation frame.
        assert all(audio_pkt for audio_pkt, _, _ in frames[1:6])
        assert not any(audio_pkt for audio_pkt, _, _ in frames[6:])

    def test_animation_lasts_until_the_audio_ends(self) -> None:
        clip = anim_encoder.AnimClip("audio", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=99, angle_deg=0),
        ])
        frames = self.play(clip, 20)
        assert len(frames) == 22
        assert isinstance(frames[-1][2][0], protocol_encoder.EndAnimation)


class TestInitAnimController:

    def test_id(self) -> None:
        assert protocol_encoder.PACKETS_BY_ID[0x9f] is protocol_encoder.InitAnimController
        assert protocol_encoder.InitAnimController().to_bytes() == b""


class TestPlayAnimTracks:

    @pytest.fixture(autouse=True)
    def use_client(self, cli: pycozmo.Client) -> None:
        self.cli = cli

    def sent_types(self, ignore_body_track: bool = False, ignore_head_track: bool = False,
                   ignore_lift_track: bool = False) -> set[str]:
        clip = anim_encoder.AnimClip("tracks", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=100, angle_deg=10),
            anim_encoder.AnimLiftHeight(trigger_time_ms=0, duration_ms=100, height_mm=50),
            anim_encoder.AnimBodyMotion(trigger_time_ms=0, duration_ms=100, radius_mm="TURN_IN_PLACE", speed=30),
            anim_encoder.AnimRecordHeading(trigger_time_ms=0),
            anim_encoder.AnimTurnToRecordedHeading(trigger_time_ms=200),
        ])
        cli = self.cli
        cli.anim_controller = FakeAnimationController()  # type: ignore[assignment]
        cli.play_anim_ppclip(PreprocessedClip.from_anim_clip(clip), ignore_body_track=ignore_body_track,
                             ignore_head_track=ignore_head_track, ignore_lift_track=ignore_lift_track)
        frames = cli.anim_controller.frames  # type: ignore[attr-defined]
        return {type(pkt).__name__ for _, _, pkts in frames for pkt in pkts or ()}

    def test_all_tracks(self) -> None:
        assert self.sent_types() == {"StartAnimation", "AnimHead", "AnimLift", "AnimBody", "RecordHeading",
                                     "TurnToRecordedHeading", "EndAnimation"}

    def test_ignore_body_track(self) -> None:
        assert self.sent_types(ignore_body_track=True) == {"StartAnimation", "AnimHead", "AnimLift", "EndAnimation"}

    def test_ignore_head_and_lift_tracks(self) -> None:
        assert self.sent_types(ignore_head_track=True, ignore_lift_track=True) == {
            "StartAnimation", "AnimBody", "RecordHeading", "TurnToRecordedHeading", "EndAnimation"}
