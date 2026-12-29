from pathlib import Path
from unittest.mock import patch

import pytest

from pycozmo import Client
from pycozmo import anim_encoder
from pycozmo import protocol_encoder
from pycozmo import util


def test_play_anim_after_reloading_resources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    anim_dir = util.get_cozmo_anim_dir()
    anim_dir.mkdir(parents=True)
    (util.get_cozmo_asset_dir() / "resources.txt").touch()
    maps = anim_dir.parent / "animationGroupMaps"
    maps.mkdir()
    (maps / "AnimationTriggerMap.json").write_text('{"Pairs": []}', encoding="utf-8")
    path = str(anim_dir / "clip.bin")

    cli = Client()
    with cli.conn.sock, patch.object(cli, "play_anim_ppclip") as play:
        for angle in (10, 20):
            clip = anim_encoder.AnimClip("clip", [anim_encoder.AnimHeadAngle(angle_deg=angle)])
            anim_encoder.AnimClips([clip]).to_fb_file(path)
            cli.load_anims()
            cli.play_anim("clip")
            pkt = play.call_args.args[0].keyframes[0][0]
            assert isinstance(pkt, protocol_encoder.AnimHead)
            assert pkt.angle_deg == angle
        assert play.call_count == 2
