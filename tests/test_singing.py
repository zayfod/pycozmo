import pathlib
import struct
from unittest.mock import patch

import numpy as np
import pytest

from pycozmo import anim_audio
from pycozmo import audio
from pycozmo import singing
from pycozmo import util
from pycozmo import Client
from pycozmo.audiokinetic import midi
from pycozmo.audiokinetic import resolver
from pycozmo.audiokinetic import soundbanksinfo


RATE = audio.SAMPLE_RATE


class FakeMixer(anim_audio.AnimAudioMixer):
    """ Decodes sources to the samples given by file ID. """

    def __init__(self, samples: dict[int, np.ndarray]) -> None:
        super().__init__(resolver.EventResolver([]))
        self.samples = samples
        self.resolver.sources = {file_id: resolver.AudioSource(file_id, "") for file_id in samples}

    def decode(self, source: resolver.AudioSource) -> np.ndarray | None:
        return self.samples[source.file_id]


def sustain(seconds: float, level: float = 10000.0) -> np.ndarray:
    return np.full(int(seconds * RATE), level)


def release_tail() -> np.ndarray:
    # Loud for 0.1 s, then silent.
    return np.concatenate([sustain(0.1), np.zeros(int(0.3 * RATE))])


def make_voice(samples: dict[int, np.ndarray], pitches: dict[int, int]) -> singing.SingingVoice:
    """ A voice with samples by file ID, for MIDI notes by file ID. """
    mixer = FakeMixer(samples)
    voice_files: dict[int, list[resolver.AudioSource]] = {}
    for file_id, pitch in pitches.items():
        voice_files.setdefault(pitch, []).append(mixer.resolver.sources[file_id])
    return singing.SingingVoice(voice_files, mixer)


def test_voice_files_by_note() -> None:
    names = {1: "Robot_VO__Singing_C2_Vel2_01_WM.wav", 2: "Robot_VO__Singing_A#2_Vel2_03_WM.wav",
             3: "Robot_VO__Singing_C3_Vel2_02_WM.wav", 4: "Robot_VO__Singing_Getin_02_1.wav",
             5: "CZM_Mid_Bingo.mid"}
    info: dict[int, soundbanksinfo.Info] = {
        file_id: soundbanksinfo.FileInfo(1, file_id, name, "", True, 0) for file_id, name in names.items()}
    mixer = FakeMixer({file_id: sustain(1.0) for file_id in names})
    voice = singing.SingingVoice.from_soundbanksinfo(info, mixer)
    assert {pitch: [source.file_id for source in sources] for pitch, sources in voice.voice_files.items()} == {
        48: [1], 58: [2], 60: [3]}


def test_no_voice_files_raise() -> None:
    with pytest.raises(ValueError):
        singing.SingingVoice({}, FakeMixer({}))


def test_note_uses_the_shortest_version_that_lasts() -> None:
    voice = make_voice({1: sustain(0.5, 10000.0), 2: sustain(1.0, 20000.0), 3: sustain(3.0, 30000.0),
                        4: release_tail()}, {1: 48, 2: 48, 3: 48, 4: 48})
    pcm = voice.render([midi.MidiNote(0.0, 0.8, 48, 127)])
    # The 1 s version, cut after the note and faded out.
    assert pcm[100] == 20000
    assert len(pcm) == pytest.approx((0.8 + singing.OVERLAP) * RATE, abs=2)
    assert abs(pcm[-1]) < 1000


def test_long_note_uses_the_longest_version() -> None:
    voice = make_voice({1: sustain(0.5)}, {1: 48})
    pcm = voice.render([midi.MidiNote(0.0, 2.0, 48, 127)])
    assert len(pcm) == pytest.approx(0.5 * RATE, abs=2)


def test_velocity_scales_the_note() -> None:
    voice = make_voice({1: sustain(1.0)}, {1: 48})
    assert voice.render([midi.MidiNote(0.0, 0.5, 48, 127)])[100] == 10000
    assert voice.render([midi.MidiNote(0.0, 0.5, 48, 64)])[100] == pytest.approx(10000 * 64 / 127, abs=1)


def test_note_is_held_until_the_next_one() -> None:
    voice = make_voice({1: sustain(2.0)}, {1: 48})
    pcm = voice.render([midi.MidiNote(0.0, 0.4, 48, 127), midi.MidiNote(0.5, 0.9, 48, 127)])
    # The gap between the notes is filled.
    assert pcm[int(0.45 * RATE)] == 10000


def test_rest_is_silent() -> None:
    voice = make_voice({1: sustain(2.0)}, {1: 48})
    pcm = voice.render([midi.MidiNote(0.0, 0.4, 48, 127), midi.MidiNote(1.0, 1.4, 48, 127)])
    assert not pcm[int(0.5 * RATE):int(0.95 * RATE)].any()
    assert pcm[int(1.1 * RATE)] == 10000


