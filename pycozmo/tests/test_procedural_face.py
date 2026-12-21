
import unittest

from pycozmo import procedural_face


class TestProceduralEye(unittest.TestCase):

    def test_center_rect_uses_inner_radius_x(self) -> None:
        face = procedural_face.ProceduralFace()
        for eye in face.eyes:
            eye.upper_inner_radius_x = 0.0
            eye.lower_inner_radius_x = 0.0
            eye.upper_inner_radius_y = 1.4
            eye.lower_inner_radius_y = 1.4
        im = face.render()
        # The middle row of each eye must be solid, without a gap next to the inner corners.
        row = [im.getpixel((x, im.height // 2)) for x in range(im.width)]
        lit = [x for x, v in enumerate(row) if v]
        left_eye = [x for x in lit if x < im.width // 2]
        right_eye = [x for x in lit if x >= im.width // 2]
        for eye_columns in (left_eye, right_eye):
            self.assertEqual(eye_columns, list(range(eye_columns[0], eye_columns[-1] + 1)))
