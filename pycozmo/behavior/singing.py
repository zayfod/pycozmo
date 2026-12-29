"""

Singing behavior.

"""

from typing import Any
import re

from .. import client
from ..audiokinetic import midi

from .base import BehaviorContext, ThreadedBehavior


__all__ = [
    "BehaviorSinging",
]


# Prefix of the audio switches that name the songs, e.g. Cozmo_Sings_Yellow_Rose.
SONG_SWITCH_PREFIX = "Cozmo_Sings_"
# The audio switch group names the dance tempo, e.g. Cozmo_Sings_100Bpm.
TEMPO_SWITCH_GROUP_RE = re.compile(r"Cozmo_Sings_(\d+)Bpm")
DEFAULT_TEMPO = 100.0
# Songs whose files are named differently from their audio switches.
SONG_FILE_NAMES = {
    "Camptown_Races": "Camptown",
    "Mary_Had_A_Little_Lamb": "Mary_Had_Little_Lamb",
    "Take_Me_Out_To_The_Ballgame": "Take_Me_Out_Ballgame",
}


class BehaviorSinging(ThreadedBehavior):
    """
    Sing one of Cozmo's songs and dance along, between the singing get-in and get-out animations.

    The behavior's audio switch names the song, and its audio switch group the dance tempo. Requires Cozmo's sound
    resources.
    """

    def __init__(self, cli: client.Client, conf: Any = None) -> None:
        super().__init__(cli, conf)
        conf = conf or {}
        #: Song name, e.g. Yellow_Rose.
        self.song_name = str(conf.get("audioSwitch", "")).removeprefix(SONG_SWITCH_PREFIX)
        self.song_name = SONG_FILE_NAMES.get(self.song_name, self.song_name)
        match = TEMPO_SWITCH_GROUP_RE.fullmatch(str(conf.get("audioSwitchGroup", "")))
        #: Dance tempo, in beats per minute.
        self.tempo = float(match.group(1)) if match else DEFAULT_TEMPO

    def get_song(self) -> midi.MidiTrack | None:
        """ Return the song, or None if it is not loaded. Song names are matched regardless of case. """
        song_name = self.song_name.lower()
        return next((song for name, song in self.cli.songs.items() if name.lower() == song_name), None)

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether Cozmo can sing the song. """
        return self.cli.singing_voice is not None and self.get_song() is not None and super().wants_to_run(context)

    def run(self) -> None:
        """ Sing the song between the get-in and get-out animations. """
        song = self.get_song()
        if song is None or self.cli.singing_voice is None:
            return
        # The first song decodes the voice samples, which takes a few seconds. Do it before the get-in animation.
        self.cli.singing_voice.prepare(song.notes)
        self.play("Singing_GetIn")
        self.sing(song)
        self.play("Singing_GetOut")

    def sing(self, song: midi.MidiTrack) -> None:
        """ Sing a song with the dance for the behavior's tempo and wait for it to end. """
        with self.lock:
            if self.stop_event.is_set():
                return
            self.anim_done.clear()
            self.playing = self.song_name
            self.cli.sing(song.notes, self.tempo, dance=True)
        duration = song.notes[-1].end if song.notes else 0.0
        self.anim_done.wait(duration + self.ANIM_TIMEOUT)
        with self.lock:
            self.playing = None
