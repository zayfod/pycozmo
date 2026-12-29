Revision History
================

Unreleased
----------

- Added an example that streams a light cube's accelerometer readings (thanks to @leeven6539).
- Fixed retrying a resource download after incomplete extraction (thanks to @leeven6539).
- Fixed off-line animation rendering when the temporary directory contains an apostrophe (thanks to @leeven6539).

v0.11.0 (Dec 28, 2026)
----------------------

### Animations, faces and sound

- Animations play with their sound. Client.load_anims() loads Cozmo's soundbanks, and Client.play_anim() mixes
    the clip's sounds and sends them with its frames. Added audio.encode_pcm() and util.get_cozmo_sound_dir().
- Added animation sound: audiokinetic.resolver.EventResolver resolves the WWise events of animation audio keyframes to
    WEM files, and anim_audio.AnimAudioMixer mixes a clip's sounds into one track at the robot's sample rate.
    SoundBankReader now reads containers and parent IDs (thanks to @MarkDrei).
- Added off-line animation rendering: pycozmo.anim_renderer turns animation clips into per-frame display,
    head, lift and backpack light states, and pycozmo_render renders them to MP4 or GIF without a robot
    (thanks to @MarkDrei).
- Fixed animations playing slower than intended. An empty frame was added after every keyframe. Keyframes are now
    sent in the frame that contains their trigger time (thanks to @MarkDrei and Gaétan / @gaetsiffert).
- Fixed animations failing with a ValueError after 255 animations, because the animation ID was not wrapped to one
    byte (thanks to Sebastien Savrimoutou / @ssavrim and Gaétan / @gaetsiffert).
- Fixed animation backpack lights staying off. AnimLight components are fractions of the full intensity, from 0.0
    to 1.0, as in Cozmo's animation files; AnimLight.rgb() converts them to 0-255. Lights are no longer turned off
    between consecutive keyframes, which made them flicker.
- Backpack light keyframes created without colors no longer share their default AnimLight objects.
- Fixed off-line animation previews ending before the final face sprite (thanks to @leeven6539).
- Fixed ImageDecoder shifting parts of some images by a column, when a blank column follows a drawn one.
- Made the encoding of display images about 10 times faster. Animations start sooner when first played.
- Loading animation groups, and so starting the brain, is about 1 s faster. Resource files are indexed once instead of
    being searched for each group.

### Camera and vision

- Added camera motion detection: Client.vision.enable_motion_detection() reports EvtMotionDetected and
    EvtPeripheralMotion events. The brain enables it as configured in the Cozmo app's vision_config.json. See
    examples/motion.py .
- Client.camera_config now includes the camera skew and the image size from the robot's camera calibration. Added
    CameraConfig.from_calibration().
- Made the conversion of camera images to JPEG about 60 times faster.

### Brain and behaviors

- The brain turns toward motion at the edges of the camera image and pounces on motion with the new
    PounceOnMotion behavior.
- The brain enables stopping at cliffs and drives off the charger at start, with the DriveOffCharger behavior. Added
    Client.enable_stop_on_cliff().
- Added the ReactToPickup and ReactToOnCharger behaviors. The robot reacts while it is held, less and less often,
    and goes to sleep on the charger. Behaviors can disable reaction triggers while they run, with
    Behavior.disabled_reaction_triggers.
- Moved behaviors to the pycozmo.behavior package, with a module for each behavior class.
- The brain uses one thread instead of two. Emotions are updated once per second instead of 30 times.

### Client API and events

- Fixed Client.robot_orientation taking a turn of more than 23 degrees for lying on a side. The orientation now
    comes from the direction of gravity, measured by the accelerometer in the head. Added robot.get_orientation()
    and robot.get_body_accel().
- Fixed Client.lift_position. RobotState reports the lift arm angle in radians, not the lift height, so its
    lift_height_mm field is renamed to lift_angle_rad (thanks to Sebastien Savrimoutou / @ssavrim).
