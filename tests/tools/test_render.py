import multiprocessing
import pathlib
import subprocess
import sys
import tempfile
from contextlib import nullcontext
from functools import partial
from unittest import mock

import pytest
from PIL import Image

import pycozmo

from pycozmo import anim_encoder
from pycozmo import anim_renderer
from pycozmo.tools import render


def make_state() -> anim_renderer.RenderState:
    clip = anim_encoder.AnimClip("test", [
        anim_encoder.AnimBodyMotion(trigger_time_ms=0, duration_ms=1000, radius_mm="TURN_IN_PLACE", speed=50),
        anim_encoder.AnimRobotAudio(trigger_time_ms=0),
    ])
    return anim_renderer.ClipRenderer(clip).state_at(100)


@pytest.mark.parametrize("hud, size", [(True, (render.WIDTH, render.HEIGHT)), (False, (128 * render.SCALE,
                                                                                       64 * render.SCALE))])
def test_compose(hud: bool, size: tuple[int, int]) -> None:
    im = render.compose(make_state(), "anim_test.bin", "anim_test_01", 1000, 0, 1, hud)
    assert im.mode == "RGB"
    assert im.size == size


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

def test_concat_list_uses_utf8(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clip = anim_encoder.AnimClip("test", [])
    segment = tmp_path / "café" / "seg000.mp4"
    monkeypatch.setattr(render, "open", partial(open, encoding="cp1252"), raising=False)
    with mock.patch.object(sys, "argv", ["pycozmo_render", "-j", "1"]), \
            mock.patch.object(pycozmo.util, "check_assets"), \
            mock.patch.object(pycozmo.util, "get_cozmo_anim_dir", return_value=tmp_path / "animations"), \
            mock.patch.object(render, "load_clips", return_value=[("test.bin", clip)]), \
            mock.patch.object(render, "find_ffmpeg", return_value="ffmpeg"), \
            mock.patch.object(tempfile, "TemporaryDirectory", return_value=nullcontext(str(tmp_path))), \
            mock.patch.object(multiprocessing, "Pool") as pool, \
            mock.patch.object(subprocess, "run") as run:
        pool.return_value.__enter__.return_value.map.return_value = [str(segment)]
        render.main()
    assert (tmp_path / "concat.txt").read_text(encoding="utf-8") == f"file '{segment.as_posix()}'\n"
    run.assert_called_once()
