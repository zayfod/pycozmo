from PIL import Image, ImageDraw

from pycozmo.motion_detector import MotionDetector


def test_image_resize_clears_peripheral_history() -> None:
    detector = MotionDetector(scale=1, min_neighbors=0, decrease_factor=0, increase_factor=1, max_value=1.5)
    detector.detect(Image.new("L", (4, 4)))
    old = Image.new("L", (4, 4))
    ImageDraw.Draw(old).rectangle((0, 0, 0, 3), fill=255)
    assert not detector.detect(old)[1]
    detector.detect(Image.new("L", (8, 8)))
    new = Image.new("L", (8, 8))
    ImageDraw.Draw(new).rectangle((0, 0, 1, 7), fill=255)
    assert not detector.detect(new)[1]
