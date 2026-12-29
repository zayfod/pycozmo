#!/usr/bin/env python

import os

import pycozmo


with pycozmo.connect() as cli:

    # Set volume to ~75%.
    cli.set_volume(50000)

    # A 16-bit, 22050, 22320 or 48000 Hz file is required.
    cli.play_audio(os.path.join(os.path.dirname(__file__), "hello.wav"))
    cli.wait_for(pycozmo.event.EvtAudioCompleted)