- Fixed changes of the IS_ANIMATING_IDLE status flag triggering EvtRobotAnimatingChange instead of
    EvtRobotAnimatingIdleChange.
- Fixed Dispatcher.wait_for() leaving its handler registered after a timeout (thanks to @leeven6539).
- Added Client.cliff_data_raw and Client.calibrate_motors().
- The Client.drive_wheels() acceleration arguments no longer accept None, which failed with a TypeError.

### Connection and protocol

- Fixed the connection send thread using a whole CPU core while the send window is full, e.g. when Wi-Fi stalls, and
    after disconnecting. The connection thread wakes up less often when idle.
- Errors in the connection send thread are now logged instead of ignored (thanks to Arthur / @RetroAndDev).
- BinaryReader.seek_set() and seek_cur() now raise ValueError for invalid offsets, instead of moving past the end
    of the buffer. Frames with a packet length past the end of the frame are rejected.
- Malformed frames, animation clips and SoundBanks now raise ValueError or AudioKineticFormatError instead of failing
    an assert, which python -O skips.
- Renamed the EnableAnimationState command to InitAnimController, after its name in the Cozmo app.
- Added descriptions to the protocol declaration. They appear as docstrings and comments in the protocol encoder.

### Resources

- Fixed the JSON resource loader treating // inside quoted strings as a comment (thanks to @leeven6539).
- Read and write JSON files and ffmpeg concat lists as UTF-8 independently of the platform locale
    (thanks to @leeven6539).

### Other

- Added type hints to all code, including the generated protocol encoder, and enabled mypy strict mode.
- Enabled stricter mypy checks, e.g. for missing generic type arguments, implicit re-exports and unreachable
    code, and fixed their findings.
- Included the inline type hints in type checking of projects that install PyCozmo (thanks to @leeven6539).
- Added docstrings to all public classes, methods and functions, and the vorbis and json_loader modules to the API
    documentation.
- Added accelerometer and gyroscope readings to the IMU example (thanks to @leeven6539).
- Converted the tests from unittest to pytest style and moved them to a top-level tests directory, so that they
    are no longer installed with the package.
- Replaced flake8 with ruff for linting.

v0.10.0 (Dec 21, 2026)
----------------------

### Connection and protocol

- Fixed the robot dropping the connection, e.g. while playing animations. Lost packets were not resent while the robot
    kept sending frames, and pings were held back while the send window was full.
- Fixed the sequence number in the header of frames when a batch of packets is split across frames.
- Added the MotorAutoEnabled message, sent when the robot disables or re-enables the head or lift motor, and the
    EvtHeadMotorEnabledChange and EvtLiftMotorEnabledChange events (thanks to kellentow).
- The last ObjectConnect argument is now object_id, the connection slot 0-3. It was a connect flag before.
- Renamed TurnInPlaceAtSpeed to DriveArc with speed, accel and radius_mm fields, and AnimBody.unknown to radius_mm.
- Robot debug messages with arguments that don't match their format are now logged instead of raising an
    exception.

### Client API and events

- Added Client.drive_straight(), drive_arc(), turn_in_place(), turn_in_place_at_speed() and Client.robot_on_charger
    and robot_charging (thanks to Reakain / reakain)
- Fixed images displayed with Client.display_image() being replaced by procedural face on the next frame, which
    made the duration parameter ineffective (thanks to Aitor Miguel Blanco / gimait)
- Fixed Client.last_image_timestamp always being 0 (thanks to Antoine Debor / ADebor)
- Fixed event handlers not being removed when Dispatcher.del_handler() is given the handler function.
- Fixed event handlers being skipped when they follow a one-shot handler, e.g. one registered by wait_for().
- Renamed BodyColor.DEV to BodyColor.WHITE_v17. Body color 5 is used by Cozmo HW v1.7.
- Fixed the default name of unnamed lights.Color objects.

### Animations and faces

