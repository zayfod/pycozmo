#!/usr/bin/env python
"""

Camera motion detection example. Cozmo's eyes look toward motion in front of its camera.

"""

import threading
import time

import numpy as np
from PIL import Image

import pycozmo


# Largest face offset, in procedural face units, for motion at the edges of the camera image.
MAX_OFFSET_X = 55.0
MAX_OFFSET_Y = 45.0
# Seconds without motion before the eyes return to the center.
LOOK_TIME = 2.0
# Screen update rate.
FRAME_RATE = 15


class MotionFace:
    """ Moves Cozmo's eyes toward detected motion. """

    def __init__(self, cli: pycozmo.Client) -> None:
        self.cli = cli
        self.lock = threading.Lock()
        self.target = (0.0, 0.0)
        self.last_motion_time = 0.0

    def look_at(self, x: float, y: float) -> None:
        """ Look toward a point of the camera image. """
        # The camera image is seen from Cozmo's point of view, the screen from the opposite side.
        offset_x = (160.0 - x) / 160.0 * MAX_OFFSET_X
        offset_y = (y - 120.0) / 120.0 * MAX_OFFSET_Y
        with self.lock:
            self.target = (offset_x, offset_y)
            self.last_motion_time = time.monotonic()

    def on_motion(self, cli: pycozmo.Client, motion: pycozmo.motion_detector.Motion) -> None:
        print("Motion: {:.1%} of the image at ({:.0f}, {:.0f}).".format(
            motion.area, motion.centroid[0], motion.centroid[1]))
        self.look_at(*motion.centroid)

    def on_peripheral_motion(self, cli: pycozmo.Client, motion: pycozmo.motion_detector.PeripheralMotion) -> None:
        print("Peripheral motion at the {} edge at ({:.0f}, {:.0f}).".format(
            motion.region, motion.centroid[0], motion.centroid[1]))

    def run(self) -> None:
        """ Update the screen until interrupted. """
        face = pycozmo.procedural_face.ProceduralFace()
        x, y = 0.0, 0.0
        shown = None
        while True:
            with self.lock:
                if time.monotonic() - self.last_motion_time > LOOK_TIME:
                    self.target = (0.0, 0.0)
                target_x, target_y = self.target
            # Move the eyes part of the way to the target in each frame.
            x += (target_x - x) * 0.4
            y += (target_y - y) * 0.4
            position = (round(x), round(y))
            if position != shown:
                face.center_x, face.center_y = position
                # The screen is 128x32, so take every other line of the 128x64 face.
                im = Image.fromarray(np.array(face.render())[::2])
                self.cli.display_image(im)
                shown = position
            time.sleep(1.0 / FRAME_RATE)


def main() -> None:
    with pycozmo.connect(enable_procedural_face=False) as cli:

        # Raise the head.
        angle = (pycozmo.robot.MAX_HEAD_ANGLE.radians - pycozmo.robot.MIN_HEAD_ANGLE.radians) / 2.0
        cli.set_head_angle(angle)

        motion_face = MotionFace(cli)
        cli.add_handler(pycozmo.event.EvtMotionDetected, motion_face.on_motion)
        cli.add_handler(pycozmo.event.EvtPeripheralMotion, motion_face.on_peripheral_motion)
        cli.vision.enable_motion_detection()
        cli.enable_camera(enable=True, color=False)

        try:
            motion_face.run()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
