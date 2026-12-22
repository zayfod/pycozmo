import unittest

import numpy as np
from PIL import Image

from pycozmo.motion_detector import MotionDetector


def make_image(square: tuple[int, int] | None = None, brightness: int = 80, size: int = 40) -> Image.Image:
    """ 320x240 grayscale image with a textured background and an optional bright square at x, y. """
    rng = np.random.default_rng(1)
    a = np.clip(brightness + rng.normal(0, 3, (240, 320)), 0, 255)
    if square is not None:
        x, y = square
        a[y:y + size, x:x + size] = 230
    return Image.fromarray(a.astype(np.uint8), "L")


class TestMotionDetector(unittest.TestCase):

    def test_first_image_sets_reference(self) -> None:
        detector = MotionDetector()
        self.assertEqual(detector.detect(make_image()), (None, []))

    def test_no_motion(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        motion, peripheral = detector.detect(make_image())
        self.assertIsNone(motion)
        self.assertEqual(peripheral, [])

    def test_exposure_change_is_not_motion(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image(brightness=80))
        motion, _ = detector.detect(make_image(brightness=120))
        self.assertIsNone(motion)

    def test_motion(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        motion, _ = detector.detect(make_image(square=(140, 100)))
        assert motion is not None
        self.assertAlmostEqual(motion.centroid[0], 160, delta=4)
        self.assertAlmostEqual(motion.centroid[1], 120, delta=4)
        self.assertEqual(motion.box, (140, 100, 180, 140))
        self.assertAlmostEqual(motion.area, 40 * 40 / (320 * 240), delta=0.005)

    def test_reset(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        detector.reset()
        self.assertEqual(detector.detect(make_image(square=(140, 100))), (None, []))

    def test_peripheral_motion_builds_up(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        results = []
        # A small square that moves up and down at the left edge.
        for i in range(10):
            _, peripheral = detector.detect(make_image(square=(16, 100 + (i % 2) * 48), size=16))
            results.append(peripheral)
        reported = [i for i, p in enumerate(results) if p]
        self.assertTrue(reported)
        # Not reported on the first change: the value has to build up to max_value.
        self.assertGreater(reported[0], 0)
        p = results[reported[0]][0]
        self.assertEqual(p.region, "left")
        self.assertLess(p.centroid[0], 320 * 0.3)

    def test_central_motion_is_not_peripheral(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        for i in range(10):
            _, peripheral = detector.detect(make_image(square=(140, 160 + (i % 2) * 20)))
            self.assertEqual(peripheral, [])

    def test_from_config(self) -> None:
        detector = MotionDetector.from_config({"HorizontalSize": 0.2, "MaxValue": 5.0})
        self.assertEqual(detector.horizontal_size, 0.2)
        self.assertEqual(detector.max_value, 5.0)
        self.assertEqual(detector.vertical_size, 0.4)
