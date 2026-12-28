import pathlib

import numpy as np
import pytest
from PIL import Image

from pycozmo import anim_encoder
from pycozmo import anim_renderer
from pycozmo import procedural_face
from pycozmo import robot


def face_kf(t: int, center_x: float = 0.0) -> anim_encoder.AnimProceduralFace:
    eye = list(procedural_face.ProceduralFace().params[5:24])
    return anim_encoder.AnimProceduralFace(trigger_time_ms=t, center_x=center_x, left_eye=eye, right_eye=eye)


class TestClipRenderer:

    def test_duration_and_frames(self) -> None:
        clip = anim_encoder.AnimClip("test", [
            face_kf(0),
            anim_encoder.AnimHeadAngle(trigger_time_ms=500, duration_ms=500, angle_deg=40),
        ])
        renderer = anim_renderer.ClipRenderer(clip)
        assert renderer.duration_ms == 1000
        assert renderer.num_frames == robot.FRAME_RATE + 1
        states = list(renderer)
        assert len(states) == renderer.num_frames
        assert states[0].face.size == (128, 64)

    def test_face_interpolation(self) -> None:
        clip = anim_encoder.AnimClip("test", [face_kf(0, -20.0), face_kf(1000, 20.0)])
        mid = np.array(anim_renderer.ClipRenderer(clip).face_at(500))
        center = np.array(anim_renderer.render_face_params(tuple(face_kf(0, 0.0).face_params())))
        assert np.array_equal(mid, center)
        # Without interpolation, the first keyframe is held.
        held = np.array(anim_renderer.ClipRenderer(clip, interpolate=False).face_at(500))
        assert not np.array_equal(held, center)

    def test_sprite_sequence_holds_last_image(self, tmp_path: pathlib.Path) -> None:
        sprite_dir = tmp_path / "face_test"
        sprite_dir.mkdir()
        for i, x in enumerate((10, 60)):
            im = Image.new("L", (128, 64))
            im.paste(255, (x, 20, x + 20, 40))
            im.save(sprite_dir / f"face_test_{i:02}.png")
        clip = anim_encoder.AnimClip("test", [
            anim_encoder.AnimFaceAnimation(trigger_time_ms=0, anim_name="face_test"),
            face_kf(1000),
        ])
        renderer = anim_renderer.ClipRenderer(clip, face_anim_dir=tmp_path)
        last_sprite = np.array(renderer.face_at(40))
        assert last_sprite[30, 70]
        # Between the end of the sprite sequence and the next procedural face keyframe, the last image stays.
        assert np.array_equal(np.array(renderer.face_at(500)), last_sprite)
        procedural = np.array(anim_renderer.render_face_params(tuple(face_kf(1000).face_params())))
        assert np.array_equal(np.array(renderer.face_at(1000)), procedural)

    def test_sprite_sequence_extends_clip_duration(self, tmp_path: pathlib.Path) -> None:
        sprite_dir = tmp_path / "face_test"
        sprite_dir.mkdir()
        expected = []
        for i, x in enumerate((4, 34, 64, 94)):
            im = Image.new("L", (128, 64))
            im.paste(255, (x, 20, x + 16, 40))
            im.save(sprite_dir / f"face_test_{i:02}.png")
            expected.append(np.array(im.convert("1")))
        clip = anim_encoder.AnimClip("test", [
            anim_encoder.AnimFaceAnimation(trigger_time_ms=15, anim_name="face_test"),
        ])
        renderer = anim_renderer.ClipRenderer(clip, face_anim_dir=tmp_path)
        states = list(renderer)
        assert all(any(np.array_equal(np.array(state.face), sprite) for state in states) for sprite in expected)
        assert renderer.duration_ms == 149
        assert anim_renderer.clip_duration_ms(clip, face_anim_dir=tmp_path) == renderer.duration_ms
        assert anim_renderer.clip_duration_ms(clip) == 15
        assert anim_renderer.clip_duration_ms(clip, face_anim_dir=tmp_path / "missing") == 15

    def test_sprite_sequence_on_frame_boundaries(self, tmp_path: pathlib.Path) -> None:
        sprite_dir = tmp_path / "face_test"
        sprite_dir.mkdir()
        expected = []
        for i in range(50):
            im = Image.new("L", (128, 64))
            im.putpixel((i, 20), 255)
            im.save(sprite_dir / f"face_test_{i:02}.png")
            expected.append(np.array(im.convert("1")))
        clip = anim_encoder.AnimClip("test", [
            anim_encoder.AnimFaceAnimation(trigger_time_ms=100, anim_name="face_test"),
        ])
        renderer = anim_renderer.ClipRenderer(clip, face_anim_dir=tmp_path)
        states = list(renderer)
        for state, sprite in zip(states[3:53], expected, strict=True):
            assert np.array_equal(np.array(state.face), sprite)
        # A time just before the boundary still belongs to the preceding sprite.
        assert np.array_equal(np.array(renderer.face_at(599.999)), expected[14])
        assert np.array_equal(np.array(renderer.face_at(600)), expected[15])

    def test_head_and_lift_tracks(self) -> None:
        clip = anim_encoder.AnimClip("test", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=1000, angle_deg=40),
            anim_encoder.AnimLiftHeight(trigger_time_ms=0, duration_ms=0, height_mm=0),
        ])
        renderer = anim_renderer.ClipRenderer(clip)
        assert renderer.state_at(500).head_angle_deg == pytest.approx(20.0)
        assert renderer.state_at(1000).head_angle_deg == pytest.approx(40.0)
        # Lift height is clamped to the physical range.
        assert renderer.state_at(100).lift_height_mm == pytest.approx(robot.MIN_LIFT_HEIGHT.mm)

    def test_interrupted_head_movement(self) -> None:
        # The second keyframe starts halfway through the first one and continues from 20 degrees.
        clip = anim_encoder.AnimClip("test", [
            anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=1000, angle_deg=40),
            anim_encoder.AnimHeadAngle(trigger_time_ms=500, duration_ms=500, angle_deg=-20),
        ])
        renderer = anim_renderer.ClipRenderer(clip)
        assert renderer.state_at(750).head_angle_deg == pytest.approx(0.0)
        assert renderer.state_at(1000).head_angle_deg == pytest.approx(-20.0)

    def test_backpack_lights(self) -> None:
        red = anim_encoder.AnimLight(red=1.0)
        clip = anim_encoder.AnimClip("test", [
            anim_encoder.AnimBackpackLights(trigger_time_ms=100, duration_ms=200, middle=red),
        ])
        renderer = anim_renderer.ClipRenderer(clip)
        assert renderer.state_at(0).backpack[2] == (0, 0, 0)
        assert renderer.state_at(200).backpack[2] == (255, 0, 0)
        assert renderer.state_at(300).backpack[2] == (0, 0, 0)

    def test_to_display_interlaces(self) -> None:
        face = anim_renderer.render_face_params(tuple(procedural_face.ProceduralFace().params))
        display = np.array(anim_renderer.to_display(face))
        assert not display[1::2].any()
        assert display[::2].any()
