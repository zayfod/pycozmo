#!/usr/bin/env python

import time

import pycozmo


def on_robot_state(conn: pycozmo.conn.Connection, pkt: pycozmo.protocol_encoder.RobotState) -> None:
    if pkt.pose_angle_rad < -0.4:
        state = "LS"
    elif pkt.pose_angle_rad > 0.4:
        state = "RS"
    elif pkt.pose_pitch_rad < -1.0:
        state = "F"
    elif pkt.pose_pitch_rad > 1.0:
        state = "B"
    else:
        state = "-"
    print(
        "accel=({:7.3f}, {:7.3f}, {:7.3f})  gyro=({:7.3f}, {:7.3f}, {:7.3f})  "
        "pose=({:6.02f}, {:6.03f}, {})".format(
            pkt.accel_x,
            pkt.accel_y,
            pkt.accel_z,
            pkt.gyro_x,
            pkt.gyro_y,
            pkt.gyro_z,
            pkt.pose_angle_rad,
            pkt.pose_pitch_rad,
            state,
        )
    )


def main() -> None:
    with pycozmo.connect(enable_animations=False) as cli:

        cli.add_handler(pycozmo.protocol_encoder.RobotState, on_robot_state)

        while True:
            time.sleep(0.1)


if __name__ == "__main__":
    main()
