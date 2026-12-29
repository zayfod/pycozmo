import pathlib

from PIL import Image
import pytest

from pycozmo import anim
from pycozmo import anim_encoder
from pycozmo import anim_renderer
from pycozmo import lights
from pycozmo import procedural_face
from pycozmo import protocol_encoder
from pycozmo import util


def test_backpack_lights_keyframe_is_lit() -> None:
    clip = anim_encoder.AnimClip("test", [
        anim_encoder.AnimBackpackLights(trigger_time_ms=100, duration_ms=200,
                                        middle=anim_encoder.AnimLight(red=1.0)),
    ])
    ppclip = anim.PreprocessedClip.from_anim_clip(clip)
    on = [pkt for pkt in ppclip.keyframes[100] if isinstance(pkt, protocol_encoder.AnimBackpackLights)]
    off = [pkt for pkt in ppclip.keyframes[300] if isinstance(pkt, protocol_encoder.AnimBackpackLights)]
    assert on[0].colors[2] == lights.red.to_int16()
    assert on[0].colors[0] == lights.off.to_int16()
    assert list(off[0].colors) == [lights.off.to_int16()] * 5


def light_pkts(ppclip: anim.PreprocessedClip, time_ms: int) -> list[protocol_encoder.AnimBackpackLights]:
    return [pkt for pkt in ppclip.keyframes.get(time_ms, []) if isinstance(pkt, protocol_encoder.AnimBackpackLights)]


def test_consecutive_backpack_lights_are_not_turned_off_between() -> None:
    red = anim_encoder.AnimLight(red=1.0)
    clip = anim_encoder.AnimClip("test", [
        anim_encoder.AnimBackpackLights(trigger_time_ms=0, duration_ms=33, middle=red),
        anim_encoder.AnimBackpackLights(trigger_time_ms=33, duration_ms=33, front=red),
        anim_encoder.AnimBackpackLights(trigger_time_ms=200, duration_ms=33, back=red),
    ])
    ppclip = anim.PreprocessedClip.from_anim_clip(clip)
    # No off packet before the next colors, which would make the lights flicker.
    assert [pkt.colors[1] for pkt in light_pkts(ppclip, 33)] == [lights.red.to_int16()]
    # Off after the second keyframe, as the third one starts later, and after the last one.
    assert list(light_pkts(ppclip, 66)[0].colors) == [lights.off.to_int16()] * 5
    assert list(light_pkts(ppclip, 233)[0].colors) == [lights.off.to_int16()] * 5


def face(t: int, center_x: float) -> anim_encoder.AnimProceduralFace:
    params = procedural_face.ProceduralFace().params
    return anim_encoder.AnimProceduralFace(trigger_time_ms=t, center_x=center_x, left_eye=params[5:24],
                                           right_eye=params[24:43])


def images(ppclip: anim.PreprocessedClip) -> dict[int, bytes]:
    return {t: bytes(pkt.image) for t, pkts in ppclip.keyframes.items()
            for pkt in pkts if isinstance(pkt, protocol_encoder.DisplayImage)}


def test_procedural_faces_are_interpolated_per_frame() -> None:
    clip = anim_encoder.AnimClip("test", [face(0, 0.0), face(132, 40.0)])
    shown = images(anim.PreprocessedClip.from_anim_clip(clip))
    assert sorted(shown) == [0, 33, 66, 99, 132]
    # The face halfway is drawn halfway between the keyframes.
    halfway = anim.PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("test", [face(0, 20.0)]))
    assert shown[66] == images(halfway)[0]
    assert len(set(shown.values())) == 5


def test_close_procedural_faces_keep_the_frame_timing() -> None:
    # No frame is added between keyframes less than two frames apart, nor right before the next keyframe.
    clip = anim_encoder.AnimClip("test", [face(0, 0.0), face(33, 10.0), face(100, 20.0)])
    assert sorted(images(anim.PreprocessedClip.from_anim_clip(clip))) == [0, 33, 66, 100]


def test_face_animation_sprites_are_played(tmp_path: pathlib.Path) -> None:
    sprite_dir = tmp_path / "face_test"
    sprite_dir.mkdir()
    for i, color in enumerate((0, 255)):
        Image.new("L", (128, 64), color=color).save(sprite_dir / "face_test_{:05d}.png".format(i))
    clip = anim_encoder.AnimClip("test", [face(0, 0.0), anim_encoder.AnimFaceAnimation(33, "face_test")])
    ppclip = anim.PreprocessedClip.from_anim_clip(clip, tmp_path)
    shown = ppclip.keyframes[33]
    # The sprite takes precedence over the procedural face: the last image of a frame is shown.
    assert isinstance(shown[-1], protocol_encoder.DisplayImage)
    assert sorted(images(ppclip)) == [0, 33, 66]
    assert ppclip.duration_ms == 99
    # Without the face animation directory, sprites are skipped.
    assert sorted(images(anim.PreprocessedClip.from_anim_clip(clip))) == [0]


def test_off_grid_procedural_faces_do_not_interrupt_sprites(tmp_path: pathlib.Path) -> None:
    sprite_dir = tmp_path / "face_test"
    sprite_dir.mkdir()
    for i in range(3):
        Image.new("L", (128, 64), color=255).save(sprite_dir / f"{i}.png")
    clip = anim_encoder.AnimClip("test", [
        face(0, 0.0), face(50, 10.0), face(150, 20.0), anim_encoder.AnimFaceAnimation(33, "face_test"),
    ])
    shown = images(anim.PreprocessedClip.from_anim_clip(clip, tmp_path))
    assert sorted(t for t in shown if 33 <= t < 132) == [33, 66, 99]
    assert 0 in shown and 150 in shown

@pytest.mark.skipif(not util.get_cozmo_face_anim_dir().exists(), reason="Cozmo resources not available")
def test_cozmo_face_animations() -> None:
    sprites = anim_renderer.load_face_sprites(util.get_cozmo_face_anim_dir(), "face_bored_event_04")
    assert len(sprites) == 401
    assert all(sprite.size == (128, 64) for sprite in sprites)


def test_repeat() -> None:
    head = protocol_encoder.AnimHead(duration_ms=100, angle_deg=10)
    ppclip = anim.PreprocessedClip({0: [head], 200: [head]}, 300)
    repeated = ppclip.repeat(3)
    assert repeated.duration_ms == 900
    assert sorted(repeated.keyframes) == [0, 200, 300, 500, 600, 800]
    # The original clip is unchanged.
    assert sorted(ppclip.keyframes) == [0, 200]
