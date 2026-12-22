import unittest

from pycozmo.camera import CameraConfig


# Camera calibration record, read from a robot's NV storage.
CALIBRATION = bytes.fromhex(
    "6a719043de8490438e882c43b3c5eb4200000000f00040019bd6dcbcc390e53e7ee2ad3932b4aa3ae65bf0bf"
    "000000000000008000000000")


class TestCameraConfig(unittest.TestCase):

    def test_from_calibration(self) -> None:
        config = CameraConfig.from_calibration(CALIBRATION)
        self.assertAlmostEqual(config.focal_length.x, 288.886, places=3)
        self.assertAlmostEqual(config.focal_length.y, 289.038, places=3)
        self.assertAlmostEqual(config.center.x, 172.533, places=3)
        self.assertAlmostEqual(config.center.y, 117.886, places=3)
        self.assertEqual(config.skew, 0.0)
        self.assertEqual((config.width, config.height), (320, 240))

    def test_invalid_length(self) -> None:
        with self.assertRaises(ValueError):
            CameraConfig.from_calibration(CALIBRATION[:-1])

    def test_matrices(self) -> None:
        config = CameraConfig.from_calibration(CALIBRATION)
        m = config.get_camera_matrix()
        self.assertEqual(m.shape, (3, 3))
        self.assertAlmostEqual(m[0, 2], 172.533, places=3)
