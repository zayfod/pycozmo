#!/usr/bin/env python
"""

Song example. Cozmo sings one of its own songs.

Cozmo's resources include 45 songs, which Cozmo sings with its voice samples. It can dance along. This needs
Cozmo's resources: run "pycozmo_resources download" first.

"""

import time

import pycozmo


with pycozmo.connect() as cli:

    cli.load_anims()

    # Print the names of the songs.
    for name in sorted(cli.songs):
        print(name)

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        # Sing a song at its tempo and dance along.
        song = cli.songs["Yellow_Rose"]
        cli.sing(song.notes, song.tempo, dance=True)
        cli.wait_for(pycozmo.event.EvtAnimationCompleted, timeout=30.0)
