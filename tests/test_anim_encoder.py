import json
import io
from functools import partial
from pathlib import Path
from unittest import mock

import pytest

from pycozmo import anim_encoder
from pycozmo import util

from pycozmo.anim_encoder import (
    AnimClips,
    AnimBackpackLights,
    AnimBodyMotion,
    AnimEvent,
    AnimFaceAnimation,
    AnimHeadAngle,
    AnimLiftHeight,
    AnimProceduralFace,
    AnimRecordHeading,
    AnimRobotAudio,
    AnimTurnToRecordedHeading,
)


ANIM_DIR = util.get_cozmo_anim_dir()


class TestClips:

    @pytest.mark.parametrize("existing", [True, False])
    def test_failed_fb_file_encoding_preserves_destination(self, tmp_path: Path, existing: bool) -> None:
        path = tmp_path / "clip.bin"
        original = b""
        if existing:
            valid = AnimClips([anim_encoder.AnimClip("valid", [AnimHeadAngle(angle_deg=0)])])
            valid.to_fb_file(str(path))
            original = path.read_bytes()

        # The int8 angle cannot be encoded. Failure must not truncate or create the output.
        invalid = AnimClips([anim_encoder.AnimClip("invalid", [AnimHeadAngle(angle_deg=128)])])
        with pytest.raises(TypeError):
            invalid.to_fb_file(str(path))
        if existing:
            assert path.read_bytes() == original
        else:
            assert not path.exists()

    def test_fb_file_matches_stream(self, tmp_path: Path) -> None:
        clips = AnimClips([anim_encoder.AnimClip("valid", [AnimHeadAngle(angle_deg=15)])])
        stream = io.BytesIO()
        clips.to_fb_stream(stream)
        path = tmp_path / "clip.bin"
        path.write_bytes(b"older output")
        clips.to_fb_file(str(path))
        assert path.read_bytes() == stream.getvalue()
        assert AnimClips.from_fb_file(str(path)).to_dict() == clips.to_dict()

    def test_json_file_reads_utf8(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        clips = AnimClips([anim_encoder.AnimClip("café", [])])
        path = tmp_path / "clip.json"
        path.write_text(json.dumps(clips.to_dict(), ensure_ascii=False), encoding="utf-8")
        monkeypatch.setattr(anim_encoder, "open", partial(open, encoding="cp1252"), raising=False)
        assert AnimClips.from_json_file(str(path)).to_dict() == clips.to_dict()

    def test_json_file_writes_utf8(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        clips = AnimClips([anim_encoder.AnimClip("café", [])])
        path = tmp_path / "clip.json"
        open_json = mock.Mock(wraps=partial(open, encoding="cp1252"))
        monkeypatch.setattr(anim_encoder, "open", open_json, raising=False)
        clips.to_json_file(str(path))
        # json.dump escapes non-ASCII by default, so verify the encoding explicitly.
        open_json.assert_called_once_with(str(path), "w", encoding="utf-8")
        assert json.loads(path.read_text(encoding="utf-8")) == clips.to_dict()

    def test_no_clips(self) -> None:
        data = json.loads("""
{
  "clips": []
}
        """)
        # Load from JSON
        clips = AnimClips.from_dict(data)
        assert len(clips.clips) == 0

        # Save to FB
        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        # Load from FB
        clips = clips.from_fb_stream(f)
        assert len(clips.clips) == 0

        # Save to JSON
        data2 = clips.to_dict()
        assert data == data2


class TestClip:

    def test_empty_clip(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips) == 1
        assert clips.clips[0].name == "test"
        assert len(clips.clips[0].keyframes) == 0

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips) == 1
        assert clips.clips[0].name == "test"
        assert len(clips.clips[0].keyframes) == 0

        data2 = clips.to_dict()
        assert data == data2


class TestHeadAngle:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [
          {
            "triggerTime_ms": 1,
            "durationTime_ms": 2,
            "angle_deg": 3,
            "angleVariability_deg": 4
          }
        ],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimHeadAngle)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.angle_deg == 3
        assert keyframe.variability_deg == 4

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimHeadAngle)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.angle_deg == 3
        assert keyframe.variability_deg == 4

        data2 = clips.to_dict()
        assert data == data2


class TestLiftHeight:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [
          {
            "triggerTime_ms": 1,
            "durationTime_ms": 2,
            "height_mm": 3,
            "heightVariability_mm": 4
          }
        ],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimLiftHeight)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.height_mm == 3
        assert keyframe.variability_mm == 4

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimLiftHeight)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.height_mm == 3
        assert keyframe.variability_mm == 4

        data2 = clips.to_dict()
        assert data == data2


class TestRecordHeading:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [
          {
            "triggerTime_ms": 1
          }
        ],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimRecordHeading)
        assert keyframe.trigger_time_ms == 1

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimRecordHeading)
        assert keyframe.trigger_time_ms == 1

        data2 = clips.to_dict()
        assert data == data2


