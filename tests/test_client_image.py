import io
import random
from unittest.mock import Mock, patch

from PIL import Image
import pytest

import pycozmo
from pycozmo import event
from pycozmo import protocol_encoder


class TestImageTimestamp:

    def test_timestamp_from_last_chunk(self) -> None:
        buf = io.BytesIO()
        Image.new("RGB", (320, 240)).save(buf, format="JPEG")
        jpeg = buf.getvalue()
        chunks = [jpeg[i:i + 1000] for i in range(0, len(jpeg), 1000)]
        assert len(chunks) > 1

        cli = pycozmo.Client()
        for chunk_id, data in enumerate(chunks):
            last = chunk_id == len(chunks) - 1
            pkt = protocol_encoder.ImageChunk(
                frame_timestamp=12345 if last else 0,
                image_id=1,
                image_encoding=protocol_encoder.ImageEncoding.JPEGColor,
                image_resolution=protocol_encoder.ImageResolution.QVGA,
                image_chunk_count=len(chunks),
                chunk_id=chunk_id,
                data=data)
            cli._on_image_chunk(cli, pkt)

        assert cli.last_image_timestamp == 12345

    @pytest.mark.parametrize("chunk_size", [400, 1150])
    def test_jpeg_larger_than_raw_pixels(self, chunk_size: int) -> None:
        buf = io.BytesIO()
        Image.frombytes("RGB", (16, 16), random.Random(0).randbytes(16 * 16 * 3)).save(buf, "JPEG", quality=95)
        jpeg = buf.getvalue()
        assert 16 * 16 * 3 < len(jpeg) <= 1150
        chunks = [jpeg[i:i + chunk_size] for i in range(0, len(jpeg), chunk_size)]
        cli = pycozmo.Client()
        on_image = Mock()
        cli.add_handler(protocol_encoder.ImageChunk, cli._on_image_chunk)
        cli.add_handler(event.EvtNewRawCameraImage, on_image)
        with cli.conn.sock:
            for chunk_id, data in enumerate(chunks):
                pkt = protocol_encoder.ImageChunk(
                    frame_timestamp=12345 if chunk_id == len(chunks) - 1 else 0,
                    image_id=1,
                    image_encoding=protocol_encoder.ImageEncoding.JPEGColor,
                    image_resolution=protocol_encoder.ImageResolution.VerificationSnapshot,
                    image_chunk_count=len(chunks),
                    chunk_id=chunk_id,
                    data=data)
                cli.conn._on_packet_received(protocol_encoder.ImageChunk.from_bytes(pkt.to_bytes()))

        on_image.assert_called_once()
        assert cli.last_image_timestamp == 12345
        with Image.open(io.BytesIO(jpeg)) as expected:
            assert on_image.call_args.args[1].tobytes() == expected.convert("RGB").tobytes()


class TestCameraExposure:

    def setup_method(self) -> None:
        self.cli = pycozmo.Client()

    @pytest.mark.parametrize(("exposure_ms", "gain"), [(1, 0.1), (67, 3.984375)])
    def test_sends_manual_settings(self, exposure_ms: int, gain: float) -> None:
        with patch.object(self.cli.conn, "send") as send:
            self.cli.set_manual_exposure(exposure_ms, gain)
        send.assert_called_once()
        pkt = send.call_args.args[0]
        assert isinstance(pkt, protocol_encoder.SetCameraParams)
        assert (pkt.exposure_ms, pkt.gain, pkt.auto_exposure_enabled) == (exposure_ms, gain, False)

    @pytest.mark.parametrize(("exposure_ms", "gain"), [(0, 1.0), (68, 1.0), (10, 0.09), (10, 4.0), (10, float("nan"))])
    def test_rejects_out_of_range_settings(self, exposure_ms: int, gain: float) -> None:
        with patch.object(self.cli.conn, "send") as send, pytest.raises(ValueError):
            self.cli.set_manual_exposure(exposure_ms, gain)
        send.assert_not_called()

    def test_can_switch_back_to_auto_without_calibration(self) -> None:
        assert self.cli.camera_config is None
        with patch.object(self.cli.conn, "send") as send:
            self.cli.set_manual_exposure(15, 1.5)
            self.cli.enable_auto_exposure()
        assert send.call_count == 2
        manual, auto = (call.args[0] for call in send.call_args_list)
        assert isinstance(manual, protocol_encoder.SetCameraParams)
        assert isinstance(auto, protocol_encoder.SetCameraParams)
        assert manual.to_bytes() == bytes.fromhex("0000c03f0f0000")
        assert auto.to_bytes() == bytes.fromhex("00000000000001")
