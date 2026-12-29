#!/usr/bin/env python
"""
Follow a wide strip of black tape on a light floor for 30 seconds.
Start off the charger, facing along the line, in a clear area away from edges.
"""

from collections import deque
import time

import cv2
import numpy as np
from PIL import Image

import pycozmo


frames: deque[Image.Image] = deque(maxlen=1)


def on_image(cli: pycozmo.Client, image: Image.Image) -> None:
    frames.append(image)


def wheel_speeds(image: Image.Image) -> tuple[float, float]:
    """ Steer toward the center of the dark pixels in a strip below the image center. """
    gray = np.asarray(image.convert("L"))
    height, width = gray.shape
    strip = gray[height * 2 // 3:height * 3 // 4]
    _, mask = cv2.threshold(strip, 80, 255, cv2.THRESH_BINARY_INV)
    moments = cv2.moments(mask, binaryImage=True)
    if not 0.02 < moments["m00"] / mask.size < 0.5:
        return 0.0, 0.0
    center = moments["m10"] / moments["m00"]
    turn = 40.0 * (center - width / 2) / (width / 2)
    return 40.0 + turn, 40.0 - turn


with pycozmo.connect() as cli:
    cli.wait_for(pycozmo.event.EvtRobotStateUpdated, timeout=2.0)
    cli.enable_stop_on_cliff()
    cli.set_head_angle(pycozmo.robot.MIN_HEAD_ANGLE.radians)
    cli.add_handler(pycozmo.event.EvtNewRawCameraImage, on_image)
    cli.enable_camera()
    time.sleep(1.0)

    deadline = time.monotonic() + 30.0
    last_frame = time.monotonic()
    try:
        while time.monotonic() < deadline:
            if cli.robot_on_charger or cli.robot_picked_up or cli.is_cliff_detected:
                break
            if frames:
                last_frame = time.monotonic()
                cli.drive_wheels(*wheel_speeds(frames.pop()))
            elif time.monotonic() - last_frame > 0.3:
                break
            time.sleep(0.02)
    finally:
        cli.stop_all_motors()