class TestBodyMotion:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [
          {
            "triggerTime_ms": 1,
            "durationTime_ms": 2,
            "radius_mm": "3.0",
            "speed": 4
          }
        ],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimBodyMotion)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.radius_mm == 3
        assert keyframe.speed == 4

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimBodyMotion)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.radius_mm == 3
        assert keyframe.speed == 4

        data2 = clips.to_dict()
        assert data == data2


class TestBackpackLights:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [
          {
            "triggerTime_ms": 1,
            "durationTime_ms": 2,
            "Left": [
              1.0,
              2.0,
              3.0,
              4.0
            ],
            "Right": [
              1.0,
              2.0,
              3.0,
              4.0
            ],
            "Front": [
              1.0,
              2.0,
              3.0,
              4.0
            ],
            "Middle": [
              1.0,
              2.0,
              3.0,
              4.0
            ],
            "Back": [
              1.0,
              2.0,
              3.0,
              4.0
            ]
          }
        ],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimBackpackLights)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        for led in (keyframe.left, keyframe.front, keyframe.middle, keyframe.back, keyframe.right):
            assert led.red == 1
            assert led.green == 2
            assert led.blue == 3
            assert led.ir == 4

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimBackpackLights)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        for led in (keyframe.left, keyframe.front, keyframe.middle, keyframe.back, keyframe.right):
            assert led.red == 1
            assert led.green == 2
            assert led.blue == 3
            assert led.ir == 4

        data2 = clips.to_dict()
        assert data == data2

    def test_fractions_round_trip(self) -> None:
        light = anim_encoder.AnimLight(red=0.5, green=0.25, blue=1.0)
        clips = AnimClips([anim_encoder.AnimClip("test", [AnimBackpackLights(middle=light)])])
        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)
        keyframe = AnimClips.from_fb_stream(f).clips[0].keyframes[0]
        assert isinstance(keyframe, AnimBackpackLights)
        assert keyframe.middle.to_dict() == pytest.approx([0.5, 0.25, 1.0, 0.0])
        assert keyframe.middle.rgb() == (128, 64, 255)

    def test_rgb_is_clamped(self) -> None:
        assert anim_encoder.AnimLight(red=-0.1, green=1.5).rgb() == (0, 255, 0)

    def test_default_lights_are_not_shared(self) -> None:
        a = AnimBackpackLights()
        b = AnimBackpackLights()
        a.left.red = 1.0
        assert b.left.red == 0.0
        assert a.left is not a.right


@pytest.mark.skipif(not ANIM_DIR.exists(), reason="Cozmo resources not available")
def test_stock_backpack_lights_are_fractions() -> None:
    clip = AnimClips.from_fb_file(str(ANIM_DIR / "anim_bored_01.bin")).clips[0]
    lights = [kf for kf in clip.keyframes if isinstance(kf, AnimBackpackLights)]
    assert lights
    values = [v for kf in lights for led in (kf.left, kf.front, kf.middle, kf.back, kf.right) for v in led.to_dict()]
    assert all(0.0 <= v <= 1.0 for v in values)
    assert any(255 in led.rgb() for kf in lights for led in (kf.left, kf.front, kf.middle, kf.back, kf.right))


class TestTurnToRecordedHeading:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": [
          {
            "triggerTime_ms": 1,
            "durationTime_ms": 2,
            "offset_deg": 3,
            "speed_degPerSec": 4,
            "accel_degPerSec2": 5,
            "decel_degPerSec2": 6,
            "tolerance_deg": 7,
            "numHalfRevs": 8,
            "useShortestDir": true
          }
        ]
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimTurnToRecordedHeading)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.offset_deg == 3
        assert keyframe.speed_deg_per_sec == 4
        assert keyframe.accel_deg_per_sec_2 == 5
        assert keyframe.decel_deg_per_sec_2 == 6
        assert keyframe.tolerance_deg == 7
        assert keyframe.num_half_revs == 8
        assert keyframe.use_shortest_dir

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimTurnToRecordedHeading)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.duration_ms == 2
        assert keyframe.offset_deg == 3
        assert keyframe.speed_deg_per_sec == 4
        assert keyframe.accel_deg_per_sec_2 == 5
        assert keyframe.decel_deg_per_sec_2 == 6
        assert keyframe.tolerance_deg == 7
        assert keyframe.num_half_revs == 8
        assert keyframe.use_shortest_dir

        data2 = clips.to_dict()
        assert data == data2


class TestFaceAnimation:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [
          {
            "triggerTime_ms": 1,
            "animName": "test"
          }
        ],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimFaceAnimation)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.anim_name == "test"

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimFaceAnimation)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.anim_name == "test"

        data2 = clips.to_dict()
        assert data == data2


