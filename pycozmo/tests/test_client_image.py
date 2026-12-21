
import io
import unittest

from PIL import Image

import pycozmo
from pycozmo import protocol_encoder


class TestImageTimestamp(unittest.TestCase):

    def test_timestamp_from_last_chunk(self) -> None:
        buf = io.BytesIO()
        Image.new("RGB", (320, 240)).save(buf, format="JPEG")
        jpeg = buf.getvalue()
        chunks = [jpeg[i:i + 1000] for i in range(0, len(jpeg), 1000)]
        self.assertGreater(len(chunks), 1)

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

        self.assertEqual(cli.last_image_timestamp, 12345)
