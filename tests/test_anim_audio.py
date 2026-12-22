import logging
import pathlib

import numpy as np
import pytest

from pycozmo import anim_audio
from pycozmo import anim_encoder
from pycozmo import audio
from pycozmo.audiokinetic import resolver
from pycozmo.audiokinetic import soundbank
from pycozmo.audiokinetic import wem
from tests.audiokinetic.wem_files import ima_block, make_wem


EVENT = 100


def make_mixer(tmp_path: pathlib.Path, data: bytes) -> anim_audio.AnimAudioMixer:
    """ A mixer with one event that plays one sound. """
    fspec = tmp_path / "11.wem"
    fspec.write_bytes(data)
    bank = soundbank.SoundBank()
    bank.objs = {
        EVENT: soundbank.Event(1, EVENT, "", [101]),
        101: soundbank.EventAction(1, 101, 3, soundbank.ACTION_PLAY, 1),
        1: soundbank.SFX(1, 1, "", 2, 11, 0, 0),
    }
    return anim_audio.AnimAudioMixer(resolver.EventResolver([bank], {11: str(fspec)}))


def constant_wem(sample: int) -> bytes:
    """ IMA ADPCM WEM at 48 kHz holding a constant sample for 10 blocks of 64 samples. """
    return make_wem(wem.FORMAT_IMA, 1, 0x24, 4, ima_block(sample, 0, [0, 8] * 32) * 10)


def audio_kf(trigger_time_ms: int, volume: float = 1.0, probabilities: list[float] | None = None,
             event_ids: tuple[int, ...] = (EVENT,)) -> anim_encoder.AnimRobotAudio:
    return anim_encoder.AnimRobotAudio(trigger_time_ms=trigger_time_ms, audio_event_ids=event_ids, volume=volume,
                                       probabilities=probabilities if probabilities is not None else [1.0])


class TestAnimAudioMixer:

    def test_mix_at_trigger_time(self, tmp_path: pathlib.Path) -> None:
        mixer = make_mixer(tmp_path, constant_wem(1000))
        track = mixer.mix(anim_encoder.AnimClip("test", [audio_kf(100, volume=0.5)]))
        assert track.dtype == np.int16
        assert len(track) % audio.SAMPLES_PER_FRAME == 0
        start = 100 * audio.SAMPLE_RATE // 1000
        assert not track[:start].any()
        # 640 samples at 48 kHz are about 297 samples at 22,320 Hz.
        assert track[start + 10:start + 280] == pytest.approx(500, abs=2)
        assert not track[start + 300:].any()

    def test_overlapping_sounds_add_up(self, tmp_path: pathlib.Path) -> None:
        mixer = make_mixer(tmp_path, constant_wem(1000))
        track = mixer.mix(anim_encoder.AnimClip("test", [audio_kf(0), audio_kf(0)]))
        assert track[100] == pytest.approx(2000, abs=4)

    def test_probability(self, tmp_path: pathlib.Path) -> None:
        mixer = make_mixer(tmp_path, constant_wem(1000))
        assert not mixer.mix(anim_encoder.AnimClip("test", [audio_kf(0, probabilities=[0.0])])).any()
        assert mixer.mix(anim_encoder.AnimClip("test", [audio_kf(0, probabilities=[])])).any()
        default = anim_encoder.AnimRobotAudio(audio_event_ids=[EVENT])
        assert mixer.mix(anim_encoder.AnimClip("test", [default])).any()
        plays = [mixer.mix(anim_encoder.AnimClip("test", [audio_kf(0, probabilities=[0.5])]), seed=seed).any()
                 for seed in range(100)]
        assert 30 < sum(plays) < 70

    def test_unknown_event(self, tmp_path: pathlib.Path) -> None:
        mixer = make_mixer(tmp_path, constant_wem(1000))
        assert len(mixer.mix(anim_encoder.AnimClip("test", [audio_kf(0, event_ids=(1,))]))) == 0

    def test_undecodable_sound_is_logged_once(self, tmp_path: pathlib.Path, caplog: pytest.LogCaptureFixture) -> None:
        mixer = make_mixer(tmp_path, b"not a WEM file")
        clip = anim_encoder.AnimClip("test", [audio_kf(0), audio_kf(500)])
        with caplog.at_level(logging.WARNING):
            assert not mixer.mix(clip).any()
        assert len(caplog.records) == 1
        assert "Failed to decode sound 11" in caplog.text
