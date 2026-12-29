"""

Cozmo's singing voice.

Cozmo sings with voice samples from its resources, recorded for each note from C2 to C3 (MIDI notes 48 to 60). Each
recording comes cut to several lengths, from about half a second to several seconds, alongside short release tails.
SingingVoice sings one note at a time: each note uses the shortest version that lasts until the next note, and fades
into it. Notes outside the recorded range are pitch-shifted from the nearest recorded note.

Cozmo's songs are WWise MIDI files in its resources, read with load_songs(). Custom songs are lists of SongNote
values, as in Anki's SDK.

"""

from collections.abc import Iterable
from dataclasses import dataclass
import enum
import random
import re

import numpy as np

from .logger import logger_animation
from . import anim_audio
from . import audio
from .audiokinetic import exception
from .audiokinetic import midi
from .audiokinetic import resolver
from .audiokinetic import soundbanksinfo


__all__ = [
    "NoteDuration",
    "NoteType",
    "SingingVoice",
    "SongNote",

    "load_songs",
    "song_to_midi",
]


# Voice sample file names, e.g. Robot_VO__Singing_A#2_Vel2_01_WM.wav.
VOICE_FILE_RE = re.compile(r"Robot_VO__Singing_([A-G]#?)(\d)_Vel\d+_\d+_WM\.wav")
# Song file names, e.g. CZM_Mid_Yellow_Rose.mid.
SONG_FILE_RE = re.compile(r"CZM_Mid_(\w+)\.mid")
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# MIDI note number of C0. C3 is 60.
MIDI_C0 = 24
# Release tails are silent in this window, in seconds, while sustained notes are loud.
SUSTAIN_WINDOW = (0.15, 0.25)
SUSTAIN_LEVEL = 1000.0
# A note shorter than the time to the next one by less than this, in seconds, is held until the next one, as song
# notes end a little early. Longer gaps are rests.
LEGATO_GAP = 0.2
# A note sounds this long into the next one, in seconds, and fades out over FADE.
OVERLAP = 0.02
FADE = 0.07


class NoteType(enum.IntEnum):
    """ Notes that custom songs can use, as in Anki's SDK, by MIDI note number. """
    C2 = 48
    C2_Sharp = 49
    D2 = 50
    D2_Sharp = 51
    E2 = 52
    F2 = 53
    F2_Sharp = 54
    G2 = 55
    G2_Sharp = 56
    A2 = 57
    A2_Sharp = 58
    B2 = 59
    C3 = 60
    C3_Sharp = 61
    Rest = 0


class NoteDuration(enum.Enum):
    """ Note durations that custom songs can use, as in Anki's SDK, in beats. """
    Whole = 4
    ThreeQuarter = 3
    Half = 2
    Quarter = 1


@dataclass(frozen=True)
class SongNote:
    """ A note of a custom song. """
    note_type: NoteType = NoteType.C2
    note_duration: NoteDuration = NoteDuration.Whole


