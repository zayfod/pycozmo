from typing import Any
from unittest.mock import Mock

import pytest

from pycozmo import activity
from pycozmo import behavior
from pycozmo import event
from pycozmo import singing
from pycozmo import util
from pycozmo.audiokinetic import midi
from pycozmo.audiokinetic import resolver
from pycozmo.audiokinetic import soundbanksinfo
from pycozmo.behavior import BehaviorContext, BehaviorSinging

from tests.behavior.fakes import FakeClient


CONF = {
    "behaviorClass": "Singing",
    "behaviorID": "Singing_YellowRose",
    "audioSwitchGroup": "Cozmo_Sings_120Bpm",
    "audioSwitch": "Cozmo_Sings_Yellow_Rose",
}
SONG = midi.MidiTrack(100.0, [midi.MidiNote(0.0, 0.5, 48, 127)])


class SingingClient(FakeClient):
    """ Knows one song. Songs end immediately. """

    def __init__(self) -> None:
        super().__init__()
        self.singing_voice: Any = Mock()
        self.songs = {"Yellow_rose": SONG}
        self.sung: list[tuple[list[midi.MidiNote], float, bool]] = []

    def sing(self, notes: list[midi.MidiNote], tempo: float, dance: bool = False) -> None:
        self.sung.append((notes, tempo, dance))
        self.anims.append("song")
        assert self.behavior is not None
        self.behavior.dispatch(event.EvtAnimationCompleted, self)


def test_sings_the_song_between_get_in_and_get_out() -> None:
    cli = SingingClient()
    behavior = BehaviorSinging(cli, CONF)  # type: ignore[arg-type]
    cli.behavior = behavior
    # Song names are matched regardless of case.
    assert behavior.wants_to_run(BehaviorContext(0.0))
    behavior.activate()
    assert cli.conn.done.wait(5.0)
    assert cli.anims == ["Singing_GetIn", "song", "Singing_GetOut"]
    # Cozmo dances at the tempo of the audio switch group.
    assert cli.sung == [(SONG.notes, 120.0, True)]
    cli.singing_voice.prepare.assert_called_once_with(SONG.notes)
    cli.singing_voice.render.assert_not_called()


def test_does_not_run_without_the_song_or_the_voice() -> None:
    cli = SingingClient()
    assert not BehaviorSinging(cli, dict(CONF, audioSwitch="Cozmo_Sings_Unknown")).wants_to_run(  # type: ignore[arg-type]
        BehaviorContext(0.0))
    cli.singing_voice = None
    assert not BehaviorSinging(cli, CONF).wants_to_run(BehaviorContext(0.0))  # type: ignore[arg-type]


def test_song_with_a_different_file_name() -> None:
    cli = SingingClient()
    cli.songs = {"Camptown": SONG}
    behavior = BehaviorSinging(cli, dict(CONF, audioSwitch="Cozmo_Sings_Camptown_Races"))  # type: ignore[arg-type]
    assert behavior.get_song() is SONG


def test_stopped_behavior_does_not_sing() -> None:
    cli = SingingClient()
    behavior = BehaviorSinging(cli, CONF)  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.stop_event.set()
    behavior.sing(SONG)
    assert cli.sung == []


@pytest.mark.skipif(not (util.get_cozmo_sound_dir() / "SoundbanksInfo.xml").exists(),
                    reason="Cozmo resources not available")
def test_cozmo_singing_behaviors() -> None:
    resource_dir = str(util.get_cozmo_asset_dir())
    sound_dir = util.get_cozmo_sound_dir()
    event_resolver = resolver.EventResolver.load(sound_dir)
    cli = SingingClient()
    cli.songs = singing.load_songs(soundbanksinfo.load_soundbanksinfo(str(sound_dir / "SoundbanksInfo.xml")),
                                   event_resolver)
    act = activity.load_activities(resource_dir)["Singing"]
    assert isinstance(act, activity.NeedBasedCooldownActivity) and act.implemented
    assert act.behavior_chooser is not None
    behaviors = behavior.load_behaviors(resource_dir, cli)  # type: ignore[arg-type]
    # Each of the Singing activity's behaviors sings one of Cozmo's songs at the tempo of a singing animation.
    for behavior_id in act.behavior_chooser.behavior_ids:
        b = behaviors[behavior_id]
        assert isinstance(b, BehaviorSinging)
        assert b.get_song() is not None, behavior_id
        assert b.tempo in (80.0, 100.0, 120.0)
