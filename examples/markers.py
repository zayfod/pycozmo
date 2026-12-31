#!/usr/bin/env python
"""

Marker recognition example. Prints the cube and charger markers seen by Cozmo's camera.

Needs the marker library, saved by "pycozmo_resources.py download".

"""

import time

import numpy as np
from PIL import Image

import pycozmo
from pycozmo import markers


# Seconds between two recognized images: recognition takes longer than the time between two camera images.
INTERVAL = 0.5

library = markers.load_marker_library()
detector = markers.MarkerDetector(library)
last = 0.0


def on_camera_image(cli: pycozmo.Client, image: Image.Image) -> None:
    global last
    if time.monotonic() - last < INTERVAL:
        return
    last = time.monotonic()
    for marker in detector.detect(np.asarray(image.convert("L"))):
        print("{} at ({:.0f}, {:.0f}).".format(marker.name, *marker.center))


with pycozmo.connect(enable_procedural_face=False) as cli:
    cli.set_head_angle(0.0)
    cli.add_handler(pycozmo.event.EvtNewRawCameraImage, on_camera_image)
    cli.enable_camera(enable=True, color=False)
    time.sleep(30)
