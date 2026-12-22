"""

AudioKinetic WWise Vorbis decoding.

WWise Vorbis streams are Vorbis streams without the Ogg container and the identification and comment headers, with a
packed setup header and audio packet headers, and with codebooks that are stored outside the files. This module
rebuilds a standard Ogg Vorbis stream and decodes it with libsndfile, through the soundfile package.

Only the WWise version that Cozmo uses is supported: Vorbis parameters in a 0x42-byte fmt chunk, modified audio
packets and external aoTuV 6.03 codebooks. The codebooks are downloaded with "pycozmo_resources download".

The rebuild follows ww2ogg::

    Copyright (c) 2002, Xiph.org Foundation
    Copyright (c) 2009-2016, Adam Gashlin

    Redistribution and use in source and binary forms, with or without modification, are permitted provided that the
    following conditions are met:

    - Redistributions of source code must retain the above copyright notice, this list of conditions and the
    following disclaimer.

    - Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the
    following disclaimer in the documentation and/or other materials provided with the distribution.

    - Neither the name of the Xiph.org Foundation nor the names of its contributors may be used to endorse or promote
    products derived from this software without specific prior written permission.

    THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS ``AS IS'' AND ANY EXPRESS OR IMPLIED
    WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
    PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE FOUNDATION OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT,
    INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE
    GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
    LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT
    OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

"""


import functools
import io
import pathlib
import struct

import numpy as np
import soundfile

from . import exception
from .. import util


__all__ = [
    "CODEBOOKS_FILE_NAME",

    "CodebookLibrary",
    "get_codebooks",
    "to_ogg",
    "decode",
]


# ww2ogg's packed aoTuV 6.03 codebooks.
CODEBOOKS_FILE_NAME = "packed_codebooks_aoTuV_603.bin"

# fmt chunk size with WWise Vorbis parameters.
VORBIS_FMT_SIZE = 0x42
# Offset of the WWise Vorbis parameters in the fmt chunk.
VORBIS_PARAMS_OFFSET = 0x18
# Values that mean unmodified audio packets.
UNMODIFIED_PACKETS_SIGNALS = (0x4a, 0x4b, 0x69, 0x70)

PACKET_IDENTIFICATION = 1
PACKET_COMMENT = 3
PACKET_SETUP = 5

VENDOR = b"converted from Audiokinetic Wwise by pycozmo"

# Vorbis codebook sync pattern, "BCV".
CODEBOOK_SYNC = 0x564342

# Ogg page checksum table: CRC-32 with polynomial 0x04c11db7, most significant bit first.
OGG_CRC_TABLE = tuple(
    functools.reduce(lambda r, _: ((r << 1) ^ 0x04c11db7 if r & 0x80000000 else r << 1) & 0xffffffff, range(8), i << 24)
    for i in range(256))


# Loaded codebook libraries by path.
_codebooks_cache: dict[pathlib.Path, "CodebookLibrary"] = {}


class BitReader:
    """ Vorbis bit stream reader: least significant bit first. """

    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0
        self.acc = 0
        self.acc_bits = 0
        # Total number of bits read.
        self.bits_read = 0

    def read(self, num_bits: int) -> int:
        """ Read an integer of num_bits bits. """
        while self.acc_bits < num_bits:
            if self.pos >= len(self.data):
                raise exception.AudioKineticFormatError("Truncated WWise Vorbis data.")
            self.acc |= self.data[self.pos] << self.acc_bits
            self.pos += 1
            self.acc_bits += 8
        value = self.acc & ((1 << num_bits) - 1)
        self.acc >>= num_bits
        self.acc_bits -= num_bits
        self.bits_read += num_bits
        return value


