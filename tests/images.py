"""

Test images.

"""

import numpy as np
from PIL import Image


def make_image(square: tuple[int, int] | None = None, brightness: int = 80, size: int = 40) -> Image.Image:
    """ 320x240 grayscale image with a textured background and an optional bright square at x, y. """
    rng = np.random.default_rng(1)
    a = np.clip(brightness + rng.normal(0, 3, (240, 320)), 0, 255)
    if square is not None:
        x, y = square
        a[y:y + size, x:x + size] = 230
    return Image.fromarray(a.astype(np.uint8), "L")
