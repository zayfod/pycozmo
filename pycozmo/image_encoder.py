"""

Cozmo image run-length encoding and decoding.

"""

import sys
from collections.abc import Sequence
from functools import lru_cache
from io import StringIO
from itertools import groupby

from PIL import Image


__all__ = [
    "render",
    "image_to_str",
    "str_to_image",

    "ImageDecoder",
    "ImageEncoder",
]


def render(image: bytes) -> None:
    """ Print a 128x32 image, one byte per pixel, with coordinates. """
    for y in range(32):
        sys.stdout.write("{:3d}".format(y))
        for x in range(128):
            if ((x+1) % 10) == 1:
                sys.stdout.write(" ")
            sys.stdout.write(chr(ord("0") + image[y*128 + x])) if image[y*128 + x] else sys.stdout.write(".")
        sys.stdout.write("\n")


def image_to_str(image: Sequence[int]) -> str:
    """ Format a 128x32 image, one byte per pixel, as text. """
    s = StringIO()
    for y in range(32):
        for x in range(128):
            if image[y * 128 + x]:
                s.write(chr(ord("0") + image[y * 128 + x]))
            else:
                s.write(".")
        s.write("\n")
    return s.getvalue()


def str_to_image(sim: str) -> Image.Image:
    """ Parse a 128x32 image from text, as written by image_to_str(). """
    s = StringIO(sim)
    im = Image.new("1", (128, 32), color=0)
    px = im.load()
    if px is None:
        raise ValueError("Failed to access image pixels.")
    for y in range(32):
        while True:
            line = s.readline().strip()
            if line:
                break
        x = 0
        for c in line:
            px[x, y] = 1 if c and c != "." else 0
            x += 1
    return im


class ImageDecoder(object):
    """ Decoder for run-length encoded 128x32 display images. """

    def __init__(self, buffer: bytes | bytearray) -> None:
        self.buffer = buffer
        self.image = bytearray(128 * 32)
        self.x = 0
        self.y = 0
        self.last_draw = False
        self.repeat_column_shift = False
        self.debug = False

    def _draw(self, x: int, y: int, color: int = 1) -> None:
        assert 0 <= x < 128
        assert 0 <= y < 32
        assert 0 <= color < 256
        if y < 32 and x < 128:
            self.image[y * 128 + x] = color

    def _execute(self, b: int) -> None:
        cmd = (b & 0xc0) >> 6
        cnt = b & 0x3f
        if cmd == 0:        # Skip column
            cnt += 1
            if self.debug:
                print("Skip column {}".format(cnt))
            if self.last_draw:
                self.x += 1
            self.x += cnt
            self.y = 0
            self.last_draw = False
            self.repeat_column_shift = False
        elif cmd == 1:      # Repeat column
            cnt += 1
            if self.debug:
                print("Repeat column {}".format(cnt))
            if not self.repeat_column_shift:
                self.x += 1
            for _ in range(cnt):
                i = self.x
                for _ in range(32):
                    self.image[i] = self.image[i - 1]
                    i += 128
                self.x += 1
            self.y = 0
            self.last_draw = False
            self.repeat_column_shift = True
        elif cmd == 2:      # Draw / Skip
            draw = cnt & 0x01
            cnt >>= 1
            draw2 = cnt & 0x01
            cnt >>= 1
            cnt += 1
            if draw or draw2:
                if self.debug:
                    print("Draw {}".format(cnt))
                for _ in range(cnt):
                    self._draw(self.x, self.y)
                    self.y += 1
            else:
                if self.debug:
                    print("Skip {}".format(cnt))
                self.y += cnt
            if self.y > 31:
                self.repeat_column_shift = True
                self.x += 1
                self.y -= 32
            else:
                self.repeat_column_shift = False
            self.last_draw = True
        else:               # Draw extended / Skip extended
            draw = cnt & 0x01
            cnt >>= 1
            draw2 = cnt & 0x01
            cnt >>= 1
            cnt += 1
            cnt += 16
            if draw or draw2:
                if self.debug:
                    print("Draw extended {}".format(cnt))
                for _ in range(cnt):
                    self._draw(self.x, self.y)
                    self.y += 1
            else:
                if self.debug:
                    print("Skip extended {}".format(cnt))
                self.y += cnt
            if self.y > 31:
                self.repeat_column_shift = True
                self.x += 1
                self.y -= 32
            else:
                self.repeat_column_shift = False
            self.last_draw = False

    def decode(self) -> bytearray:
        """ Decode the image to 128x32 bytes, one per pixel. """
        for i, b in enumerate(self.buffer):
            if self.debug:
                sys.stdout.write("{}: ".format(i))
            self._execute(b)
        return self.image


class ImageEncoder(object):
    """ Encoder for 128x32 black and white display images, using run-length encoding. """

    def __init__(self, im: Image.Image):
        if im.size[0] != 128 or im.size[1] != 32:
            raise ValueError("Invalid image dimensions. Only 128x32 images are supported. {}x{} given.".format(
                im.size[0], im.size[1]))
        if im.mode != "1":
            raise ValueError("Invalid pixel format. Only binary images are supported.")
        # Image columns, from left to right. Each column is 4 bytes with 1 bit per pixel, from top to bottom.
        self.columns = im.transpose(Image.Transpose.TRANSPOSE).tobytes()
        self.buffer = bytearray()

    def _remove_skip(self) -> None:
        """ Remove a skip at the end of the buffer. It is not needed before column skips and repeats. """
        if self.buffer and self.buffer[-1] & 0x83 == 0x80:
            self.buffer.pop()

    def _add_columns(self, cmd: int, cnt: int) -> None:
        """ Add a skip column or repeat column command for a number of columns. """
        self._remove_skip()
        while cnt > 0:
            self.buffer.append(cmd + min(cnt, 64) - 1)
            cnt -= 64

    def encode(self) -> bytearray:
        """ Encode the image. """
        self.buffer.clear()
        for column, group in groupby(self.columns[i:i + 4] for i in range(0, len(self.columns), 4)):
            cnt = sum(1 for _ in group)
            commands = _encode_column(column)
            if commands:
                self.buffer += commands
                if cnt > 1:
                    self._add_columns(0x40, cnt - 1)
            else:
                self._add_columns(0x00, cnt)
        return self.buffer


@lru_cache(maxsize=1024)
def _encode_column(column: bytes) -> bytes:
    """ Encode an image column with 1 bit per pixel to draw and skip commands. Blank columns give no commands. """
    pixels = "{:032b}".format(int.from_bytes(column, "big"))
    if "1" not in pixels:
        return b""
    commands = bytearray()
    for color, group in groupby(pixels):
        cnt = sum(1 for _ in group) - 1
        cmd = 0x80 + (cnt << 2) if cnt < 16 else 0xc0 + ((cnt - 16) << 2)
        if color == "1":
            cmd += 1
        commands.append(cmd)
    # TODO: Not clear exactly how the 2 draw bits work...
    if commands[-1] & 0x01:
        commands[-1] += 1
    return bytes(commands)
