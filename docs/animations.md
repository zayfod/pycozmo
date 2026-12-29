# Animation execution

Animations are not executed as programs on the robot. PyCozmo, like the Cozmo app, converts animation keyframes into
protocol messages, and the robot executes each message as it arrives.

## Execution path

1. The client sends animation messages, one 30 Hz frame at a time. Each frame contains an `OutputAudio` or
   `OutputSilence` message, which marks the frame boundary, so silent animations need `OutputSilence` too.
2. The ESP8266 buffers the animation messages. It waits for several frames, or the end of the animation, before it
   starts, and pauses when the buffer runs low.
3. On each frame, the ESP8266 forwards motion targets to the RTIP, face images to the display and backpack lights
   through the RTIP to the body. Tracks can be enabled and disabled individually.
4. The RTIP runs the timed head, lift and wheel motions, decodes audio and drives the display. The body runs the
   motors and LED patterns.

`StartAnimation` reports `AnimationStarted`, and `AnimationEnded` when the animation ends, both with the animation ID
from `StartAnimation`. A canceled animation's `AnimationEnded` can arrive after the next animation is queued.
`EndAnimation` ends the active tracks and stops the animation's body motion. Wheels driven by other commands keep
going.
`AbortAnimation` clears the ESP8266 animation buffer.

## Face

The robot only shows images: each frame can carry one `DisplayImage`. PyCozmo renders procedural face keyframes, and
the faces between them, interpolated linearly, one per frame, as the Cozmo app does. Face animations are PNG sprite
sequences in `faceAnimations`, one image per frame. They take precedence over procedural faces.

## Head and lift

```text
AnimHead (0x93)    duration_ms:u16  angle_deg:i8
AnimLift (0x94)    duration_ms:u16  height_mm:u8
```

The robot moves to the target over the given duration. For example, a head angle of −20° over 1000 ms is
`93 e8 03 ec`. Animation assets also specify a variability, but it is not sent to the robot.

## Heading

`RecordHeading` (0x91) records the current heading. `TurnToRecordedHeading` (0x92) turns to a heading relative to it:

```text
TurnToRecordedHeading (0x92)
    offset_deg:i16            added to the recorded heading
    speed_deg_per_sec:i16
    accel_deg_per_sec_2:i16
    decel_deg_per_sec_2:i16
    tolerance_deg:u16
    num_half_revs:u16
    use_shortest_dir:u8
```

## Body motion

```text
AnimBody (0x99)    speed:i16  radius_mm:i16
```

A radius of 0 turns in place, with the speed in degrees per second, and 32767 drives straight. Other radii drive
along an arc, with the speed in mm/s.

## Ignoring tracks

`play_anim()` and `play_anim_group()` can ignore the body, head and lift tracks, as in the Cozmo SDK. PyCozmo leaves
those tracks' messages out of the frames it sends, so other commands keep control of the wheels, the head or the lift
while the animation plays. Starting, ending or canceling the animation does not stop them.

See [audio](audio.md) for the audio format.
