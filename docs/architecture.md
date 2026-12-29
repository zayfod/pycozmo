
PyCozmo Architecture
====================


Overview
--------

PyCozmo is designed as a multithreaded library.

It is organized in three layers with each higher layer building on the ones below it: 
- low-level connection layer
- client or SDK layer
- application layer

Each layer provides it's own API and can be used independently.

The following diagram illustrates the library architecture.

```
                                                                             ^
                                                                             |
                    +-----------------------------------------+              |
                    |                                         |              |
                    |                  Brain                  |              |
                    |                                         |              |
                    |                                         |              |
                    +-----+--------------+--------------+-----+              |
                          ^              |              ^                    |
                          |              |              |                    |
     +-----------+  +-----+-----+        |              |                    |  Application
     |           |  |           |        |              |                    |  Layer
     | Heartbeat |  |  Reaction |        |              |                    |
     |  Thread   |  |   Thread  |        |              |                    |
     |           |  |           |        |              |                    |
     +-----+-----+  +-----+-----+        |              |                    |
           |              ^              |  Commands    |  Events            |
           |              |              |              |                    |
           |             +-+             |              |                    |
           |             |-|  Event      |              |                    |
           |             |-|  Queue      |              |                    |
           |             +-+             |              |                    |
           |              ^              |              |                    |
           |              |              |              |                    v
           +------------->+  Reactions   |              |
                          |              v              |                    ^
                    +-----+--------------+--------------+-----+              |
                    |                                         |              |
                    |                  Client                 |              |
                    |                                         |              |
                    |                                         |              |
                    +-----+--------------+--------------+-----+              |
                          |              |              ^                    |  SDK
                          v              |              |                    |  Layer
                         +-+             |              |                    |
              Animation  |-|             |  Commands    |  Events            |
                Queue    |-|             |              |                    |
                         +-+             |              |                    |
                          |              |              |                    |
                          v              v              |                    |
+-----------+       +-----+-----+  +-----+--------------+-----+              |
|           |       |           |  |                          |              |
|   Face    |       | Animation |  |        Connection        |              v
| Generator +------>+  Thread   |  |          Thread          |
|           |       |           |  |                          |              ^
+-----------+       +-----+-----+  +-----+--------------+-----+              |
                          |              |              ^                    |
                          +------------->+              |                    |
                                         |              |                    |
                                         v              |                    |
                                        +-+            +-+                   |
                              Outgoing  |-|            |-|  Incoming         |
                               Message  |-|            |-|   Message         |
                                Queue   +-+            +-+    Queue          |
                                         |              ^                    |
                                         v              |                    |  Connection
                                   +-----+-----+  +-----+-----+              |  Layer
                                   |           |  |           |              |
                                   |   Send    |  |  Receive  |              |
                                   |  Thread   |  |  Thread   |              |
                                   |           |  |           |              |
                                   +---------+-+  +--+--------+              |
                                             |       ^                       |
                                             |       |                       |
                                             |       |                       |
                                             v       |                       |
                                           +-+-------+-+                     |
                                           |           |                     |
                                           |    UDP    |                     |
                                           |   Socket  |                     |
                                           |           |                     |
                                           +-----------+                     |
                                                                             v
```

Connection Layer
----------------

The connection layer implements the Cozmo communication protocol.

The receive thread reads Cozmo protocol frames, encapsulated in UDP datagrams, from the UDP socket. It maintains
a receive window for incoming packets and sends a stream of incoming packets in the correct order over the incoming
message queue to the connection thread.

The send thread reads a stream of outgoing packets from the outgoing message queue, builds Cozmo protocol frames
and sends them over the UDP socket. It maintains a send window and resends packets that are not acknowledged in time.

The connection thread reads a stream of incoming packets from the incoming message queue and dispatches them to
registered handler functions. An exception in a handler is logged, and the other handlers still receive the packet or
event. It sends ping packets on a regular basis to maintain connection with the robot.


Client Layer (SDK)
------------------

The client layer provides access to robot on-board functions.

It allows sending commands and registering handler function for incoming packets and events.

It performs:
- camera image reconstruction
- display image encoding
- audio encoding
- animation and audio playback
- procedural face generation 

The animation controller synchronizes animations, audio playback, and image display. It works as a separate thread
that aims to send images and audio to the robot at 30 frames per second. All on-board function of the robot are
synchronized to this framerate, including images, audio playback, backpack and cube LED animations.


Application Layer
-----------------

The application layer implements high-level off-board functions:
- reactions and behaviors
- personality engine
- computer vision (CV) camera image processing

Events from the client layer are converted to reactions. The reaction thread reads events from its incoming event
queue and handles them appropriately. Reactions normally trigger behaviors.

Reactions to being handled come from robot state readings (`handling.py`). An orientation counts once it has held for
0.5 s, as readings flicker while the robot is laid down. Shaking is detected from how far the accelerometer magnitude
strays from gravity, and orientation readings are ignored while the robot is shaken. The robot reports that it is
picked up while it lies on its back, a side or its face, so these reactions override ReactToPickup.

Camera images are processed in the vision thread of the client (`vision.py`), which dispatches what it detects, e.g.
motion, as events. The brain reacts to these events and configures vision from `vision_config.json`.

The reaction thread also drives the personality engine and timers for activities and behaviors, once per second.

Needs (`needs.py`) are Cozmo's repair, energy and play levels, which activities and behaviors use. In the Cozmo app
they drop over time and are restored by repairing, feeding and playing. PyCozmo keeps them full by default, since
those ways to restore them are not available: programs can set them through `Brain.needs`, apply needs actions, e.g.
"Feed", and turn decay on.

When no reaction runs, the Freeplay activity chooses the next behavior. It runs one sub-activity at a time, e.g.
Hiking or NothingToDo, the first in priority order that is not cooling down and has a behavior that can run. Each
activity's behavior chooser picks the highest-scoring behavior that can run. Activities and behavior classes that are
not implemented yet are skipped, so Cozmo does more as they are added.

Behaviors call `done()` when they complete. The reaction thread then deactivates them, and it is the only thread that
activates and deactivates behaviors. `ThreadedBehavior` runs a behavior's `run()` method in a thread, with `play()` to
play an animation and wait for it.

Behaviors and activities can also be made in code, without Cozmo's resources: a `Behavior` subclass, and a
`BehaviorsActivity` with a `BehaviorChooser` that behaviors are added to. See `examples/behavior.py` and
`examples/activity.py`. A brain can run such an activity instead of Freeplay, with its own reactions:
`Brain(cli, activity=..., reactions={"RobotPickedUp": ...})`. It then loads nothing from Cozmo's resources.
