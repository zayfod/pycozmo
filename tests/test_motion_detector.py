import pytest
from PIL import Image, ImageDraw

from pycozmo.motion_detector import MotionDetector

from tests.images import make_image


class TestMotionDetector:

    def test_first_image_sets_reference(self) -> None:
        detector = MotionDetector()
        assert detector.detect(make_image()) == (None, [])

    @pytest.mark.parametrize("min_area", [0.0, 0.005])
    def test_no_motion(self, min_area: float) -> None:
        detector = MotionDetector(min_area=min_area)
        detector.detect(make_image())
        motion, peripheral = detector.detect(make_image())
        assert motion is None
        assert peripheral == []

    def test_zero_minimum_area_reports_small_motion(self) -> None:
        detector = MotionDetector(min_area=0.0)
        detector.detect(make_image())
        motion, _ = detector.detect(make_image(square=(140, 100), size=16))
        assert motion is not None
        assert 0.0 < motion.area < 0.005

    def test_exposure_change_is_not_motion(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image(brightness=80))
        motion, _ = detector.detect(make_image(brightness=120))
        assert motion is None

    def test_motion(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        motion, _ = detector.detect(make_image(square=(140, 100)))
        assert motion is not None
        assert motion.centroid[0] == pytest.approx(160, abs=4)
        assert motion.centroid[1] == pytest.approx(120, abs=4)
        assert motion.box == (140, 100, 180, 140)
        assert motion.area == pytest.approx(40 * 40 / (320 * 240), abs=0.005)

    def test_reset(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        detector.reset()
        assert detector.detect(make_image(square=(140, 100))) == (None, [])

    def test_peripheral_motion_builds_up(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        results = []
        # A small square that moves up and down at the left edge.
        for i in range(10):
            _, peripheral = detector.detect(make_image(square=(16, 100 + (i % 2) * 48), size=16))
            results.append(peripheral)
        reported = [i for i, p in enumerate(results) if p]
        assert reported
        # Not reported on the first change: the value has to build up to max_value.
        assert reported[0] > 0
        p = results[reported[0]][0]
        assert p.region == "left"
        assert p.centroid[0] < 320 * 0.3

    def test_image_resize_clears_peripheral_history(self) -> None:
        detector = MotionDetector(scale=1, min_neighbors=0, decrease_factor=0, increase_factor=1, max_value=1.5)
        detector.detect(Image.new("L", (4, 4)))
        old = Image.new("L", (4, 4))
        ImageDraw.Draw(old).rectangle((0, 0, 0, 3), fill=255)
        # The first size builds the left peripheral value to 1.0, below max_value.
        # Without a reset, the second size would push it above the limit and report motion.
        assert not detector.detect(old)[1]
        detector.detect(Image.new("L", (8, 8)))
        new = Image.new("L", (8, 8))
        ImageDraw.Draw(new).rectangle((0, 0, 1, 7), fill=255)
        assert not detector.detect(new)[1]

    def test_central_motion_is_not_peripheral(self) -> None:
        detector = MotionDetector()
        detector.detect(make_image())
        for i in range(10):
            _, peripheral = detector.detect(make_image(square=(140, 160 + (i % 2) * 20)))
            assert peripheral == []

    def test_from_config(self) -> None:
        detector = MotionDetector.from_config({"HorizontalSize": 0.2, "MaxValue": 5.0})
        assert detector.horizontal_size == 0.2
        assert detector.max_value == 5.0
        assert detector.vertical_size == 0.4
