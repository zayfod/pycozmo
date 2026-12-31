Object Radio
============

Cozmo's body controller ([Nordic nRF51822](https://www.nordicsemi.com/Products/Low-power-short-range-wireless/nRF51822))
talks to light cubes and charging platforms over a proprietary Nordic 2.4 GHz radio protocol, not Bluetooth LE. The
protocol calls both "objects". The body also has a separate BLE mode, which is not used for objects. Phones and BLE
scanners cannot talk to objects directly.


Commands
--------

The Wi-Fi protocol commands for objects are forwarded unchanged to the body.

| ID     | Command             | Arguments and behavior                                                               |
|--------|---------------------|--------------------------------------------------------------------------------------|
| `0x05` | `ObjectConnect`     | `factory_id`, `object_id`: connect an object to slot 0-3. Factory ID 0 disconnects. |
| `0x0a` | `SetAccessoryDiscovery` | `enable`: report announcements from objects that are not connected.              |
| `0x10` | `CubeId`            | `object_id`, `rotation_period_frames`: select the cube for the next `CubeLights`.    |
| `0x04` | `CubeLights`        | Four `LightState` structures, one per LED.                                           |
| `0x08` | `StreamObjectAccel` | `object_id`, `enable`: enable `ObjectAccel` reports.                                 |

The robot reports objects with `ObjectAvailable` (0xf3), `ObjectConnectionState` (0xd0), `ObjectPowerLevel` (0xce),
`ObjectAccel` (0xf5), `ObjectMoved` (0xb4), `ObjectStoppedMoving` (0xb5), `ObjectUpAxisChanged` (0xd7),
`ObjectTapped` (0xb6) and `ObjectTapFiltered` (0xb9).

The last byte of `ObjectConnect` is a slot index. It was previously documented as a `connect` flag, so `connect=True`
used slot 1. Use `ObjectConnect(factory_id=id, object_id=slot)` to connect and
`ObjectConnect(factory_id=0, object_id=slot)` to disconnect.


Radio
-----

| Property         | Value                                                                    |
|------------------|--------------------------------------------------------------------------|
| Mode             | Nordic proprietary, 1 Mbit/s                                             |
| Address          | 4 bytes: 3-byte base and 1-byte prefix, sent most-significant bit first |
| Whitening        | Disabled                                                                 |
| Payload length   | Fixed. 10 bytes for discovery and setup, 17 bytes when connected.        |
| CRC              | 16-bit, CCITT polynomial (0x11021), initial value 0xffff, over the address too |
| Discovery        | 2481 MHz, address 0x533ab5b7                                             |
| Connection       | 2400 + channel MHz, with the channel chosen in the 4-67 range            |

Objects announce themselves on the discovery channel with their factory ID and type (`0xff01` to `0xff03` for light
cubes 1 to 3, `0xff00` for the charging platform). When the factory ID is assigned to a slot, the robot replies with
the operating channel and then exchanges a 17-byte packet with the object in each slot, visiting every slot about
every 35 ms.

The robot sends the RGB values of the 4 LEDs in each packet. A cube replies with its accelerometer readings, tap
counter and battery level.


Light Patterns and Events
-------------------------

The robot's body, not the cube, runs light patterns. It interpolates `LightState` colors, applies the
`CubeId.rotation_period_frames` rotation and sends the resulting colors to the cube repeatedly.

The body also filters cube acceleration and detects movement, orientation changes and taps. It reports them with the
messages listed above.

Applications can subscribe to `pycozmo.EvtObjectTapped` with `Client.add_handler()`. The callback receives the client,
object ID, robot timestamp, tap count, tap time, and the negative and positive tap readings from `ObjectTapped`.

The first `ObjectMoved` report in a cube's movement fires `EvtObjectMovingStarted`. Later reports fire
`EvtObjectMoving`. Both callbacks receive the client, object ID, robot timestamp, acceleration x, y and z, and the
reported acceleration axis. `EvtObjectMovingStopped` fires on `ObjectStoppedMoving` and passes the client, object ID
and robot timestamp, even when the robot sent no earlier movement report.
