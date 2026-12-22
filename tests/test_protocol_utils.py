import pytest

from pycozmo.protocol_utils import BinaryReader


class TestBinaryReader:

    def test_seek_set(self) -> None:
        reader = BinaryReader(b"\x01\x02\x03")
        reader.seek_set(2)
        assert reader.tell() == 2
        reader.seek_set(3)
        assert reader.tell() == 3

    def test_seek_set_invalid(self) -> None:
        reader = BinaryReader(b"\x01\x02\x03")
        with pytest.raises(ValueError):
            reader.seek_set(4)
        with pytest.raises(ValueError):
            reader.seek_set(-1)
        assert reader.tell() == 0

    def test_seek_cur(self) -> None:
        reader = BinaryReader(b"\x01\x02\x03", offset=1)
        reader.seek_cur(2)
        assert reader.tell() == 3
        reader.seek_cur(-3)
        assert reader.tell() == 0

    def test_seek_cur_invalid(self) -> None:
        reader = BinaryReader(b"\x01\x02\x03", offset=1)
        with pytest.raises(ValueError):
            reader.seek_cur(3)
        with pytest.raises(ValueError):
            reader.seek_cur(-2)
        assert reader.tell() == 1
