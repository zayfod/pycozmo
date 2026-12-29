import multiprocessing
import pathlib
import subprocess
import sys
from functools import partial
from unittest import mock

import pytest
from PIL import Image, ImageFont

import pycozmo

from pycozmo import anim_encoder
from pycozmo import anim_renderer
from pycozmo.tools import render


def make_state(moving: bool = True, audio: bool = True) -> anim_renderer.RenderState:
    keyframes: list[anim_encoder.AnimKeyframe] = []
    if moving:
        keyframes.append(anim_encoder.AnimBodyMotion(
            trigger_time_ms=0, duration_ms=1000, radius_mm="TURN_IN_PLACE", speed=50))
    if audio:
        keyframes.append(anim_encoder.AnimRobotAudio(trigger_time_ms=0))
    clip = anim_encoder.AnimClip("test", keyframes)
    return anim_renderer.ClipRenderer(clip).state_at(100)


@pytest.mark.parametrize("hud, size", [(True, (render.WIDTH, render.HEIGHT)), (False, (128 * render.SCALE,
                                                                                       64 * render.SCALE))])
def test_compose(hud: bool, size: tuple[int, int]) -> None:
    im = render.compose(make_state(), "anim_test.bin", "anim_test_01", 1000, 0, 1, hud)
    assert im.mode == "RGB"
    assert im.size == size


@pytest.mark.parametrize("moving, audio", [(False, True), (True, False)])
def test_compose_with_bitmap_font(moving: bool, audio: bool) -> None:
    bitmap = getattr(ImageFont, "load_default_imagefont", ImageFont.load_default)()
    with mock.patch.object(render, "load_font", return_value=bitmap):
        im = render.compose(make_state(moving, audio), "anim_test.bin", "anim_test_01", 1000, 0, 1, True)
    assert im.size == (render.WIDTH, render.HEIGHT)


def test_render_segment_kills_ffmpeg_on_error() -> None:
    clip = anim_encoder.AnimClip("test", [anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=100)])
    proc = mock.MagicMock()
    with mock.patch.object(subprocess, "Popen", return_value=proc), \
            mock.patch.object(render, "compose", side_effect=ValueError("bad frame")):
        with pytest.raises(ValueError):
            render.render_segment(([(0, 1, "anim_test.bin", clip)], "out.mp4", "ffmpeg", "", True, True))
    proc.kill.assert_called_once()
    proc.wait.assert_called_once()


def test_list_includes_sprite_duration(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    sprite_dir = tmp_path / "faceAnimations" / "face_test"
    sprite_dir.mkdir(parents=True)
    for i in range(4):
        Image.new("L", (128, 64)).save(sprite_dir / f"{i}.png")
    clip = anim_encoder.AnimClip("test", [
        anim_encoder.AnimFaceAnimation(trigger_time_ms=15, anim_name="face_test"),
    ])
    with mock.patch.object(sys, "argv", ["pycozmo_render", "--list"]), \
            mock.patch.object(pycozmo.util, "check_assets"), \
            mock.patch.object(pycozmo.util, "get_cozmo_anim_dir", return_value=tmp_path / "animations"), \
            mock.patch.object(render, "load_clips", return_value=[("test.bin", clip)]):
        render.main()
    assert "0.15 s  test.bin" in capsys.readouterr().out


def write_ffmpeg_output(args: list[str], *, check: bool, fail_suffix: str | None) -> None:
    assert check
    destination = pathlib.Path(args[-1])
    if destination.suffix == fail_suffix:
        destination.write_bytes(b"partial output")
        raise subprocess.CalledProcessError(1, args)
    destination.write_bytes(b"new output")


@pytest.mark.parametrize("suffix", [".mp4", ".gif"])
@pytest.mark.parametrize("fails", [True, False])
def test_render_replaces_destination_only_after_success(tmp_path: pathlib.Path, suffix: str, fails: bool) -> None:
    destination = tmp_path / f"preview{suffix}"
    destination.write_bytes(b"existing output")
    clip = anim_encoder.AnimClip("test", [])
    with mock.patch.object(sys, "argv", ["pycozmo_render", "-o", str(destination)]), \
            mock.patch.object(pycozmo.util, "check_assets"), \
            mock.patch.object(pycozmo.util, "get_cozmo_anim_dir", return_value=tmp_path / "animations"), \
            mock.patch.object(render, "load_clips", return_value=[("test.bin", clip)]), \
            mock.patch.object(render, "find_ffmpeg", return_value="ffmpeg"), \
            mock.patch.object(multiprocessing, "Pool") as pool, \
            mock.patch.object(subprocess, "run",
                              side_effect=partial(write_ffmpeg_output, fail_suffix=suffix if fails else None)):
        pool.return_value.__enter__.return_value.map.return_value = ["segment.mp4"]
        if fails:
            with pytest.raises(subprocess.CalledProcessError):
                render.main()
        else:
            render.main()

    assert destination.read_bytes() == (b"existing output" if fails else b"new output")
    assert list(tmp_path.iterdir()) == [destination]


def test_concat_list_quotes_utf8_paths(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    segments = [pathlib.Path("café") / "seg001.mp4", pathlib.Path("O'Brien files") / "seg000.mp4"]
    concat = tmp_path / "concat.txt"
    monkeypatch.setattr(render, "open", partial(open, encoding="cp1252"), raising=False)
    render.write_concat_list(str(concat), [str(segment) for segment in segments])
    assert concat.read_text(encoding="utf-8") == (
        "file 'café/seg001.mp4'\n"
        "file 'O'\\''Brien files/seg000.mp4'\n"
    )