class TestProceduralFace:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [
          {
            "triggerTime_ms": 1,
            "faceAngle": 2.0,
            "faceCenterX": 3.0,
            "faceCenterY": 4.0,
            "faceScaleX": 5.0,
            "faceScaleY": 6.0,
            "leftEye": [
              1.0,
              2.0,
              3.0,
              4.0,
              5.0,
              6.0,
              7.0,
              8.0,
              9.0,
              10.0,
              11.0,
              12.0,
              13.0,
              14.0,
              15.0,
              16.0,
              17.0,
              18.0,
              19.0
            ],
            "rightEye": [
              1.0,
              2.0,
              3.0,
              4.0,
              5.0,
              6.0,
              7.0,
              8.0,
              9.0,
              10.0,
              11.0,
              12.0,
              13.0,
              14.0,
              15.0,
              16.0,
              17.0,
              18.0,
              19.0
            ]
          }
        ],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimProceduralFace)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.angle == 2.0
        assert keyframe.center_x == 3.0
        assert keyframe.center_y == 4.0
        assert keyframe.scale_x == 5.0
        assert keyframe.scale_y == 6.0
        for eye in (keyframe.left_eye, keyframe.right_eye):
            for i in range(19):
                assert eye[i] == float(i + 1)

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimProceduralFace)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.angle == 2.0
        assert keyframe.center_x == 3.0
        assert keyframe.center_y == 4.0
        assert keyframe.scale_x == 5.0
        assert keyframe.scale_y == 6.0
        for eye in (keyframe.left_eye, keyframe.right_eye):
            for i in range(19):
                assert eye[i] == float(i + 1)

        data2 = clips.to_dict()
        assert data == data2


@pytest.mark.parametrize("left_eye, right_eye", [([0.0] * 18, [0.0] * 19), ([0.0] * 19, [0.0] * 20)])
def test_procedural_face_needs_19_eye_parameters(left_eye: list[float], right_eye: list[float]) -> None:
    with pytest.raises(ValueError):
        AnimProceduralFace(left_eye=left_eye, right_eye=right_eye)


class TestRobotAudio:

    @pytest.mark.parametrize(("probabilities", "expected"), [
        ((), []), ((0.25, 0.5), [0.25, 0.5]), (0.5, [0.5]),
    ])
    def test_probabilities_round_trip(self, probabilities: tuple[float, ...] | float, expected: list[float]) -> None:
        keyframe = AnimRobotAudio(audio_event_ids=[12, 34], probabilities=probabilities)
        clips = AnimClips([anim_encoder.AnimClip("test", [keyframe])])
        binary = io.BytesIO()
        clips.to_fb_stream(binary)
        binary.seek(0)

        decoded = AnimClips.from_fb_stream(binary).clips[0].keyframes[0]
        assert isinstance(decoded, AnimRobotAudio)
        assert decoded.audio_event_ids == [12, 34]
        assert decoded.probabilities == expected

    def test_missing_probability_field_can_be_encoded(self) -> None:
        keyframe = AnimRobotAudio.from_dict({"audioEventId": [12]})
        clips = AnimClips([anim_encoder.AnimClip("test", [keyframe])])
        clips.to_fb_stream(io.BytesIO())
        assert keyframe.to_dict()["probability"] == []

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [
          {
            "triggerTime_ms": 1,
            "audioEventId": [
              2
            ],
            "volume": 3.0,
            "probability": [
              4.0
            ],
            "hasAlts": true
          }
        ],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimRobotAudio)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.audio_event_ids[0] == 2
        assert keyframe.volume == 3.0
        assert keyframe.probabilities[0] == 4.0
        assert keyframe.has_alts

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimRobotAudio)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.audio_event_ids[0] == 2
        assert keyframe.volume == 3.0
        assert keyframe.probabilities[0] == 4.0
        assert keyframe.has_alts

        data2 = clips.to_dict()
        assert data == data2


class TestEvent:

    def test_single(self) -> None:
        data = json.loads("""
{
  "clips": [
    {
      "Name": "test",
      "keyframes": {
        "LiftHeightKeyFrame": [],
        "ProceduralFaceKeyFrame": [],
        "HeadAngleKeyFrame": [],
        "RobotAudioKeyFrame": [],
        "BackpackLightsKeyFrame": [],
        "FaceAnimationKeyFrame": [],
        "EventKeyFrame": [
          {
            "triggerTime_ms": 1,
            "event_id": "test"
          }
        ],
        "BodyMotionKeyFrame": [],
        "RecordHeadingKeyFrame": [],
        "TurnToRecordedHeadingKeyFrame": []
      }
    }
  ]
}
        """)
        clips = AnimClips.from_dict(data)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimEvent)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.event_id == "test"

        f = io.BytesIO()
        clips.to_fb_stream(f)
        f.seek(0, io.SEEK_SET)

        clips = clips.from_fb_stream(f)
        assert len(clips.clips[0].keyframes) == 1
        keyframe = clips.clips[0].keyframes[0]
        assert isinstance(keyframe, AnimEvent)
        assert keyframe.trigger_time_ms == 1
        assert keyframe.event_id == "test"

        data2 = clips.to_dict()
        assert data == data2
