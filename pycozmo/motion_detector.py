"""

Camera motion detection.

Detects motion by comparing consecutive camera images. Peripheral motion, at the left, right and top edges of the
image, builds up over several images before it is reported, following the motion detector parameters of the Cozmo app.

"""

from dataclasses import dataclass
from typing import Any, Self

import numpy as np
import numpy.typing as npt
from PIL import Image


__all__ = [
    "Motion",
    "PeripheralMotion",
    "MotionDetector",
]


@dataclass
class Motion:
    """ Motion between two camera images. """
    # Fraction of the image that changed, 0.0-1.0.
    area: float
    # Center of the changed area, in image pixels.
    centroid: tuple[float, float]
    # Bounding box of the changed area, in image pixels: left, top, right, bottom.
    box: tuple[int, int, int, int]


@dataclass
class PeripheralMotion:
    """ Motion that built up at the left, right or top edge of the image. """
    # "left", "right" or "top".
    region: str
    # Center of the motion, in image pixels.
    centroid: tuple[float, float]


class MotionDetector:
    """
    Detects motion in a series of camera images.

    Images are converted to grayscale and scaled down by scale. A pixel changes when its brightness differs by more
    than threshold (0-255) from the previous image, after both images are normalized to the same mean brightness, so
    that exposure changes are not taken as motion. Changed pixels without at least min_neighbors changed neighbors are
    ignored as noise. Motion is reported when at least min_area of the image changed. With min_area set to zero, any
    nonempty change mask triggers motion.

    The peripheral motion parameters follow the MotionDetector section of the Cozmo app's vision_config.json.
    """

    def __init__(self,
                 scale: int = 4,
                 threshold: float = 25.0,
                 min_neighbors: int = 4,
                 min_area: float = 0.005,
                 horizontal_size: float = 0.3,
                 vertical_size: float = 0.4,
                 increase_factor: float = 100.0,
                 decrease_factor: float = 1.0,
                 max_value: float = 3.0,
                 centroid_stability: float = 0.6) -> None:
        self.scale = scale
        self.threshold = threshold
        self.min_neighbors = min_neighbors
        self.min_area = min_area
        self.horizontal_size = horizontal_size
        self.vertical_size = vertical_size
        self.increase_factor = increase_factor
        self.decrease_factor = decrease_factor
        self.max_value = max_value
        self.centroid_stability = centroid_stability
        self._prev: npt.NDArray[np.float32] | None = None
        self._peripheral_values = {"left": 0.0, "right": 0.0, "top": 0.0}
        self._peripheral_centroids: dict[str, tuple[float, float] | None] = {"left": None, "right": None, "top": None}

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> Self:
        """ Create from the MotionDetector section of the Cozmo app's vision_config.json . """
        return cls(horizontal_size=float(config.get("HorizontalSize", 0.3)),
                   vertical_size=float(config.get("VerticalSize", 0.4)),
                   increase_factor=float(config.get("IncreaseFactor", 100.0)),
                   decrease_factor=float(config.get("DecreaseFactor", 1.0)),
                   max_value=float(config.get("MaxValue", 3.0)),
                   centroid_stability=float(config.get("CentroidStability", 0.6)))

    def reset(self) -> None:
        """ Forget the previous image and the peripheral motion, e.g. after the head or the robot moved. """
        self._prev = None
        for region in self._peripheral_values:
            self._peripheral_values[region] = 0.0
            self._peripheral_centroids[region] = None

    def _prepare(self, im: Image.Image) -> npt.NDArray[np.float32]:
        im = im.convert("L")
        size = (max(1, im.width // self.scale), max(1, im.height // self.scale))
        im = im.resize(size, Image.Resampling.BOX)
        a = np.asarray(im, dtype=np.float32)
        mean = float(a.mean())
        # Normalize brightness to a mean of 128, so that exposure changes do not look like motion.
        if mean > 1.0:
            a = a * (128.0 / mean)
        return a

    def _changed(self, a: npt.NDArray[np.float32], b: npt.NDArray[np.float32]) -> npt.NDArray[np.bool_]:
        changed = np.abs(a - b) > self.threshold
        # Count changed neighbors in a 3x3 window to remove isolated noise.
        padded = np.pad(changed.astype(np.uint8), 1)
        h, w = changed.shape
        neighbors = sum(padded[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)) - changed
        result: npt.NDArray[np.bool_] = changed & (neighbors >= self.min_neighbors)
        return result

    def detect(self, im: Image.Image) -> tuple[Motion | None, list[PeripheralMotion]]:
        """
        Compare an image with the previous one.

        Returns the motion in the whole image, or None, and the peripheral motion that reached its limit with this
        image. The first image after creation or reset() only sets the reference.
        """
        cur = self._prepare(im)
        prev = self._prev
        if prev is not None and prev.shape != cur.shape:
            self.reset()
            prev = None
        self._prev = cur
        if prev is None:
            return None, []

        mask = self._changed(cur, prev)
        h, w = mask.shape
        scale_x = im.width / w
        scale_y = im.height / h

        motion = None
        area = float(mask.mean())
        if area > 0 and area >= self.min_area:
            ys, xs = np.nonzero(mask)
            centroid = ((float(xs.mean()) + 0.5) * scale_x, (float(ys.mean()) + 0.5) * scale_y)
            box = (int(int(np.min(xs)) * scale_x), int(int(np.min(ys)) * scale_y),
                   int((int(np.max(xs)) + 1) * scale_x), int((int(np.max(ys)) + 1) * scale_y))
            motion = Motion(area=area, centroid=centroid, box=box)

        peripheral = self._update_peripheral(mask, scale_x, scale_y)
        return motion, peripheral

    def _update_peripheral(self, mask: npt.NDArray[np.bool_], scale_x: float,
                           scale_y: float) -> list[PeripheralMotion]:
        h, w = mask.shape
        side_w = max(1, int(w * self.horizontal_size))
        top_h = max(1, int(h * self.vertical_size))
        regions = {
            "left": (0, 0, side_w, h),
            "right": (w - side_w, 0, w, h),
            "top": (0, 0, w, top_h),
        }
        result = []
        for region, (x0, y0, x1, y1) in regions.items():
            sub = mask[y0:y1, x0:x1]
            fraction = float(sub.mean())
            value = self._peripheral_values[region] + self.increase_factor * fraction - self.decrease_factor
            value = min(max(value, 0.0), self.max_value)
            if fraction > 0.0:
                ys, xs = np.nonzero(sub)
                c = ((float(xs.mean()) + x0 + 0.5) * scale_x, (float(ys.mean()) + y0 + 0.5) * scale_y)
                prev_c = self._peripheral_centroids[region]
                if prev_c is not None:
                    # Higher stability follows the motion more slowly.
                    s = self.centroid_stability
                    c = (prev_c[0] * s + c[0] * (1.0 - s), prev_c[1] * s + c[1] * (1.0 - s))
                self._peripheral_centroids[region] = c
            if value >= self.max_value:
                centroid = self._peripheral_centroids[region]
                if centroid is not None:
                    result.append(PeripheralMotion(region=region, centroid=centroid))
                value = 0.0
                self._peripheral_centroids[region] = None
            elif value == 0.0:
                self._peripheral_centroids[region] = None
            self._peripheral_values[region] = value
        return result
