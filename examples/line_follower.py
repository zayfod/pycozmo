#!/usr/bin/env python
"""
Follow a strip of black tape on a light floor for up to 60 seconds.
Start off the charger, facing along the line, in a clear area away from edges.
"""

from collections import deque
import time

import cv2
import numpy as np
from PIL import Image

import pycozmo


frames: deque[tuple[float, Image.Image]] = deque(maxlen=1)


def on_image(cli: pycozmo.Client, image: Image.Image) -> None:
    frames.append((time.monotonic(), image))


def line_offset(image: Image.Image) -> float | None:
    """ Return the line center from -1 (left) to 1 (right), or None when there is no clear line. """
    gray = np.asarray(image.convert("L"))
    height, width = gray.shape
    # Ignore dark lens edges: use columns 60 to 260 on Cozmo's 320-pixel image.
    strip = gray[height * 2 // 3:height * 3 // 4, width * 3 // 16:width * 13 // 16]
    _, mask = cv2.threshold(strip, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    moments = cv2.moments(mask, binaryImage=True)
    if not 0 < moments["m00"] < mask.size:
        return None
    if cv2.mean(strip, mask=cv2.bitwise_not(mask))[0] - cv2.mean(strip, mask=mask)[0] < 30:
        return None
    half_width = (strip.shape[1] - 1) / 2
    return float((moments["m10"] / moments["m00"] - half_width) / half_width)


with pycozmo.connect() as cli:
    cli.wait_for(pycozmo.event.EvtRobotStateUpdated, timeout=2.0)
    cli.enable_stop_on_cliff()
    cli.set_head_angle(pycozmo.robot.MIN_HEAD_ANGLE.radians)
    cli.add_handler(pycozmo.event.EvtNewRawCameraImage, on_image)
    cli.enable_camera()
    time.sleep(1.0)

    deadline = time.monotonic() + 60.0
    last_frame = time.monotonic()
    camera_paused = False
    last_line = time.monotonic()
    search_turn = 0.0
    try:
        while time.monotonic() < deadline:
            if cli.is_on_charger:
                print("Stopping: Cozmo is on the charger.")
                break
            if cli.is_picked_up:
                print("Stopping: Cozmo was picked up.")
                break
            if cli.is_cliff_detected:
                print("Stopping: cliff detected.")
                break

            if frames:
                last_frame, image = frames.pop()
                if time.monotonic() - last_frame <= 0.3:
                    if camera_paused:
                        print("Camera images resumed.")
                    camera_paused = False
                    offset = line_offset(image)
                    if offset is not None:
                        last_line = last_frame
                        # Small offsets are unreliable as the line leaves the image.
                        if abs(offset) > 0.3:
                            search_turn = 25.0 if offset > 0 else -25.0
                        speed = 40.0 * (1.0 - 0.6 * abs(offset))
                        turn = 60.0 * offset
                        cli.drive_wheels(speed + turn, speed - turn)
                    elif time.monotonic() - last_line < 3.0:
                        cli.drive_wheels(search_turn, -search_turn)
                    else:
                        print("Stopping: no line for 3 seconds.")
                        break
            if time.monotonic() - last_frame > 0.3 and not camera_paused:
                cli.stop_all_motors()
                print("Paused: no recent camera images. Waiting for the camera.")
                camera_paused = True
            time.sleep(0.02)
        else:
            print("Stopping: 60-second run complete.")
    finally:
        cli.stop_all_motors()
