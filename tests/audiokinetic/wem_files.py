"""

Test WEM files.

"""

import struct


def make_wem(format_tag: int, channels: int, block_align: int, bits_per_sample: int, data: bytes) -> bytes:
    fmt = struct.pack("<HHIIHHHH", format_tag, channels, 48000, 0, block_align, bits_per_sample, 2, 0)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"JUNK\x04\0\0\0\0\0\0\0" + \
        b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


def ima_block(sample: int, index: int, nibbles: list[int]) -> bytes:
    nibbles = nibbles + [0] * (64 - len(nibbles))
    payload = bytes(lo | (hi << 4) for lo, hi in zip(nibbles[0::2], nibbles[1::2]))
    return struct.pack("<hbB", sample, index, 0) + payload
