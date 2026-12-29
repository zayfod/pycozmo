"""

AudioKinetic WWise MIDI file reading.

Cozmo's songs are stored as WWise MIDI files: a 6-byte header with the tempo, followed by the events of a single MIDI
track, without the standard MIDI file headers. Only notes are read; controllers, program changes and meta events are
skipped.

"""

from dataclasses import dataclass
import struct

from . import exception


__all__ = [
    "TICKS_PER_BEAT",

    "MidiNote",
    "MidiTrack",

    "read_midi",
]


#: MIDI ticks per beat (quarter note) in Cozmo's songs.
TICKS_PER_BEAT = 9600
#: Header length.
HEADER_SIZE = 6


@dataclass(frozen=True)
class MidiNote:
    """ A note: start and end time in seconds, MIDI note number (60 is C3) and velocity (1-127). """
    start: float
    end: float
    pitch: int
    velocity: int


@dataclass(frozen=True)
class MidiTrack:
    """ The notes of a MIDI file, in order of their start, and its tempo in beats per minute. """
    tempo: float
    notes: list[MidiNote]


def _read_varlen(data: bytes, pos: int) -> tuple[int, int]:
    """ Read a variable-length quantity. Return the value and the position after it. """
    value = 0
    while True:
        if pos >= len(data):
            raise exception.AudioKineticFormatError("Truncated MIDI variable-length value.")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7f)
        if not byte & 0x80:
            return value, pos


def read_midi(data: bytes) -> MidiTrack:
    """ Read the notes of a WWise MIDI file. """
    if len(data) < HEADER_SIZE:
        raise exception.AudioKineticFormatError("MIDI file too short.")
    tempo = float(struct.unpack_from("<f", data, 2)[0])
    if not tempo > 0.0:
        raise exception.AudioKineticFormatError("Invalid MIDI tempo {}.".format(tempo))
    seconds_per_tick = 60.0 / tempo / TICKS_PER_BEAT

    notes = []
    # Start tick and velocity of the notes that are on, by note number.
    playing: dict[int, tuple[int, int]] = {}
    pos = HEADER_SIZE
    tick = 0
    status = 0
    while pos < len(data):
        delta, pos = _read_varlen(data, pos)
        tick += delta
        if pos >= len(data):
            break
        if data[pos] & 0x80:
            status = data[pos]
            pos += 1
        if status == 0xff:
            # Meta event: type, length, data. Meta and system exclusive events cancel the running status.
            length, pos = _read_varlen(data, pos + 1)
            pos += length
            status = 0
            continue
        if status in (0xf0, 0xf7):
            # System exclusive event: length, data.
            length, pos = _read_varlen(data, pos)
            pos += length
            status = 0
            continue
        event = status & 0xf0
        if event in (0xc0, 0xd0):
            # Program change and channel pressure have one data byte.
            pos += 1
            continue
        if event < 0x80 or pos + 2 > len(data):
            raise exception.AudioKineticFormatError("Invalid MIDI event at byte {}.".format(pos))
        pitch, velocity = data[pos], data[pos + 1]
        pos += 2
        if event in (0x80, 0x90) and pitch in playing:
            # A note-off, or a note-on for a pitch that is playing, ends the note.
            start, start_velocity = playing.pop(pitch)
            notes.append(MidiNote(start * seconds_per_tick, tick * seconds_per_tick, pitch, start_velocity))
        if event == 0x90 and velocity:
            playing[pitch] = (tick, velocity)
    notes.sort(key=lambda note: note.start)
    return MidiTrack(tempo, notes)
