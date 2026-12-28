#!/usr/bin/env python

import time

import pycozmo


def on_object_accel(conn: pycozmo.conn.Connection, pkt: pycozmo.protocol_encoder.ObjectAccel) -> None:
    print("x={:7.3f} y={:7.3f} z={:7.3f}".format(pkt.accel_x, pkt.accel_y, pkt.accel_z))


with pycozmo.connect() as cli:

    print("Waiting for cube...")
    cube_factory_id = None
    while not cube_factory_id:
        for factory_id, obj in dict(cli.available_objects).items():
            if obj.object_type == pycozmo.protocol_encoder.ObjectType.Block_LIGHTCUBE1:
                cube_factory_id = factory_id
        time.sleep(0.1)

    print("Connecting to cube...")
    cli.conn.send(pycozmo.protocol_encoder.ObjectConnect(factory_id=cube_factory_id, object_id=0))
    cli.conn.wait_for(pycozmo.protocol_encoder.ObjectConnectionState)
    cube_id = list(cli.connected_objects.keys())[0]

    cli.add_handler(pycozmo.protocol_encoder.ObjectAccel, on_object_accel)
    cli.conn.send(pycozmo.protocol_encoder.StreamObjectAccel(object_id=cube_id, enable=True))

    print("Move the cube to see its readings. Press Ctrl+C to stop.")
    while True:
        time.sleep(0.1)