def test_short_custom_rest_is_silent(cli: Client) -> None:
    cli.singing_voice = make_voice({1: sustain(1.0)}, {1: 48})
    note = singing.SongNote(singing.NoteType.C2, singing.NoteDuration.Quarter)
    rest = singing.SongNote(singing.NoteType.Rest, singing.NoteDuration.Quarter)
    with patch.object(audio, "encode_pcm", wraps=audio.encode_pcm) as encode:
        cli.play_song([note, rest, note], 360.0)
    pcm = encode.call_args.args[0]
    assert pcm[RATE // 12] > 0
    assert not pcm[int(0.18 * RATE):int(0.32 * RATE)].any()
    assert pcm[int(0.41 * RATE)] > 0

def test_unrecorded_note_is_pitch_shifted() -> None:
    samples = np.sin(np.arange(RATE) * 2 * np.pi * 200 / RATE) * 10000
    voice = make_voice({1: samples}, {1: 60})
    pcm = voice.render([midi.MidiNote(0.0, 0.5, 72, 127)]).astype(float)
    # An octave up doubles the frequency.
    spectrum = np.abs(np.fft.rfft(pcm[:int(0.4 * RATE)]))
    assert np.argmax(spectrum) * RATE / int(0.4 * RATE) == pytest.approx(400, abs=5)


def test_render_nothing() -> None:
    voice = make_voice({1: sustain(1.0)}, {1: 48})
    assert len(voice.render([])) == 0


def test_song_to_midi() -> None:
    notes = singing.song_to_midi([
        singing.SongNote(singing.NoteType.C2, singing.NoteDuration.Quarter),
        singing.SongNote(singing.NoteType.Rest, singing.NoteDuration.Half),
        singing.SongNote(singing.NoteType.C3_Sharp, singing.NoteDuration.Whole),
    ], 120.0)
    assert notes == [midi.MidiNote(0.0, 0.5, 48, 127), midi.MidiNote(1.5, 3.5, 61, 127)]


def test_load_songs(tmp_path: pathlib.Path) -> None:
    # A beat of C2 at 100 bpm.
    contents = {1: b"\x25\x80" + struct.pack("<f", 100.0) + b"\x00\x90\x30\x7f\xcb\x00\x80\x30\x00", 2: b"\x25"}
    for file_id, data in contents.items():
        (tmp_path / "{}.wem".format(file_id)).write_bytes(data)
    names = {1: "CZM_Mid_Bingo.mid", 2: "CZM_Mid_Broken.mid", 3: "Robot_VO__Singing_C2_Vel2_01_WM.wav"}
    info: dict[int, soundbanksinfo.Info] = {
        file_id: soundbanksinfo.FileInfo(1, file_id, name, "", True, 0) for file_id, name in names.items()}
    event_resolver = resolver.EventResolver([], {file_id: str(tmp_path / "{}.wem".format(file_id))
                                                 for file_id in contents})
    songs = singing.load_songs(info, event_resolver)
    # The broken song is left out.
    assert list(songs) == ["Bingo"]
    assert songs["Bingo"].tempo == 100.0
    assert songs["Bingo"].notes == [midi.MidiNote(0.0, 0.6, 48, 127)]


@pytest.mark.skipif(not (util.get_cozmo_sound_dir() / "SoundbanksInfo.xml").exists(),
                    reason="Cozmo resources not available")
def test_cozmo_voice() -> None:
    sound_dir = util.get_cozmo_sound_dir()
    mixer = anim_audio.AnimAudioMixer(resolver.EventResolver.load(sound_dir))
    info = soundbanksinfo.load_soundbanksinfo(str(sound_dir / "SoundbanksInfo.xml"))
    voice = singing.SingingVoice.from_soundbanksinfo(info, mixer)
    # C2 to C3, the range of custom songs but C3 sharp.
    assert sorted(voice.voice_files) == list(range(48, 61))
    # Each note has a sustained version of half a second or less, and one of several seconds.
    for pitch in (48, 60):
        lengths = [len(samples) / RATE for samples in voice._get_sustains(pitch)]
        assert lengths[0] < 0.6 and lengths[-1] > 4.0
    songs = singing.load_songs(info, mixer.resolver)
    assert len(songs) >= 45
    assert songs["Yellow_Rose"].tempo == 100.0
    # The songs fit Cozmo's voice.
    pitches = {note.pitch for song in songs.values() for note in song.notes}
    assert min(pitches) >= 30 and max(pitches) <= 84
