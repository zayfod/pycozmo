import struct

import pytest

from pycozmo import util
from pycozmo.audiokinetic import exception
from pycozmo.audiokinetic import midi
from pycozmo.audiokinetic import resolver
from pycozmo.audiokinetic import soundbanksinfo


BEAT = midi.TICKS_PER_BEAT


def varlen(value: int) -> bytes:
    data = bytearray([value & 0x7f])
    value >>= 7
    while value:
        data.insert(0, 0x80 | (value & 0x7f))
        value >>= 7
    return bytes(data)


def track(tempo: float, events: bytes) -> bytes:
    return b"\x25\x80" + struct.pack("<f", tempo) + events


def test_read_notes_and_tempo() -> None:
    # At 120 bpm a beat is 0.5 s.
    data = track(120.0, (
        # Program change, controller and a meta event are skipped.
        b"\x00\xc0\x00" + b"\x00\xb0\x07\x64" + b"\x00\xff\x58\x04\x04\x02\x18\x08"
        # C3 for a beat, then E2 for two beats, with running status and a note-on of velocity 0 as the note-off.
        + b"\x00\x90\x3c\x7f" + varlen(BEAT) + b"\x80\x3c\x00"
        + b"\x00\x90\x34\x40" + varlen(2 * BEAT) + b"\x34\x00"))
    song = midi.read_midi(data)
    assert song.tempo == 120.0
    assert song.notes == [midi.MidiNote(0.0, 0.5, 60, 127), midi.MidiNote(0.5, 1.5, 52, 64)]


def test_notes_are_ordered_by_start() -> None:
    # The long first note ends after the second one.
    data = track(60.0, b"\x00\x90\x30\x7f" + varlen(BEAT // 2) + b"\x90\x32\x7f" + varlen(BEAT // 2)
                 + b"\x80\x32\x00" + varlen(BEAT) + b"\x80\x30\x00")
    assert [note.pitch for note in midi.read_midi(data).notes] == [48, 50]


def test_restarted_note_ends_the_playing_one() -> None:
    data = track(60.0, b"\x00\x90\x30\x7f" + varlen(BEAT) + b"\x90\x30\x40" + varlen(BEAT) + b"\x80\x30\x00")
    assert midi.read_midi(data).notes == [midi.MidiNote(0.0, 1.0, 48, 127), midi.MidiNote(1.0, 2.0, 48, 64)]


@pytest.mark.parametrize("data", [
    b"\x25\x80\x00",
    track(0.0, b""),
    track(100.0, b"\x00\x90\x30"),
    track(100.0, b"\x00\x90\x30\x7f\x80"),
    track(100.0, b"\x00\x30\x7f"),
    # A meta event cancels the running status.
    track(100.0, b"\x00\x90\x30\x7f" + b"\x00\xff\x01\x00" + b"\x00\x30\x00"),
])
def test_invalid_data_raises(data: bytes) -> None:
    with pytest.raises(exception.AudioKineticFormatError):
        midi.read_midi(data)


@pytest.mark.skipif(not (util.get_cozmo_sound_dir() / "SoundbanksInfo.xml").exists(),
                    reason="Cozmo resources not available")
def test_cozmo_songs() -> None:
    sound_dir = util.get_cozmo_sound_dir()
    event_resolver = resolver.EventResolver.load(sound_dir)
    info = soundbanksinfo.load_soundbanksinfo(str(sound_dir / "SoundbanksInfo.xml"))
    sources = [event_resolver.sources[file_id] for file_id, file_info in info.items()
               if file_info.name.startswith("CZM_Mid_") and file_id in event_resolver.sources]
    assert len(sources) >= 45
    for source in sources:
        song = midi.read_midi(source.read())
        assert 60.0 <= song.tempo <= 240.0
        assert song.notes
        # Songs last from a few seconds to a few minutes.
        assert 5.0 < song.notes[-1].end < 400.0
        assert all(0.0 <= note.start < note.end and 30 <= note.pitch <= 84 and note.velocity > 0
                   for note in song.notes)
