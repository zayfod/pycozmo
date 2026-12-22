
import struct
import unittest

import numpy as np

from pycozmo.audiokinetic import exception, wem


class TestWem(unittest.TestCase):

    def test_load(self) -> None:
        w = wem.load(make_wem(wem.FORMAT_IMA, 1, 0x24, 4, b"\x01\x02"))
        self.assertEqual(w.format_tag, wem.FORMAT_IMA)
        self.assertEqual(w.channels, 1)
        self.assertEqual(w.sample_rate, 48000)
        self.assertEqual(w.block_align, 0x24)
        self.assertEqual(w.data, b"\x01\x02")

    def test_invalid(self) -> None:
        for data in (b"", b"RIFF\x04\0\0\0WAVX", make_wem(wem.FORMAT_IMA, 1, 0x24, 4, b"")[:20]):
            with self.assertRaises(exception.AudioKineticFormatError):
                wem.load(data)

    def test_unsupported_format(self) -> None:
        w = wem.load(make_wem(0x0001, 1, 2, 16, b"\0" * 16))
        with self.assertRaises(exception.AudioKineticFormatError):
            w.decode()

    def test_ima(self) -> None:
        # Index 0, step size 7: code 7 adds (15 * 7) >> 3 = 13 and moves to index 8, step size 16.
        # Code 15 subtracts (15 * 16) >> 3 = 30 and moves to index 16, step size 34.
        # Code 0 adds (1 * 34) >> 3 = 4.
        w = wem.load(make_wem(wem.FORMAT_IMA, 1, 0x24, 4, ima_block(1000, 0, [7, 15, 0])))
        samples = w.decode()
        self.assertEqual(samples.shape, (64, 1))
        self.assertEqual(samples.dtype, np.int16)
        self.assertEqual(samples[:4, 0].tolist(), [1000, 1013, 983, 987])

    def test_ima_clamps(self) -> None:
        w = wem.load(make_wem(wem.FORMAT_IMA, 1, 0x24, 4, ima_block(32760, 88, [7])))
        self.assertEqual(w.decode()[1, 0], 32767)

    def test_ima_stereo_blocks(self) -> None:
        data = ima_block(100, 0, []) + ima_block(-100, 0, []) + ima_block(200, 0, []) + ima_block(-200, 0, [])
        samples = wem.load(make_wem(wem.FORMAT_IMA, 2, 0x48, 4, data)).decode()
        self.assertEqual(samples.shape, (128, 2))
        self.assertEqual(samples[0].tolist(), [100, -100])
        self.assertEqual(samples[64].tolist(), [200, -200])


def make_wem(format_tag: int, channels: int, block_align: int, bits_per_sample: int, data: bytes) -> bytes:
    fmt = struct.pack("<HHIIHHHH", format_tag, channels, 48000, 0, block_align, bits_per_sample, 2, 0)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"JUNK\x04\0\0\0\0\0\0\0" + \
        b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


def ima_block(sample: int, index: int, nibbles: list[int]) -> bytes:
    nibbles = nibbles + [0] * (64 - len(nibbles))
    payload = bytes(lo | (hi << 4) for lo, hi in zip(nibbles[0::2], nibbles[1::2]))
    return struct.pack("<hbB", sample, index, 0) + payload
