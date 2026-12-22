
import io
import os
import pathlib
import struct
import tempfile
import unittest
from unittest import mock

import numpy as np
import soundfile

import pycozmo
from pycozmo.audiokinetic import exception, vorbis, wem


SOUND_DIR = pycozmo.util.get_cozmo_asset_dir() / "cozmo_resources" / "sound"


class TestBits(unittest.TestCase):

    def test_lsb_first(self) -> None:
        self.assertEqual(bits_to_bytes([(1, 1), (0, 1), (0b11, 2), (0xab, 8)]), b"\xbd\x0a")
        reader = vorbis.BitReader(b"\xbd\x0a")
        self.assertEqual([reader.read(1), reader.read(1), reader.read(2), reader.read(8)], [1, 0, 3, 0xab])
        self.assertEqual(reader.bits_read, 12)

    def test_truncated(self) -> None:
        reader = vorbis.BitReader(b"\x01")
        with self.assertRaises(exception.AudioKineticFormatError):
            reader.read(9)

    def test_quantvals(self) -> None:
        for entries in range(1, 300):
            for dimensions in range(1, 5):
                vals = vorbis.book_maptype1_quantvals(entries, dimensions)
                self.assertLessEqual(vals ** dimensions, entries)
                self.assertGreater((vals + 1) ** dimensions, entries)


class TestCodebooks(unittest.TestCase):

    @staticmethod
    def make_library(codebooks: list[bytes]) -> bytes:
        data = b"".join(codebooks)
        offsets = [0]
        for codebook in codebooks:
            offsets.append(offsets[-1] + len(codebook))
        return data + struct.pack("<{}I".format(len(offsets)), *offsets)

    def test_rebuild(self) -> None:
        # 1 dimension, 2 entries, not ordered, 1-bit codeword lengths, not sparse, lengths 1 and 2, no lookup.
        packed = bits_to_bytes([(1, 4), (2, 14), (0, 1), (1, 3), (0, 1), (0, 1), (1, 1), (0, 1), (0, 1)])
        library = vorbis.CodebookLibrary(self.make_library([packed]))
        self.assertEqual(len(library), 1)
        writer = vorbis.BitWriter()
        library.rebuild(0, writer)
        expected = bits_to_bytes([(vorbis.CODEBOOK_SYNC, 24), (1, 16), (2, 24), (0, 1), (0, 1), (0, 5), (1, 5),
                                  (0, 4)])
        self.assertEqual(writer.getvalue(), expected)

    def test_invalid_id(self) -> None:
        library = vorbis.CodebookLibrary(self.make_library([b"\0"]))
        with self.assertRaises(exception.AudioKineticFormatError):
            library.get(1)

    def test_invalid_library(self) -> None:
        with self.assertRaises(exception.AudioKineticFormatError):
            vorbis.CodebookLibrary(b"\xff\xff\xff\xff")


class TestOgg(unittest.TestCase):

    def test_crc(self) -> None:
        # Pages written by libsndfile.
        f = io.BytesIO()
        soundfile.write(f, np.zeros(1000, dtype=np.float32), 22050, format="OGG", subtype="VORBIS")
        data = f.getvalue()
        pos = 0
        while pos < len(data):
            self.assertEqual(data[pos:pos + 4], b"OggS")
            segments = data[pos + 27:pos + 27 + data[pos + 26]]
            size = 27 + len(segments) + sum(segments)
            page = bytearray(data[pos:pos + size])
            crc = struct.unpack_from("<I", page, 22)[0]
            struct.pack_into("<I", page, 22, 0)
            self.assertEqual(vorbis.ogg_crc(page), crc)
            pos += size


class TestDecode(unittest.TestCase):

    def test_no_codebooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"PYCOZMO_DIR": tmp}):
            self.assertIsNone(vorbis.get_codebooks())
            with self.assertRaises(exception.AudioKineticIOError):
                vorbis.decode(b"\0" * vorbis.VORBIS_FMT_SIZE, b"")

    def test_unsupported_version(self) -> None:
        library = vorbis.CodebookLibrary(TestCodebooks.make_library([b"\0"]))
        with self.assertRaises(exception.AudioKineticFormatError):
            vorbis.to_ogg(b"\0" * 0x28, b"", library)


@unittest.skipUnless(SOUND_DIR.exists() and pycozmo.util.get_wwise_codebooks_path().exists(),
                     "Cozmo resources and WWise Vorbis codebooks not available")
class TestCozmoSounds(unittest.TestCase):

    def test_decode(self) -> None:
        for fspec in sorted(pathlib.Path(SOUND_DIR).glob("*.wem")):
            w = wem.load(fspec.read_bytes())
            if w.format_tag == wem.FORMAT_VORBIS:
                break
        else:
            self.fail("No Vorbis WEM file found.")
        samples = w.decode()
        self.assertEqual(samples.shape[1], w.channels)
        self.assertEqual(len(samples), struct.unpack_from("<I", w.fmt, vorbis.VORBIS_PARAMS_OFFSET)[0])
        self.assertGreater(np.abs(samples).max(), 0)


def bits_to_bytes(fields: list[tuple[int, int]]) -> bytes:
    writer = vorbis.BitWriter()
    for value, num_bits in fields:
        writer.write(value, num_bits)
    return writer.getvalue()