class BitWriter:
    """ Vorbis bit stream writer: least significant bit first. """

    def __init__(self) -> None:
        self.data = bytearray()
        self.acc = 0
        self.acc_bits = 0

    def write(self, value: int, num_bits: int) -> None:
        """ Write the num_bits lowest bits of an integer. """
        self.acc |= (value & ((1 << num_bits) - 1)) << self.acc_bits
        self.acc_bits += num_bits
        while self.acc_bits >= 8:
            self.data.append(self.acc & 0xff)
            self.acc >>= 8
            self.acc_bits -= 8

    def copy(self, reader: BitReader, num_bits: int) -> int:
        """ Copy num_bits bits from a reader and return them. """
        value = reader.read(num_bits)
        self.write(value, num_bits)
        return value

    def getvalue(self) -> bytes:
        """ Return the data, padded to a whole byte. """
        if self.acc_bits:
            return bytes(self.data) + bytes([self.acc])
        return bytes(self.data)


class CodebookLibrary:
    """ Packed WWise Vorbis codebooks, in ww2ogg's file format: codebooks followed by an offset table. """

    def __init__(self, data: bytes) -> None:
        if len(data) < 4:
            raise exception.AudioKineticFormatError("Invalid codebook library.")
        table_offset = struct.unpack_from("<I", data, len(data) - 4)[0]
        if table_offset > len(data) - 4 or (len(data) - table_offset) % 4:
            raise exception.AudioKineticFormatError("Invalid codebook library.")
        count = (len(data) - table_offset) // 4
        self.offsets = struct.unpack_from("<{}I".format(count), data, table_offset)
        self.data = data[:table_offset]

    @classmethod
    def load(cls, fspec: str | pathlib.Path) -> "CodebookLibrary":
        """ Load a codebook library from a file. """
        with open(fspec, "rb") as f:
            return cls(f.read())

    def __len__(self) -> int:
        return len(self.offsets) - 1

    def get(self, codebook_id: int) -> bytes:
        """ Return a codebook by ID. """
        if not 0 <= codebook_id < len(self):
            raise exception.AudioKineticFormatError("Invalid codebook ID {}.".format(codebook_id))
        return self.data[self.offsets[codebook_id]:self.offsets[codebook_id + 1]]

    def rebuild(self, codebook_id: int, writer: BitWriter) -> None:
        """ Write a codebook in the Vorbis setup header format. """
        reader = BitReader(self.get(codebook_id))

        dimensions = reader.read(4)
        entries = reader.read(14)
        writer.write(CODEBOOK_SYNC, 24)
        writer.write(dimensions, 16)
        writer.write(entries, 24)

        ordered = writer.copy(reader, 1)
        if ordered:
            writer.copy(reader, 5)
            current_entry = 0
            while current_entry < entries:
                current_entry += writer.copy(reader, ilog(entries - current_entry))
            if current_entry > entries:
                raise exception.AudioKineticFormatError("Invalid codebook entry count.")
        else:
            codeword_length_length = reader.read(3)
            sparse = reader.read(1)
            if not 0 < codeword_length_length <= 5:
                raise exception.AudioKineticFormatError("Invalid codeword length.")
            writer.write(sparse, 1)
            for _ in range(entries):
                if not sparse or writer.copy(reader, 1):
                    writer.write(reader.read(codeword_length_length), 5)

        lookup_type = reader.read(1)
        writer.write(lookup_type, 4)
        if lookup_type == 1:
            writer.copy(reader, 32)     # Minimum value.
            writer.copy(reader, 32)     # Delta value.
            value_length = writer.copy(reader, 4) + 1
            writer.copy(reader, 1)      # Sequence flag.
            for _ in range(book_maptype1_quantvals(entries, dimensions)):
                writer.copy(reader, value_length)

        # Packed codebooks end with at least one padding bit.
        if reader.bits_read // 8 + 1 != len(reader.data):
            raise exception.AudioKineticFormatError("Codebook {} size mismatch.".format(codebook_id))


