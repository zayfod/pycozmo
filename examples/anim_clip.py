#!/usr/bin/env python
"""

Animation clip example. Building an animation in code and playing it.

An animation clip is a list of keyframes, each for one track: head angle, lift height, body motion, backpack lights,
face and sound. Each keyframe starts at a time from the start of the clip and moves its track to a target over a
duration. This clip nods, raises and lowers the lift, and lights the backpack green.

"""

import time

import pycozmo
from pycozmo.anim_encoder import AnimBackpackLights, AnimClip, AnimHeadAngle, AnimLiftHeight, AnimLight


clip = AnimClip("nod", [
    # Times are in milliseconds, angles in degrees and heights in millimeters.
    AnimHeadAngle(trigger_time_ms=0, duration_ms=300, angle_deg=20),
    AnimHeadAngle(trigger_time_ms=400, duration_ms=300, angle_deg=-10),
    AnimHeadAngle(trigger_time_ms=800, duration_ms=300, angle_deg=20),
    AnimHeadAngle(trigger_time_ms=1200, duration_ms=300, angle_deg=0),
    AnimLiftHeight(trigger_time_ms=0, duration_ms=500, height_mm=60),
    AnimLiftHeight(trigger_time_ms=1000, duration_ms=500, height_mm=32),
    AnimBackpackLights(trigger_time_ms=0, duration_ms=1500,
                       left=AnimLight(green=1.0), front=AnimLight(green=1.0), middle=AnimLight(green=1.0),
                       back=AnimLight(green=1.0), right=AnimLight(green=1.0)),
])


with pycozmo.connect() as cli:

    # Wait for the robot state.
    time.sleep(2.0)
    if cli.robot_on_charger:
        print("Take Cozmo off its charger first.")
    else:
        # Convert the clip to robot messages and play it.
        ppclip = pycozmo.anim.PreprocessedClip.from_anim_clip(clip)
        cli.play_anim_ppclip(ppclip)
        cli.wait_for(pycozmo.event.EvtAnimationCompleted, timeout=10.0)