- Fixed animation body motion turning in place and along arcs.
- Fixed animation head and lift moves longer than 255 ms. AnimHead and AnimLift have a 16-bit duration and no
    variability field.
- Fixed animation TurnToRecordedHeading keyframes being sent without their offset and motion parameters.
- Fixed the end of animations cutting short motions that start at the last keyframe.
- Queued animation frames and audio are now kept while animations are disabled, instead of being dropped.
- Fixed animation controller status change handlers failing on every animation status change, which aborted
    processing of the rest of the robot state update.
- Fixed procedural face rendering failing for lids with negative bend and for eyes with large corner radii, e.g. in
    the stock animations anim_bored_01 and anim_bored_02.
- Fixed gap in procedural face eyes with large inner corner radii.
- Fixed AnimLiftHeight.from_dict() failing when the height variability is not specified.
- Animation group members with null head angle limits no longer fail to load.
- Fixed the maximum number of random completions of activity objectives and StrictPriority behavior choosers failing
    before a reset.

### Audio

- Fixed audio encoding, which is not u-law, and playback speed. WAVE files are resampled to the 22320 Hz audio rate
    and stereo channels are mixed. audio.u_law_encoding() is replaced by audio.encode_sample().
- Added WWise IMA ADPCM decoding of WEM files, a first step towards animation sounds.
- Added WWise Vorbis decoding of WEM files. soundfile is a new dependency.
- Malformed SoundbanksInfo.xml files now raise AudioKineticFormatError.

### Tools

- The tools are now in the pycozmo.tools package and are installed as commands without the .py extension, e.g.
    "pycozmo_resources download" instead of "pycozmo_resources.py download". pycozmo_anim is now installed too.
- pycozmo_dump and pycozmo_replay now support --help instead of treating it as a file or interface name.
- The protocol generator is now run with "python -m pycozmo.tools.protocol_generator" from any directory.
- pycozmo_resources.py no longer disables TLS certificate verification for downloads.

### Other

- Renamed the pycozmo.object module to pycozmo.objects, so that it doesn't shadow the built-in object.
- Removed unused code: Client._latest_image, Connection.send_last, AnimationController.num_frames_played,
    SoundBankReader._read_uint8(), Pose._create_from_clad() and Pose._create_default().
- Pillow 9.1 or newer is now required.
- Fixed all mypy findings and made mypy checks required in CI. Modernized type hints for Python 3.11+.

v0.9.0 (Nov 15, 2026)
---------------------
- Dropped support for Python 3.6 - 3.10 and added support for Python 3.11 - 3.15.
- Replaced setup.py and requirements files with pyproject.toml.
- Replaced the standard library chunk module, removed in Python 3.13, with a built-in implementation
    (thanks to Hossam Khader / hossamkhader)
- Updated FlatBuffers usage to the 2.x API. FlatBuffers 2.0 or newer is now required.
    (thanks to Hossam Khader / hossamkhader)
- Updated flake8 and mypy configuration and fixed lint findings.
- Switched documentation to the MyST Markdown parser and added Read the Docs configuration.
- Added OpenCV as a dependency.
- Reading of saved cube IDs from robot NV storage. Exposed as Client.saved_objects .
- Reading of camera calibration from robot NV storage. Exposed as Client.camera_config, with a camera matrix
    suitable for use with OpenCV.
- Emotion type value updates and emotion events, applied by the brain on reaction triggers.

v0.8.0 (Nov 12, 2020)
---------------------
- New animation controller that synchronizes animations, audio playback, and image displaying.
- Procedural face generation to bring the roboto to life.
- Loading of Cozmo resource files - activities, behaviors, emotions, light animations
    (thanks to Aitor Miguel Blanco / gimait)