class _OggWriter:
    """ Ogg stream writer, one packet per page. """

    def __init__(self, serial: int) -> None:
        self.serial = serial
        self.sequence = 0
        self.pages: list[bytes] = []

    def add(self, packet: bytes, granule: int, last: bool = False) -> None:
        lacing = [255] * (len(packet) // 255) + [len(packet) % 255]
        pos = 0
        for i in range(0, len(lacing), 255):
            segments = lacing[i:i + 255]
            size = sum(segments)
            continued = i > 0
            final = i + 255 >= len(lacing)
            header_type = (1 if continued else 0) | (2 if self.sequence == 0 else 0) | (4 if last and final else 0)
            # Pages that don't end a packet have no granule position.
            self.pages.append(_ogg_page(self.serial, self.sequence, granule if final else -1, header_type, segments,
                                        packet[pos:pos + size]))
            self.sequence += 1
            pos += size

    def getvalue(self) -> bytes:
        return b"".join(self.pages)


def ilog(value: int) -> int:
    """ Return the number of bits needed to represent a value. """
    return value.bit_length()


def book_maptype1_quantvals(entries: int, dimensions: int) -> int:
    """ The number of values in a type 1 codebook lookup table. """
    vals = int(entries ** (1.0 / dimensions))
    while vals ** dimensions > entries:
        vals -= 1
    while (vals + 1) ** dimensions <= entries:
        vals += 1
    return vals


def _rebuild_setup(setup: bytes, channels: int, codebooks: CodebookLibrary) -> tuple[bytes, list[bool]]:
    """ Rebuild the Vorbis setup header. Returns the header and the block flags of the modes. """
    reader = BitReader(setup)
    writer = BitWriter()
    writer.write(PACKET_SETUP, 8)
    for c in b"vorbis":
        writer.write(c, 8)

    codebook_count = writer.copy(reader, 8) + 1
    for _ in range(codebook_count):
        codebooks.rebuild(reader.read(10), writer)

    # Time domain transforms: placeholders.
    writer.write(0, 6)
    writer.write(0, 16)

    floor_count = writer.copy(reader, 6) + 1
    for _ in range(floor_count):
        # Always floor type 1.
        writer.write(1, 16)
        partitions = writer.copy(reader, 5)
        partition_classes = [writer.copy(reader, 4) for _ in range(partitions)]
        class_dimensions = []
        for _ in range(max(partition_classes, default=-1) + 1):
            class_dimensions.append(writer.copy(reader, 3) + 1)
            subclasses = writer.copy(reader, 2)
            if subclasses and writer.copy(reader, 8) >= codebook_count:
                raise exception.AudioKineticFormatError("Invalid floor master book.")
            for _ in range(1 << subclasses):
                if writer.copy(reader, 8) - 1 >= codebook_count:
                    raise exception.AudioKineticFormatError("Invalid floor subclass book.")
        writer.copy(reader, 2)      # Multiplier.
        range_bits = writer.copy(reader, 4)
        for partition_class in partition_classes:
            for _ in range(class_dimensions[partition_class]):
                writer.copy(reader, range_bits)

    residue_count = writer.copy(reader, 6) + 1
    for _ in range(residue_count):
        residue_type = reader.read(2)
        if residue_type > 2:
            raise exception.AudioKineticFormatError("Invalid residue type.")
        writer.write(residue_type, 16)
        writer.copy(reader, 24)     # Begin.
        writer.copy(reader, 24)     # End.
        writer.copy(reader, 24)     # Partition size - 1.
        classifications = writer.copy(reader, 6) + 1
        if writer.copy(reader, 8) >= codebook_count:
            raise exception.AudioKineticFormatError("Invalid residue class book.")
        cascade = []
        for _ in range(classifications):
            low_bits = writer.copy(reader, 3)
            high_bits = writer.copy(reader, 5) if writer.copy(reader, 1) else 0
            cascade.append(high_bits * 8 + low_bits)
        for bits in cascade:
            for k in range(8):
                if bits & (1 << k) and writer.copy(reader, 8) >= codebook_count:
                    raise exception.AudioKineticFormatError("Invalid residue book.")

    mapping_count = writer.copy(reader, 6) + 1
    for _ in range(mapping_count):
        # Always mapping type 0.
        writer.write(0, 16)
        submaps = writer.copy(reader, 4) + 1 if writer.copy(reader, 1) else 1
        if writer.copy(reader, 1):
            coupling_steps = writer.copy(reader, 8) + 1
            for _ in range(coupling_steps):
                magnitude = writer.copy(reader, ilog(channels - 1))
                angle = writer.copy(reader, ilog(channels - 1))
                if angle == magnitude or magnitude >= channels or angle >= channels:
                    raise exception.AudioKineticFormatError("Invalid channel coupling.")
        if writer.copy(reader, 2):
            raise exception.AudioKineticFormatError("Mapping reserved field is not zero.")
        if submaps > 1:
            for _ in range(channels):
                if writer.copy(reader, 4) >= submaps:
                    raise exception.AudioKineticFormatError("Invalid mapping multiplex.")
        for _ in range(submaps):
            writer.copy(reader, 8)  # Time configuration placeholder.
            if writer.copy(reader, 8) >= floor_count:
                raise exception.AudioKineticFormatError("Invalid floor mapping.")
            if writer.copy(reader, 8) >= residue_count:
                raise exception.AudioKineticFormatError("Invalid residue mapping.")

    mode_count = writer.copy(reader, 6) + 1
    mode_blockflags = []
    for _ in range(mode_count):
        mode_blockflags.append(bool(writer.copy(reader, 1)))
        # Window and transform types, always 0.
        writer.write(0, 16)
        writer.write(0, 16)
        if writer.copy(reader, 8) >= mapping_count:
            raise exception.AudioKineticFormatError("Invalid mode mapping.")

    # Framing.
    writer.write(1, 1)

    if (reader.bits_read + 7) // 8 != len(setup):
        raise exception.AudioKineticFormatError("Setup header size mismatch.")

    return writer.getvalue(), mode_blockflags


def ogg_crc(data: bytes | bytearray) -> int:
    """ Ogg page checksum. """
    crc = 0
    for b in data:
        crc = ((crc << 8) & 0xffffffff) ^ OGG_CRC_TABLE[(crc >> 24) ^ b]
    return crc


def _ogg_page(serial: int, sequence: int, granule: int, header_type: int, segments: list[int],
              payload: bytes) -> bytes:
    header = struct.pack("<4sBBqIIIB", b"OggS", 0, header_type, granule, serial, sequence, 0, len(segments))
    page = bytearray(header + bytes(segments) + payload)
    struct.pack_into("<I", page, 22, ogg_crc(page))
    return bytes(page)


def to_ogg(fmt: bytes, data: bytes, codebooks: CodebookLibrary) -> bytes:
    """ Rebuild a WWise Vorbis stream, given its fmt and data chunks, as an Ogg Vorbis stream. """
    if len(fmt) != VORBIS_FMT_SIZE:
        raise exception.AudioKineticFormatError("Unsupported WWise Vorbis version.")
    channels, sample_rate, avg_bytes_per_sec = struct.unpack_from("<HII", fmt, 2)
    params = fmt[VORBIS_PARAMS_OFFSET:]
    sample_count, mod_signal = struct.unpack_from("<II", params, 0x00)
    setup_offset, audio_offset = struct.unpack_from("<II", params, 0x10)
    uid = struct.unpack_from("<I", params, 0x24)[0]
    blocksize_0_exp, blocksize_1_exp = params[0x28], params[0x29]
    if mod_signal in UNMODIFIED_PACKETS_SIGNALS:
        raise exception.AudioKineticFormatError("Unsupported WWise Vorbis packet format.")

    # Packets have a 16-bit size header and no granule position.
    if setup_offset + 2 > len(data):
        raise exception.AudioKineticFormatError("Truncated WWise Vorbis data.")
    setup_size = struct.unpack_from("<H", data, setup_offset)[0]
    if setup_offset + 2 + setup_size != audio_offset:
        raise exception.AudioKineticFormatError("Audio data doesn't follow the setup header.")
    setup, mode_blockflags = _rebuild_setup(data[setup_offset + 2:audio_offset], channels, codebooks)
    mode_bits = ilog(len(mode_blockflags) - 1)

    writer = BitWriter()
    writer.write(PACKET_IDENTIFICATION, 8)
    for c in b"vorbis":
        writer.write(c, 8)
    writer.write(0, 32)                         # Version.
    writer.write(channels, 8)
    writer.write(sample_rate, 32)
    writer.write(0, 32)                         # Maximum bitrate.
    writer.write(avg_bytes_per_sec * 8, 32)     # Nominal bitrate.
    writer.write(0, 32)                         # Minimum bitrate.
    writer.write(blocksize_0_exp, 4)
    writer.write(blocksize_1_exp, 4)
    writer.write(1, 1)                          # Framing.
    identification = writer.getvalue()

    comment = bytes([PACKET_COMMENT]) + b"vorbis" + struct.pack("<I", len(VENDOR)) + VENDOR + \
        struct.pack("<I", 0) + b"\x01"

    packets = []
    offset = audio_offset
    while offset + 2 <= len(data):
        size = struct.unpack_from("<H", data, offset)[0]
        if offset + 2 + size > len(data):
            raise exception.AudioKineticFormatError("Truncated WWise Vorbis packet.")
        if size:
            packets.append(data[offset + 2:offset + 2 + size])
        offset += 2 + size

    ogg = _OggWriter(uid)
    ogg.add(identification, 0)
    ogg.add(comment, 0)
    ogg.add(setup, 0)

    mode_mask = (1 << mode_bits) - 1
    modes = [packet[0] & mode_mask for packet in packets]
    granule = 0
    prev_blocksize = 0
    prev_blockflag = False
    for i, packet in enumerate(packets):
        mode = modes[i]
        if mode >= len(mode_blockflags):
            raise exception.AudioKineticFormatError("Invalid Vorbis mode.")
        blockflag = mode_blockflags[mode]

        # Rebuild the packet type and window flags that WWise removes.
        value = int.from_bytes(packet, "little")
        out = mode << 1
        bits = 1 + mode_bits
        if blockflag:
            next_blockflag = i + 1 < len(packets) and mode_blockflags[modes[i + 1] % len(mode_blockflags)]
            out |= (int(prev_blockflag) << bits) | (int(next_blockflag) << (bits + 1))
            bits += 2
        out |= (value >> mode_bits) << bits
        num_bits = bits + len(packet) * 8 - mode_bits

        # Each packet after the first gives a quarter of the previous and the current block.
        blocksize = 1 << (blocksize_1_exp if blockflag else blocksize_0_exp)
        if i:
            granule += prev_blocksize // 4 + blocksize // 4
        last = i == len(packets) - 1
        ogg.add(out.to_bytes((num_bits + 7) // 8, "little"), min(granule, sample_count) if last else granule, last)
        prev_blocksize = blocksize
        prev_blockflag = blockflag

    return ogg.getvalue()


def get_codebooks() -> CodebookLibrary | None:
    """ Load the downloaded codebook library, or return None if it is not available. """
    fspec = util.get_wwise_codebooks_path()
    if fspec not in _codebooks_cache:
        if not fspec.exists():
            return None
        _codebooks_cache[fspec] = CodebookLibrary.load(fspec)
    return _codebooks_cache[fspec]


def decode(fmt: bytes, data: bytes, codebooks: CodebookLibrary | None = None) -> np.ndarray:
    """
    Decode a WWise Vorbis stream, given its fmt and data chunks, to an int16 array of shape (samples, channels).
    Uses the downloaded codebooks if none are given.
    """
    if codebooks is None:
        codebooks = get_codebooks()
        if codebooks is None:
            raise exception.AudioKineticIOError(
                "WWise Vorbis codebooks not found in {}. Run \"pycozmo_resources download\".".format(
                    util.get_wwise_codebooks_path()))
    ogg = to_ogg(fmt, data, codebooks)
    try:
        samples, _ = soundfile.read(io.BytesIO(ogg), dtype="float32", always_2d=True)
    except (RuntimeError, soundfile.LibsndfileError) as e:
        raise exception.AudioKineticFormatError("Failed to decode WWise Vorbis stream.") from e
    # Converted here, because libsndfile's int16 conversion wraps around on overflow instead of clipping.
    res: np.ndarray = np.clip(np.trunc(samples * 32768.0), -32768, 32767).astype(np.int16)
    return res
