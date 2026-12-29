#!/usr/bin/env python
"""

Song notes example. Cozmo sings a tune given as notes.

Notes range from C2 to C3 sharp and last a whole, three quarters, a half or a quarter of a bar. Cozmo sings them with
its voice samples. This needs Cozmo's resources: run "pycozmo_resources download" first.

"""

import time

import pycozmo
from pycozmo.singing import NoteDuration, NoteType, SongNote


# Twinkle, twinkle, little star.
TUNE = [
    SongNote(NoteType.C2, NoteDuration.Quarter),
    SongNote(NoteType.C2, NoteDuration.Quarter),
    SongNote(NoteType.G2, NoteDuration.Quarter),
    SongNote(NoteType.G2, NoteDuration.Quarter),
    SongNote(NoteType.A2, NoteDuration.Quarter),
    SongNote(NoteType.A2, NoteDuration.Quarter),
    SongNote(NoteType.G2, NoteDuration.Half),
]


with pycozmo.connect() as cli:

    cli.load_anims()

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        # Sing the tune at 100 beats per minute.
        cli.play_song(TUNE, tempo=100)
        cli.wait_for(pycozmo.event.EvtAnimationCompleted, timeout=30.0)