- pycozmo.audiokinetic module for working with Audiokinetic WWise SoundBank files.
- New tool for managing Cozmo resources - pycozmo_resources.py .
- Initial Cozmo application with rudimentary reactions and behaviors - pycozmo_app.py .
- Cozmo protocol client robustness improvements.
- CLAD encoding optimizations.
- Cliff detection and procedural face rendering improvements (thanks to Aitor Miguel Blanco / gimait)
- Replaced pycozmo.run_program() with pycozmo.connect() context manager. 
- Renamed the NextFrame packet to OutputSilence to better describe its function.
- Dropped support for Python 3.5 and added support for Python 3.9.
- Bug fixes and documentation improvements.

v0.7.0 (Sep 26, 2020)
---------------------
- Full robot audio support and a new AudioManager class (thanks to Aitor Miguel Blanco / gimait).  
- Cozmo protocol client robustness improvements (thanks to Aitor Miguel Blanco / gimait):
    - frame retransmission
    - transmission of multiple packets in a single frame
- Procedural face rendering improvements (thanks to Catherine Chambers / ca2-chambers).
- Added support for robot firmware debug message decoding.
- Added a new video.py example.
- Added a tool for over-the-air firmware updates - pycozmo_update.py (thanks to Einfari).
- Added hardware version description.
- Bug fixes and documentation improvements.

v0.6.0 (Jan 2, 2020)
--------------------
- Improved localization - SetOrigin and SyncTime commands and pose (position and orientation) interpretation.
- Added new path tracking commands (AppendPath*, ExecutePath, etc.) and examples (path.py, go_to_pose.py). 
- Added support for drawing procedural faces (thanks to Pedro Tiago Pereira / ppedro74).
- Added support for reading and writing animations in FlatBuffers (.bin) and JSON format.
- Added a new tool for examining and manipulating animation files - pycozmo_anim.py .
- Added commands for working with cube/object accelerometers - StreamObjectAccel, ObjectAccel.
- Improved function description. 
- Bug fixes and documentation improvements.

v0.5.0 (Oct 12, 2019)
---------------------
- Added initial client API.
- Separated low-level Cozmo connection handling into a new ClientConnection class.
- Improved the ImageDecoder class and added a new ImageEncoder class for handling Cozmo protocol image encoding.
- Added new examples for displaying images from files and drawing on Cozmo's OLED display.
- New protocol commands: EnableBodyACC, EnableAnimationState, AnimHead, AnimLift, AnimBackpackLights, AnimBody,
    StartAnimation, EndAnimation, AnimationStarted, AnimationEnded, DebugData.
- Initial support for Cozmo animations in FlatBuffer .bin files.
- Improved filtering through packet groups for pycozmo_dump.py and pycozmo_replay.py .
- Added type hints in the protocol generator.
- Bug fixes and documentation improvements.

v0.4.0 (Sep 13, 2019)
---------------------
- New commands: Enable, TurnInPlace, DriveStraight, ButtonPressed, HardwareInfo, BodyInfo, EnableColorImages,
    EnableStopOnCliff, NvStorageOp, NvStorageOpResult, FirmwareUpdate, FirmwareUpdateResult.
- New events: AnimationState, ObjectAvailable, ImageIMUData.
- New examples: cube_lights.py, charger_lights.py, cube_light_animation.py.
- Improved handling of 0x04 frames
- Added support for Int8, Int32, and enumeration packet fields.
- Improved robot state access.
- Added object availability and animation state access.
- Added initial pycozmo_replay.py tool for replaying PCAP files to Cozmo.
- Added OLED display initial image encoder code. 
- Added initial function description.

v0.3.0 (Sep 1, 2019)
--------------------
- Camera control and image reconstruction commands.
- Initial robot state commands (coordinates, orientation, track speed, battery voltage).
- Cube control commands.
- Fall detection commands.
- Audio volume control command.
- Firmware signature identification commands.
- Improved logging control.
- Python 3.5 compatibility fixes (thanks to Cyke).

v0.2.0 (Aug 25, 2019)
---------------------
- Backpack light control commands and example.
- Raw display control commands and example.
- Audio output commands and example.

v0.1.0 (Aug 15, 2019)
---------------------
- Initial release.
