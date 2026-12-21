
import unittest

import numpy as np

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

    def test_large_corner_radii_render(self) -> None:
        # Corners that overlap leave no room for the rectangles between them.
        cases = {
            "inner": {"upper_inner_radius_y": 2.0, "lower_inner_radius_y": 2.0},
            "outer": {"upper_outer_radius_y": 2.0, "lower_outer_radius_y": 2.0},
            "upper": {"upper_outer_radius_x": 2.0},
            "lower": {"lower_outer_radius_x": 2.0},
            "center": {"upper_outer_radius_x": 1.4, "lower_inner_radius_x": 1.4},
        }
        for name, radii in cases.items():
            with self.subTest(name):
                face = procedural_face.ProceduralFace()
                for eye in face.eyes:
                    for attr, value in radii.items():
                        setattr(eye, attr, value)
                im = face.render()
                self.assertTrue(np.array(im).any())


class TestProceduralLid(unittest.TestCase):

    @staticmethod
    def lit_pixels(bend: float) -> int:
        face = procedural_face.ProceduralFace()
        lid = face.eyes[0].lids[0]
        lid.y = 0.3
        lid.bend = bend
        return int(np.count_nonzero(np.array(face.render())))

    def test_negative_bend_curves_lid_up(self) -> None:
        # A lid edge bending up covers less of the eye than a straight one, a lid edge bending down more.
        self.assertGreater(self.lit_pixels(-0.5), self.lit_pixels(0.0))
        self.assertLess(self.lit_pixels(0.5), self.lit_pixels(0.0))
