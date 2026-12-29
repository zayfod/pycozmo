import sys
from pathlib import Path

from PIL import Image
import pytest

from pycozmo import anim_encoder
from pycozmo import procedural_face
from pycozmo.anim import PreprocessedClip
from pycozmo.tools import anim


def face_keyframe(t: int, x: float) -> anim_encoder.AnimProceduralFace:
    params = procedural_face.ProceduralFace().params
    return anim_encoder.AnimProceduralFace(
        trigger_time_ms=t, center_x=x, left_eye=params[5:24], right_eye=params[24:])


@pytest.mark.parametrize("explicit_prefix", [True, False])
def test_export_faces_with_duplicate_clip_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                explicit_prefix: bool) -> None:
    left = face_keyframe(0, -20.0)
    center = face_keyframe(0, 0.0)
    right = face_keyframe(0, 20.0)
    later = face_keyframe(33, 0.0)
    clips = anim_encoder.AnimClips([
        anim_encoder.AnimClip("same", [left, later]),
        anim_encoder.AnimClip("same", [center, right]),
    ])
    source = tmp_path / "clips.bin"
    clips.to_fb_file(str(source))
    prefix = tmp_path / "out" if explicit_prefix else source.with_suffix("")
    argv = ["pycozmo_anim", "images", str(source)]
    if explicit_prefix:
        argv.extend(["-p", str(prefix)])
    monkeypatch.setattr(sys, "argv", argv)
    expected = {
        f"{prefix.name}-same-000000.png": left,
        f"{prefix.name}-same-000000-duplicate2.png": center,
        f"{prefix.name}-same-000000-duplicate3.png": right,
        f"{prefix.name}-same-000033.png": later,
    }
    pixels = {name: PreprocessedClip.keyframe_to_im(keyframe).tobytes() for name, keyframe in expected.items()}
    assert len({pixels[name] for name in expected if "000000" in name}) == 3

    # Re-exporting with the same prefix preserves the deterministic names, not additional copies.
    for _ in range(2):
        anim.main()
        assert {path.name for path in tmp_path.glob("*.png")} == expected.keys()
        for name, data in pixels.items():
            with Image.open(tmp_path / name) as image:
                assert image.size == (128, 32)
                assert image.tobytes() == data
