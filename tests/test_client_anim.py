from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pytest

from pycozmo import Client
from pycozmo import anim
from pycozmo import anim_encoder
from pycozmo import audio
from pycozmo import protocol_encoder
from pycozmo import singing
from pycozmo import util


def test_play_anim_after_reloading_resources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cli: Client) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    anim_dir = util.get_cozmo_anim_dir()
    anim_dir.mkdir(parents=True)
    (util.get_cozmo_asset_dir() / "resources.txt").touch()
    maps = anim_dir.parent / "animationGroupMaps"
    maps.mkdir()
    (maps / "AnimationTriggerMap.json").write_text('{"Pairs": []}', encoding="utf-8")
    path = str(anim_dir / "clip.bin")

    with patch.object(cli, "play_anim_ppclip") as play:
        for angle in (10, 20):
            clip = anim_encoder.AnimClip("clip", [anim_encoder.AnimHeadAngle(angle_deg=angle)])
            anim_encoder.AnimClips([clip]).to_fb_file(path)
            cli.load_anims()
            cli.play_anim("clip")
            pkt = play.call_args.args[0].keyframes[0][0]
            assert isinstance(pkt, protocol_encoder.AnimHead)
            assert pkt.angle_deg == angle
        assert play.call_count == 2


def test_sing_without_voice_raises(cli: Client) -> None:
    with pytest.raises(ValueError):
        cli.play_song([singing.SongNote()])


def test_play_song_repeats_the_dance(cli: Client) -> None:
    cli.singing_voice = Mock()
    # 4 seconds of song.
    cli.singing_voice.render.return_value = np.ones(4 * audio.SAMPLE_RATE, dtype=np.int16)
    group = Mock()
    group.choose_member.return_value.name = "dance"
    cli.animation_groups = {"Singing_120bpm": group}
    cli._ppclips["dance"] = anim.PreprocessedClip({0: [protocol_encoder.AnimHead()]}, 1000)

    with patch.object(cli, "play_anim_ppclip") as play:
        cli.play_song([singing.SongNote(singing.NoteType.C2, singing.NoteDuration.Whole)] * 2, tempo=130,
                      dance=True)
    notes = cli.singing_voice.render.call_args.args[0]
    # A whole note at 130 bpm.
    assert notes[1].start == pytest.approx(4 * 60 / 130)
    ppclip, pkts = play.call_args.args
    assert ppclip.duration_ms == 4000
    assert len(pkts) == -(-4 * audio.SAMPLE_RATE // audio.SAMPLES_PER_FRAME)


def test_play_song_raises_the_head(cli: Client) -> None:
    cli.singing_voice = Mock()
    cli.singing_voice.render.return_value = np.ones(audio.SAMPLE_RATE, dtype=np.int16)

    with patch.object(cli, "play_anim_ppclip") as play:
        cli.play_song([singing.SongNote()])
    ppclip, pkts = play.call_args.args
    # Cozmo raises its head.
    [head] = ppclip.keyframes[0]
    assert isinstance(head, protocol_encoder.AnimHead) and head.angle_deg > 20
    assert pkts


def test_damaged_sound_resources_do_not_stop_animations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                         cli: Client) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    anim_dir = util.get_cozmo_anim_dir()
    anim_dir.mkdir(parents=True)
    (util.get_cozmo_asset_dir() / "resources.txt").touch()
    maps = anim_dir.parent / "animationGroupMaps"
    maps.mkdir()
    (maps / "AnimationTriggerMap.json").write_text('{"Pairs": []}', encoding="utf-8")
    clip = anim_encoder.AnimClip("clip", [anim_encoder.AnimHeadAngle(angle_deg=10)])
    anim_encoder.AnimClips([clip]).to_fb_file(str(anim_dir / "clip.bin"))
    sound_dir = util.get_cozmo_sound_dir()
    sound_dir.mkdir(parents=True)
    (sound_dir / "SoundbanksInfo.xml").write_text("<SoundBanksInfo", encoding="utf-8")

    cli.load_anims()
    assert cli.anim_audio_mixer is None
    assert cli.singing_voice is None
    with patch.object(cli, "play_anim_ppclip") as play:
        cli.play_anim("clip")
    assert play.call_count == 1