class SingingVoice:
    """ Renders notes with Cozmo's singing voice samples. """

    def __init__(self, voice_files: dict[int, list[resolver.AudioSource]], mixer: anim_audio.AnimAudioMixer,
                 rng: random.Random | None = None) -> None:
        """ voice_files are the voice samples by MIDI note number; mixer decodes them. """
        if not voice_files:
            raise ValueError("No singing voice samples.")
        self.voice_files = voice_files
        self.mixer = mixer
        self.rng = rng or random.Random()
        # Decoded sustained versions by MIDI note number, shortest first.
        self._sustains: dict[int, list[np.ndarray]] = {}

    @classmethod
    def from_soundbanksinfo(cls, info: dict[int, soundbanksinfo.Info],
                            mixer: anim_audio.AnimAudioMixer) -> "SingingVoice":
        """ Find the voice samples by their file names in SoundbanksInfo.xml. """
        voice_files: dict[int, list[resolver.AudioSource]] = {}
        for file_id, file_info in info.items():
            if not isinstance(file_info, soundbanksinfo.FileInfo):
                continue
            match = VOICE_FILE_RE.fullmatch(file_info.name)
            source = mixer.resolver.sources.get(file_id)
            if match and source:
                pitch = MIDI_C0 + 12 * int(match.group(2)) + NOTE_NAMES.index(match.group(1))
                voice_files.setdefault(pitch, []).append(source)
        return cls(voice_files, mixer)

    def _get_sustains(self, pitch: int) -> list[np.ndarray]:
        """ Decode the sustained versions of a note's samples, leaving out release tails. """
        if pitch not in self._sustains:
            start, end = (int(t * audio.SAMPLE_RATE) for t in SUSTAIN_WINDOW)
            sustains = []
            for source in self.voice_files[pitch]:
                samples = self.mixer.decode(source)
                if samples is None or len(samples) < end:
                    continue
                if np.sqrt(np.mean(samples[start:end] ** 2)) > SUSTAIN_LEVEL:
                    sustains.append(samples)
            self._sustains[pitch] = sorted(sustains, key=len)
        return self._sustains[pitch]

    def _nearest_pitch(self, pitch: int) -> int:
        return min(self.voice_files, key=lambda recorded: (abs(recorded - pitch), recorded))

    def prepare(self, notes: Iterable[midi.MidiNote]) -> None:
        """ Decode the voice samples needed for a song ahead of playback. """
        for pitch in dict.fromkeys(note.pitch for note in notes):
            self._get_sustains(self._nearest_pitch(pitch))

    def _note_samples(self, pitch: int, length: int) -> np.ndarray | None:
        """ Return samples for a note that lasts at least length samples, if possible. """
        nearest = self._nearest_pitch(pitch)
        sustains = self._get_sustains(nearest)
        if not sustains:
            return None
        ratio = 2.0 ** ((pitch - nearest) / 12.0)
        # Pitch shifting by resampling shortens or lengthens the samples by ratio.
        samples = next((s for s in sustains if len(s) / ratio >= length), sustains[-1])
        if ratio != 1.0:
            samples = np.interp(np.arange(0.0, len(samples) - 1, ratio), np.arange(len(samples)), samples)
        return samples

    def render(self, notes: Iterable[midi.MidiNote]) -> np.ndarray:
        """ Render notes to int16 samples at audio.SAMPLE_RATE, one note at a time. """
        notes = sorted(notes, key=lambda note: note.start)
        if not notes:
            return np.zeros(0, dtype=np.int16)
        ends = [next_note.start if next_note.start - note.end < LEGATO_GAP else note.end
                for note, next_note in zip(notes, notes[1:])] + [notes[-1].end]
        length = int((max(ends) + OVERLAP) * audio.SAMPLE_RATE) + 1
        track = np.zeros(length)
        fade_length = int(FADE * audio.SAMPLE_RATE)
        for note, end in zip(notes, ends):
            start = int(note.start * audio.SAMPLE_RATE)
            note_length = int((end + OVERLAP) * audio.SAMPLE_RATE) - start
            if note_length <= 0:
                continue
            samples = self._note_samples(note.pitch, note_length)
            if samples is None:
                continue
            samples = samples[:note_length] * (note.velocity / 127.0)
            fade = min(fade_length, len(samples))
            samples[len(samples) - fade:] *= np.linspace(1.0, 0.0, fade)
            track[start:start + len(samples)] += samples
        track = np.trim_zeros(track, "b")
        return np.clip(np.round(track), -32768, 32767).astype(np.int16)


def song_to_midi(notes: Iterable[SongNote], tempo: float) -> list[midi.MidiNote]:
    """ Convert a custom song to MIDI notes at a tempo in beats per minute. Rests are left out. """
    beat = 60.0 / tempo
    midi_notes = []
    time = 0.0
    for note in notes:
        duration = note.note_duration.value * beat
        if note.note_type != NoteType.Rest:
            midi_notes.append(midi.MidiNote(time, time + duration, int(note.note_type), 127))
        time += duration
    return midi_notes


def load_songs(info: dict[int, soundbanksinfo.Info],
               event_resolver: resolver.EventResolver) -> dict[str, midi.MidiTrack]:
    """ Load Cozmo's songs by name, e.g. Yellow_Rose, finding them by their file names in SoundbanksInfo.xml. """
    songs = {}
    for file_id, file_info in info.items():
        if not isinstance(file_info, soundbanksinfo.FileInfo):
            continue
        match = SONG_FILE_RE.fullmatch(file_info.name)
        source = event_resolver.sources.get(file_id)
        if match and source:
            try:
                songs[match.group(1)] = midi.read_midi(source.read())
            except (exception.AudioKineticBaseError, OSError) as e:
                logger_animation.warning("Failed to load song {}: {}".format(file_info.name, e))
    return songs
