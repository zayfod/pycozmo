
PyCozmo
=======

`PyCozmo` is a pure-Python communication library, alternative SDK, and application for the
[Cozmo robot](https://www.digitaldreamlabs.com/pages/cozmo) . It allows controlling a Cozmo robot directly, without
having to go through a mobile device, running the Cozmo app.

The library is loosely based on the [Anki Cozmo Python SDK](https://github.com/anki/cozmo-python-sdk) and the
[cozmoclad](https://pypi.org/project/cozmoclad/) ("C-Like Abstract Data") library.

This project is a tool for exploring the hardware and software of the Digital Dream Labs (originally Anki) Cozmo robot.
It is unstable and heavily under development.


Usage
-----

Basic:

```python
import time
import pycozmo

with pycozmo.connect() as cli:
    cli.set_head_angle(angle=0.6)
    time.sleep(1)
```

Advanced:

```python
import pycozmo

cli = pycozmo.Client()
cli.start()
cli.connect()
cli.wait_for_robot()

cli.drive_wheels(lwheel_speed=50.0, rwheel_speed=50.0, duration=2.0)

cli.disconnect()
cli.stop()
```


Documentation
-------------

[https://pycozmo.readthedocs.io/](https://pycozmo.readthedocs.io/)


Robot Support
-------------

Sensors:
- [x] Camera
- [x] Cliff sensor
- [x] Accelerometers
- [x] Gyro
- [x] Battery voltage
- [x] Cube battery voltage
- [x] Cube accelerometers
- [x] Backpack button (v1.5 hardware and newer)

Actuators:
- [x] Wheel motors
- [x] Head motor
- [x] Lift motor
- [x] OLED display
- [x] Speaker
- [x] Backpack LEDs
- [x] IR LED
- [x] Cube LEDs
- [x] Platform LEDs (when available)

On-board functions (see [docs/functions.md](docs/functions.md) for details:
- [x] Wi-Fi AP
- [x] Cube and charging platform radio
- [x] Localization
- [x] Path tracking
- [x] NV RAM storage
- [x] Over-the-air (OTA) firmware updates

Off-board functions (see [docs/offboard_functions.md](docs/offboard_functions.md) for details:
- [x] Procedural face generation
- [x] Cozmo animations from FlatBuffers .bin files
- [x] Animation sound
- [ ] Personality engine - work in progress
- [ ] Cozmo behaviors - work in progress
- [x] Motion detection
- [ ] Object (cube and platform) detection
- [x] Cube marker recognition (see [docs/markers.md](docs/markers.md))
- [ ] Face detection
- [ ] Face recognition
- [ ] Facial expression estimation
- [ ] Pet detection
- [x] Camera calibration
- [ ] Navigation map building
- [ ] Text-to-speech
- [x] Songs

Extra off-board functions:
- [ ] Vector animations from FlatBuffers .bin files
- [ ] Vector behaviors
- [ ] ArUco marker recognition
- [ ] Cozmo and Vector robot detection
- [ ] Drivable area estimation
- [ ] Voice commands

If you have ideas for other functionality [share them via GitHub](https://github.com/zayfod/pycozmo/issues).


Tools
-----

The tools are installed as commands with PyCozmo.

- [pycozmo_app](pycozmo/tools/app.py) - an alternative Cozmo application, implementing off-board functions
    ([video](https://youtu.be/gMEc6RzIm-E)).
- [pycozmo_dump](pycozmo/tools/dump.py) - a command-line application that can read and annotate Cozmo communication
    from [pcap files](https://en.wikipedia.org/wiki/Pcap) or capture it live using
    [pypcap](https://github.com/pynetwork/pypcap).
- [pycozmo_replay](pycozmo/tools/replay.py) - a basic command-line application that can replay .pcap files back to
    Cozmo.
- [pycozmo_anim](pycozmo/tools/anim.py) - a tool for examining and manipulating animation files.
- [pycozmo_render](pycozmo/tools/render.py) - renders animations to MP4 or GIF without a robot (needs ffmpeg).
- [pycozmo_update](pycozmo/tools/update.py) - a tool for over-the-air (OTA) updates of Cozmo's firmware.
- [protocol_generator](pycozmo/tools/protocol_generator.py) - a development tool for generating Cozmo protocol encoder
    code, run with `python -m pycozmo.tools.protocol_generator`. It is not installed as a command.

**Note**: PyCozmo and its protocol generator in particular could be used as a base for creating a Cozmo protocol
encoder code generator for languages other than Python (C/C++, Java, etc.).
 

Examples
--------

Basic:
- [minimal.py](examples/minimal.py) - minimal code to communicate with Cozmo, using PyCozmo
- [extremes.py](examples/extremes.py) - demonstrates Cozmo lift and head control
- [backpack_lights.py](examples/backpack_lights.py) - demonstrates Cozmo backpack LED control
- [display_image.py](examples/display_image.py) - demonstrates visualization of image files on Cozmo's display
- [events.py](examples/events.py) - demonstrates event handling
- [camera.py](examples/camera.py) - demonstrates capturing a camera image 
- [go_to_pose.py](examples/go_to_pose.py) - demonstrates moving to a specific pose (position and orientation) 
- [path.py](examples/path.py) - demonstrates following a predefined path
- [imu.py](examples/imu.py) - demonstrates reading Cozmo's accelerometer and gyroscope

Advanced:
- [display_lines.py](examples/display_lines.py) - demonstrates 2D graphics, using
    [PIL.ImageDraw](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html) on Cozmo's display
    ([video](https://youtu.be/ZT81PlmItrU))
- [rc.py](examples/rc.py) - turns Cozmo into an RC tank that can be driven with an XBox 360 Wireless controller or 
    Logitech Gamepad F310
- [video.py](examples/video.py) - demonstrates visualizing video captured from the camera back on display
- [motion.py](examples/motion.py) - demonstrates camera motion detection: Cozmo's eyes look toward motion
- [markers.py](examples/markers.py) - demonstrates recognizing cube and charging platform markers in camera images
- [cube_acceleration.py](examples/cube_acceleration.py) - demonstrates streaming light cube accelerometer readings
- [cube_lights.py](examples/cube_lights.py) - demonstrates cube connection and LED control
- [cube_light_animation.py](examples/cube_light_animation.py) - demonstrates cube LED animation control
- [charger_lights.py](examples/charger_lights.py) - demonstrates Cozmo charging platform LED control
- [audio.py](examples/audio.py) - demonstrates 22 kHz, 16-bit, mono WAVE file playback through Cozmo's speaker 
- [nvram.py](examples/nvram.py) - demonstrates reading data from Cozmo's NVRAM (non-volatile memory)
- [procedural_face.py](examples/procedural_face.py) - demonstrates drawing a procedural face on Cozmo's display
- [procedural_face_show.py](examples/procedural_face_show.py) - demonstrates generating a procedural face
- [procedural_face_expressions.py](examples/procedural_face_expressions.py) - demonstrates displaying various facial
    expressions ([video](https://youtu.be/UyMTEOG2FyU))
- [anim.py](examples/anim.py) - demonstrates animating Cozmo
- [anim_clip.py](examples/anim_clip.py) - demonstrates building an animation in code and playing it
- [song_notes.py](examples/song_notes.py) - demonstrates Cozmo singing a tune given as notes
- [song.py](examples/song.py) - demonstrates Cozmo singing one of its own songs
- [behavior.py](examples/behavior.py) - demonstrates implementing and running a behavior
- [behavior_anim.py](examples/behavior_anim.py) - demonstrates a behavior that plays Cozmo's animations
- [activity.py](examples/activity.py) - demonstrates choosing behaviors with an activity and its behavior chooser
- [brain.py](examples/brain.py) - demonstrates a brain that runs an activity and reacts to being picked up


PyCozmo In The Wild
-------------------

- [Expressive Eyes](https://github.com/CatherineChambers/Expressive-Eyes) - rendering various facial expressions using
    PyCozmo's procedural_face module
- an [application](https://github.com/paulbaumgarten/paulbaumgarten/blob/6d9025ec715e0b5f133ce9b7e39e74a5389c5334/myp/cozmo/assets/02-camera.py)
    that recognizes [ArUco markers](https://docs.opencv.org/master/d5/dae/tutorial_aruco_detection.html), using OpenCV
- a [ROS2 driver](https://github.com/solosito/cozmo_ros2_ws/)
- another [ROS2 driver](https://github.com/brean/cozmo_ros)
- [sim-to-real reinforcement learning](https://github.com/kapoorkrish/cozmo-rl), with policies trained in simulation
    and run on Cozmo
- [SmartCozmo](https://github.com/sun4git/SmartCozmo) - an LLM brain with voice chat
- [cozmo-oss](https://github.com/qaemu/cozmo-oss) - a GPT voice assistant on a Raspberry Pi
- [cozmo-direct-control](https://github.com/3D-aslan/cozmo-direct-control) - direct control with LLM voice chat
- [cozmo-companion](https://github.com/vicorio27/cozmo-companion) - controls Cozmo without the official app
- a Cozmo [controller](https://github.com/feagi/embodiment-controllers) for the FEAGI framework
- [sobotify](https://github.com/hhuebert/sobotify) - a framework for turning robots into social robots, with Cozmo
    support


Connecting to Cozmo over Wi-Fi
------------------------------

A Wi-Fi connection needs to be established with Cozmo before using PyCozmo applications.

1. Wake up Cozmo by placing it on the charging platform
2. Make Cozmo display it's Wi-Fi PSK by rising and lowering its lift
3. Scan for Cozmo's Wi-Fi SSID (depends on the OS)
4. Connect using Cozmo's Wi-Fi PSK (depends on the OS)

[This video](https://www.youtube.com/watch?v=-k_oiQhBa5o) summarizes the connection process.


PyCozmo vs. the Cozmo SDK
-------------------------

A Cozmo SDK application (aka "game") acts as a client to the Cozmo app (aka "engine") that runs on a mobile device.
The low-level communication happens over USB and is handled by the `cozmoclad` library.

In contrast, an application using PyCozmo basically replaces the Cozmo app and acts as the "engine". PyCozmo handles
the low-level UDP communication with Cozmo.
   
```
+------------------+                   +------------------+                   +------------------+
|     SDK app      |     Cozmo SDK     |    Cozmo app     |       Cozmo       |      Cozmo       |
|      "game"      |     cozmoclad     |     "engine"     |      protocol     |     "robot"      |
|                  | ----------------> |   Wi-Fi client   | ----------------> |     Wi-Fi AP     |
|                  |        USB        |    UDP client    |     UDP/Wi-Fi     |    UDP Server    |
+------------------+                   +------------------+                   +------------------+
```


Requirements
------------

- [Python](https://www.python.org/downloads/) 3.11 or newer
- [Pillow](https://github.com/python-pillow/Pillow) 9.1 or newer - Python image library
- [FlatBuffers](https://github.com/google/flatbuffers) 2.0 or newer - serialization library
- [dpkt](https://github.com/kbandla/dpkt) - TCP/IP packet parsing library
- [OpenCV](https://opencv.org/) 4.0.0 or newer - computer vision library


Installation
------------

Using pip:

```
pip install pycozmo

pycozmo_resources download
```

From source:

```
git clone https://github.com/zayfod/pycozmo.git
cd pycozmo
pip install .

pycozmo_resources download
```

From source, for development (requires pip 25.1 or newer):

```
git clone git@github.com:zayfod/pycozmo.git
cd pycozmo
pip install -e . --group dev

pycozmo_resources download
```

Running the tests and linters:

```
ruff check
mypy
pytest
```

 
Support
-------

Bug reports and changes should be sent via GitHub:

[https://github.com/zayfod/pycozmo](https://github.com/zayfod/pycozmo)

Vector & Friends Discord server, channel #development-cozmo:

[https://discord.com/servers/vector-and-friends-527874754342944770](https://discord.com/servers/vector-and-friends-527874754342944770)


Disclaimer
----------

This project is not affiliated with [Digital Dream Labs](https://www.digitaldreamlabs.com/) or
[Anki](https://anki.com/).
