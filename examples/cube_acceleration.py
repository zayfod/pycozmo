#!/usr/bin/env python
"""Print accelerometer readings from a Cozmo light cube."""

from functools import partial
import time

import pycozmo
from pycozmo import protocol_encoder as protocol


CUBE_TYPES = {
    protocol.ObjectType.Block_LIGHTCUBE1,
    protocol.ObjectType.Block_LIGHTCUBE2,
    protocol.ObjectType.Block_LIGHTCUBE3,
}
CUBE_SLOT = 0


def wait_for_cube(cli: pycozmo.Client) -> int:
    print("Waiting for a light cube...")
    while True:
        for obj in cli.available_objects.copy().values():
            if obj.object_type in CUBE_TYPES:
                return obj.factory_id
        time.sleep(0.1)


def wait_for_connection(cli: pycozmo.Client, factory_id: int) -> int:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        for object_id, obj in cli.connected_objects.copy().items():
            if obj["factory_id"] == factory_id:
                return object_id
        time.sleep(0.1)
    raise SystemExit("Timed out connecting to the light cube.")


def on_cube_accel(object_id: int, conn: pycozmo.conn.Connection, pkt: protocol.ObjectAccel) -> None:
    if pkt.object_id == object_id:
        print(f"Cube {object_id}: x={pkt.accel_x:.3f} y={pkt.accel_y:.3f} z={pkt.accel_z:.3f}")


def stream_cube_acceleration(cli: pycozmo.Client) -> None:
    factory_id = wait_for_cube(cli)
    print(f"Connecting to cube 0x{factory_id:08x}...")
    try:
        cli.conn.send(protocol.ObjectConnect(factory_id=factory_id, object_id=CUBE_SLOT))
        object_id = wait_for_connection(cli, factory_id)
        handler = cli.add_handler(protocol.ObjectAccel, partial(on_cube_accel, object_id))
        try:
            cli.conn.send(protocol.StreamObjectAccel(object_id=object_id, enable=True))
            print("Move the cube to see its readings. Press Ctrl+C to stop.")
            while cli.connected_objects.get(object_id, {}).get("factory_id") == factory_id:
                time.sleep(0.1)
        finally:
            cli.conn.send(protocol.StreamObjectAccel(object_id=object_id, enable=False))
            cli.del_handler(protocol.ObjectAccel, handler)
    finally:
        cli.conn.send(protocol.ObjectConnect(factory_id=0, object_id=CUBE_SLOT))


if __name__ == "__main__":
    with pycozmo.connect(enable_animations=False) as client:
        stream_cube_acceleration(client)
