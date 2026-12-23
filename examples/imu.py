#!/usr/bin/env python

import time

import pycozmo


def on_robot_state(cli: pycozmo.Client) -> None:
    """Print the latest IMU and pose readings after each robot state update."""
    print(
        "accel=({:7.1f}, {:7.1f}, {:7.1f}) mm/s²  "
        "gyro=({:7.3f}, {:7.3f}, {:7.3f}) rad/s  "
        "pose=({:7.1f}, {:7.1f}, {:7.1f}) mm, "
        "yaw={:6.3f} rad, pitch={:6.3f} rad, orientation={}".format(
            cli.accel.x,
            cli.accel.y,
            cli.accel.z,
            cli.gyro.x,
            cli.gyro.y,
            cli.gyro.z,
            cli.pose.position.x,
            cli.pose.position.y,
            cli.pose.position.z,
            cli.pose.rotation.angle_z.radians,
            cli.pose_pitch.radians,
            cli.robot_orientation.name,
        )
    )
    # The IMU is in Cozmo's head, so accelerometer x and z tilt with the head.


with pycozmo.connect(enable_animations=False) as cli:
    cli.add_handler(pycozmo.event.EvtRobotStateUpdated, on_robot_state)

    while True:
        time.sleep(0.1)
