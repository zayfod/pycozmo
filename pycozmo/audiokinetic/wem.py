"""

AudioKinetic WWise WEM file representation and reading.

WEM files are RIFF WAVE files with WWise-specific codecs. Cozmo's sounds use WWise Vorbis and WWise IMA ADPCM.

"""

import io
import struct

import numpy as np

from . import chunk
from . import exception
from . import vorbis


__all__ = [
    "FORMAT_IMA",
    "FORMAT_VORBIS",

    "Wem",
    "load",
]


# WWise reuses the Microsoft ADPCM format tag for its IMA ADPCM variant.
FORMAT_IMA = 0x0002
FORMAT_VORBIS = 0xffff

# IMA ADPCM block, per channel: initial sample (int16), step index (int8), reserved (1), 64 nibbles.
IMA_BLOCK_SIZE = 0x24
IMA_HEADER_SIZE = 4
# The initial sample and the first 63 nibbles; the last nibble is not used.
IMA_BLOCK_SAMPLES = 64

IMA_STEP_SIZES = np.array([
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97,
    107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796,
    876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871,
    5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623,
    27086, 29794, 32767], dtype=np.int32)
IMA_INDEX_CHANGES = np.array([-1, -1, -1, -1, 2, 4, 6, 8] * 2, dtype=np.int32)


class Wem:
    """ WEM file. """

    def __init__(self, format_tag: int, channels: int, sample_rate: int, block_align: int, bits_per_sample: int,
                 data: bytes, fmt: bytes = b"") -> None:
        # WAVE format tag.
        self.format_tag = int(format_tag)
        self.channels = int(channels)
        # Sample rate in Hz.
        self.sample_rate = int(sample_rate)
        self.block_align = int(block_align)
        self.bits_per_sample = int(bits_per_sample)
        # Encoded audio data.
        self.data = bytes(data)
        # Complete fmt chunk, including codec-specific parameters.
        self.fmt = bytes(fmt)

    def decode(self, codebooks: vorbis.CodebookLibrary | None = None) -> np.ndarray:
        """
        Decode to an int16 array of shape (samples, channels).

        WWise Vorbis needs codebooks. The downloaded codebooks are used if none are given, and AudioKineticIOError is
        raised if they are not available.
        """
        if self.format_tag == FORMAT_IMA:
            return self._decode_ima()
        if self.format_tag == FORMAT_VORBIS:
            return vorbis.decode(self.fmt, self.data, codebooks)
        raise exception.AudioKineticFormatError("Unsupported WEM format 0x{:04x}.".format(self.format_tag))

    def _decode_ima(self) -> np.ndarray:
        if self.bits_per_sample != 4 or self.block_align != IMA_BLOCK_SIZE * self.channels:
            raise exception.AudioKineticFormatError("Unsupported IMA ADPCM block layout.")
        # Channels are interleaved by block. A partial last block is ignored; the encoder aligns the data.
        num_blocks = len(self.data) // self.block_align
        blocks = np.frombuffer(self.data, dtype=np.uint8, count=num_blocks * self.block_align).reshape(
            num_blocks, self.channels, IMA_BLOCK_SIZE)

        sample = np.ascontiguousarray(blocks[..., 0:2]).view("<i2")[..., 0].astype(np.int32)
        index = np.clip(blocks[..., 2].astype(np.int8).astype(np.int32), 0, len(IMA_STEP_SIZES) - 1)
        payload = blocks[..., IMA_HEADER_SIZE:]
        # Low nibble first.
        nibbles = np.stack([payload & 0x0f, payload >> 4], axis=-1).reshape(num_blocks, self.channels, -1)
        nibbles = nibbles.astype(np.int32)

        # Blocks are independent, so all blocks are decoded together, one sample position at a time.
        res = np.empty((num_blocks, self.channels, IMA_BLOCK_SAMPLES), dtype=np.int16)
        res[..., 0] = sample
        for i in range(IMA_BLOCK_SAMPLES - 1):
            code = nibbles[..., i]
            delta = ((code & 7) * 2 + 1) * IMA_STEP_SIZES[index] >> 3
            sample = np.clip(sample + np.where(code & 8, -delta, delta), -32768, 32767)
            res[..., i + 1] = sample
            index = np.clip(index + IMA_INDEX_CHANGES[code], 0, len(IMA_STEP_SIZES) - 1)

        return res.transpose(0, 2, 1).reshape(-1, self.channels)


def load(data: bytes) -> Wem:
    """ Load a WEM file from bytes. """
    f = io.BytesIO(data)
    try:
        riff = chunk.Chunk(f)
        if riff.getname() != b"RIFF" or riff.read(4) != b"WAVE":
            raise exception.AudioKineticFormatError("Not a RIFF WAVE file.")
        fmt = None
        audio = None
        while True:
            try:
                ck = chunk.Chunk(f)
            except EOFError:
                break
            if ck.getname() == b"fmt ":
                fmt = ck.read()
            elif ck.getname() == b"data":
                audio = ck.read()
            ck.skip()
    except EOFError as e:
        raise exception.AudioKineticFormatError("Truncated WEM file.") from e
    if fmt is None or len(fmt) < 16 or audio is None:
        raise exception.AudioKineticFormatError("Missing fmt or data chunk.")
    format_tag, channels, sample_rate, _, block_align, bits_per_sample = struct.unpack_from("<HHIIHH", fmt)
    return Wem(format_tag, channels, sample_rate, block_align, bits_per_sample, audio, fmt)
