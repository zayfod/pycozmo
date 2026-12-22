import pytest

from pycozmo.camera import CameraConfig


# Camera calibration record, read from a robot's NV storage.
CALIBRATION = bytes.fromhex(
    "6a719043de8490438e882c43b3c5eb4200000000f00040019bd6dcbcc390e53e7ee2ad3932b4aa3ae65bf0bf"
    "000000000000008000000000")


class TestCameraConfig:

    def test_from_calibration(self) -> None:
        config = CameraConfig.from_calibration(CALIBRATION)
        assert config.focal_length.x == pytest.approx(288.886, abs=5e-4)
        assert config.focal_length.y == pytest.approx(289.038, abs=5e-4)
        assert config.center.x == pytest.approx(172.533, abs=5e-4)
        assert config.center.y == pytest.approx(117.886, abs=5e-4)
        assert config.skew == 0.0
        assert (config.width, config.height) == (320, 240)

    def test_invalid_length(self) -> None:
        with pytest.raises(ValueError):
            CameraConfig.from_calibration(CALIBRATION[:-1])

    def test_matrices(self) -> None:
        config = CameraConfig.from_calibration(CALIBRATION)
        m = config.get_camera_matrix()
        assert m.shape == (3, 3)
        assert m[0, 2] == pytest.approx(172.533, abs=5e-4)
