import io

import numpy as np
from PIL import Image
import pytest

from pycozmo.camera import CameraConfig, mini_to_jpeg_helper, minicolor_to_jpeg, minigray_to_jpeg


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


class TestMiniToJpeg:

    def test_stuffing_and_padding(self) -> None:
        header = np.arange(0x70, dtype=np.uint8)
        mini = np.array([0x00, 0x12, 0xff, 0x34, 0xff, 0xff, 0x56, 0xff, 0xff], dtype=np.uint8)
        jpeg = mini_to_jpeg_helper(mini, 320, 240, header).tobytes()
        assert jpeg[:0x5e] == header.tobytes()[:0x5e]
        assert jpeg[0x5e:0x62] == bytes([0x00, 0xf0, 0x01, 0x40])
        assert jpeg[0x62:0x70] == header.tobytes()[0x62:]
        assert jpeg[0x70:] == bytes([0x12, 0xff, 0x00, 0x34, 0xff, 0x00, 0xff, 0x00, 0x56, 0xff, 0xd9])
        # The header is not modified.
        assert header[0x5e] == 0x5e

    def test_image_size(self) -> None:
        mini = np.zeros(100, dtype=np.uint8)
        assert Image.open(io.BytesIO(minigray_to_jpeg(mini, 320, 240).tobytes())).size == (320, 240)
        assert Image.open(io.BytesIO(minicolor_to_jpeg(mini, 160, 240).tobytes())).size == (160, 240)
