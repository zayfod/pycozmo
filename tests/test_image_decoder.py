import random

import pytest

from pycozmo.image_encoder import ImageDecoder, ImageEncoder, image_to_str, str_to_image
from pycozmo.util import hex_load

from tests.image_encoder_fixtures import FIXTURES


@pytest.mark.parametrize(("sim", "count"), [("", 0), ("\n   \n", 0), (("." * 128 + "\n") * 31, 31)])
def test_truncated_image_text(sim: str, count: int) -> None:
    with pytest.raises(ValueError, match=rf"^Incomplete image: expected 32 rows, got {count}\.$"):
        str_to_image(sim)


def test_image_text_with_blank_and_extra_lines() -> None:
    row = "." * 127 + "1"
    im = str_to_image("\r\n \r\n".join([row] * 32 + ["ignored" * 32]))
    assert im.size == (128, 32)
    assert im.getpixel((126, 31)) == 0
    assert im.getpixel((127, 31)) == 1


class TestImageDecoder:

    @staticmethod
    def _decode(seq: str) -> ImageDecoder:
        decoder = ImageDecoder(hex_load(seq))
        decoder.decode()
        return decoder

    @staticmethod
    def assert_same_image(expected: str, decoder: ImageDecoder) -> None:
        actual = image_to_str(decoder.image)
        assert expected.strip() == actual.strip()

    def test_decode_twice(self) -> None:
        fixture = FIXTURES["diagonal"]
        decoder = ImageDecoder(hex_load(fixture["seq"]))
        first = bytes(decoder.decode())
        assert bytes(decoder.decode()) == first
        self.assert_same_image(fixture["image"], decoder)

    def test_decode_after_changing_buffer(self) -> None:
        buf = bytearray(hex_load(FIXTURES["fill_screen"]["seq"]))
        decoder = ImageDecoder(buf)
        decoder.decode()
        buf[:] = hex_load(FIXTURES["blank"]["seq"])
        decoder.decode()
        self.assert_same_image(FIXTURES["blank"]["image"], decoder)

    def test_blank(self) -> None:
        fixture = FIXTURES["blank"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)
        assert 128 == decoder.x
        assert 0 == decoder.y

    def test_fill_screen(self) -> None:
        fixture = FIXTURES["fill_screen"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)
        assert 128 == decoder.x
        assert 0 == decoder.y

    def test_fill_screen2(self) -> None:
        fixture = FIXTURES["fill_screen2"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)
        assert 128 == decoder.x
        assert 0 == decoder.y

    def test_top_left(self) -> None:
        fixture = FIXTURES["top_left"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_top_left_5(self) -> None:
        fixture = FIXTURES["top_left_5"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_top_left_1_8(self) -> None:
        fixture = FIXTURES["top_left_1_8"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_top_left_line(self) -> None:
        fixture = FIXTURES["top_left_line"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_top_line(self) -> None:
        fixture = FIXTURES["top_line"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_bottom_line(self) -> None:
        fixture = FIXTURES["bottom_line"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_left_line(self) -> None:
        fixture = FIXTURES["left_line"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_right_line(self) -> None:
        fixture = FIXTURES["right_line"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_columns(self) -> None:
        fixture = FIXTURES["columns"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_rect(self) -> None:
        fixture = FIXTURES["rect"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_rect2(self) -> None:
        fixture = FIXTURES["rect2"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_rect3(self) -> None:
        fixture = FIXTURES["rect3"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_rect4(self) -> None:
        fixture = FIXTURES["rect4"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_diagonal(self) -> None:
        fixture = FIXTURES["diagonal"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_diagonal2(self) -> None:
        fixture = FIXTURES["diagonal2"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_blocks(self) -> None:
        fixture = FIXTURES["blocks"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_pycozmo(self) -> None:
        fixture = FIXTURES["pycozmo"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard_tl(self) -> None:
        fixture = FIXTURES["chessboard_tl"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard_bl(self) -> None:
        fixture = FIXTURES["chessboard_bl"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard_tr(self) -> None:
        fixture = FIXTURES["chessboard_tr"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard_br(self) -> None:
        fixture = FIXTURES["chessboard_br"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard2_tl(self) -> None:
        fixture = FIXTURES["chessboard2_tl"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard2_bl(self) -> None:
        fixture = FIXTURES["chessboard2_bl"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard2_tr(self) -> None:
        fixture = FIXTURES["chessboard2_tr"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    def test_chessboard2_br(self) -> None:
        fixture = FIXTURES["chessboard2_br"]
        seq = fixture["seq"]
        expected = fixture["image"]
        decoder = self._decode(seq)
        self.assert_same_image(expected, decoder)

    @pytest.mark.parametrize("name", FIXTURES)
    def test_ends_at_last_column(self, name: str) -> None:
        decoder = self._decode(FIXTURES[name]["seq"])
        # A partly drawn last column is not finished.
        assert 128 == decoder.x + (1 if decoder.y else 0)

    @pytest.mark.parametrize("column", [
        "1" * 20 + "." * 12,    # Extended draw, column not finished.
        "." * 31 + "1",         # Draw to the end of the column.
    ])
    def test_blank_column_after_draw(self, column: str) -> None:
        sim = "\n".join(pixel + "." + pixel + "." * 125 for pixel in column)
        decoder = ImageDecoder(ImageEncoder(str_to_image(sim)).encode())
        decoder.decode()
        self.assert_same_image(sim, decoder)

    @pytest.mark.parametrize("density", [0.05, 0.25, 0.5, 0.75, 0.95])
    def test_random_image(self, density: float) -> None:
        rng = random.Random(1)
        sim = "\n".join("".join("1" if rng.random() < density else "." for _ in range(128)) for _ in range(32))
        decoder = ImageDecoder(ImageEncoder(str_to_image(sim)).encode())
        decoder.decode()
        self.assert_same_image(sim, decoder)
