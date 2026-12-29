import io
import struct

import pytest

import pycozmo


class TestLoadSoundBank:

    def test_invalid(self) -> None:
        f = io.BytesIO(b"")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticIOError):
            reader.load_file(f, "test")

    def test_invalid2(self) -> None:
        f = io.BytesIO(b"ZZZZZZZZ")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError):
            reader.load_file(f, "test")

    @pytest.mark.parametrize("payload", [b"\x78", struct.pack("<L", 120) + b"\x11"])
    def test_truncated_header_fields(self, payload: bytes) -> None:
        f = io.BytesIO(b"BKHD" + struct.pack("<L", 32) + payload)
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticIOError, match="BKHD"):
            reader.load_file(f, "test")

    def test_truncated_hirc_count(self) -> None:
        header = b"BKHD" + struct.pack("<LLL", 32, 120, 0x44332211) + bytes(24)
        f = io.BytesIO(header + b"HIRC" + struct.pack("<L", 4) + b"\x01")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticIOError, match="HIRC"):
            reader.load_file(f, "test")

    def test_empty(self) -> None:
        f = io.BytesIO(b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert soundbank.fspec == "test"
        assert soundbank.id == 0x44332211
        assert soundbank.name == ""
        assert soundbank.version == 120
        assert soundbank.data_offset == -1
        assert len(soundbank.objs) == 0

    def test_data_section(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"DATA\0\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert soundbank.data_offset == f.tell()

    def test_data_index_empty(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"DIDX\0\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert len(soundbank.objs) == 0

    def test_data_index_invalid(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"DIDX\xff\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticIOError):
            reader.load_file(f, "test")

    def test_data_index(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"DIDX\x0c\0\0\0\x01\0\0\0\x02\0\0\0\x03\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert len(soundbank.objs) == 1
        file = soundbank.objs[1]
        assert isinstance(file, pycozmo.audiokinetic.soundbank.File)
        assert file.soundbank_id == soundbank.id
        assert file.id == 1
        assert file.offset == 2
        assert file.length == 3

    def test_hirc_empty(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"HIRC\x04\0\0\0\0\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert len(soundbank.objs) == 0

    def test_hirc_invalid(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"HIRC\xff\0\0\0\xff\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticIOError):
            reader.load_file(f, "test")

    def test_event(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"HIRC\x15\0\0\0\x01\0\0\0\x04\x0c\0\0\0\x01\0\0\0\x01\0\0\0\x02\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert len(soundbank.objs) == 1
        event = soundbank.objs[1]
        assert isinstance(event, pycozmo.audiokinetic.soundbank.Event)
        assert event.soundbank_id == soundbank.id
        assert event.id == 1
        assert event.name == ""
        assert len(event.action_ids) == 1
        assert event.action_ids[0] == 2

    def test_event_action(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"HIRC\x14\0\0\0\x01\0\0\0\x03\x0b\0\0\0\x01\0\0\0\x03\x04\xdd\xcc\xbb\xaa\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert len(soundbank.objs) == 1
        event_action = soundbank.objs[1]
        assert isinstance(event_action, pycozmo.audiokinetic.soundbank.EventAction)
        assert event_action.soundbank_id == soundbank.id
        assert event_action.id == 1
        assert event_action.scope == 3
        assert event_action.type == 4
        assert event_action.reference_id == 0xaabbccdd

    def test_sfx(self) -> None:
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"HIRC\x1e\0\0\0\x01\0\0\0\x02\x15\0\0\0\x01\0\0\0\x01\0\0\0\x02\x03\0\0\0\x04\0\0\0\x01\0\0\0")
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        soundbank = reader.load_file(f, "test")
        assert len(soundbank.objs) == 1
        event_action = soundbank.objs[1]
        assert isinstance(event_action, pycozmo.audiokinetic.soundbank.SFX)
        assert event_action.soundbank_id == soundbank.id
        assert event_action.id == 1
        assert event_action.name == ""
        assert event_action.location == 2
        assert event_action.file_id == 3
        assert event_action.length == 4
        assert event_action.type == 1

    def test_sfx_parent(self) -> None:
        # Node base parameters: override parent FX, no effects, one more byte, override bus ID, parent ID.
        base_params = b"\0\0\0" + b"\0\0\0\0" + b"\x05\0\0\0"
        obj_data = b"\x01\0\0\0" + b"\x02" + b"\x03\0\0\0" + b"\x04\0\0\0" + b"\x01" + base_params
        soundbank = load_hirc(b"\x02", 1, obj_data)
        sfx = soundbank.objs[1]
        assert isinstance(sfx, pycozmo.audiokinetic.soundbank.SFX)
        assert sfx.file_id == 3
        assert sfx.parent_id == 5

    @pytest.mark.parametrize("container_type", pycozmo.audiokinetic.soundbank.CONTAINER_TYPES)
    def test_container(self, container_type: int) -> None:
        # One effect: bypass bits and index, FX ID, share set and rendered flags, before the override bus ID.
        base_params = b"\0\x01\0" + b"\0" + b"\0\x11\0\0\0\0\0" + b"\0\0\0\0" + b"\x06\0\0\0"
        soundbank = load_hirc(bytes([container_type]), 2, base_params)
        container = soundbank.objs[2]
        assert isinstance(container, pycozmo.audiokinetic.soundbank.Container)
        assert container.soundbank_id == soundbank.id
        assert container.type == container_type
        assert container.parent_id == 6

    def test_container_invalid(self) -> None:
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticIOError):
            load_hirc(b"\x05", 2, b"\0\0")

    def test_data_index_duplicate(self) -> None:
        entry = b"\x01\0\0\0\x02\0\0\0\x03\0\0\0"
        f = io.BytesIO(
            b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
            b"DIDX\x18\0\0\0" + entry + entry)
        reader = pycozmo.audiokinetic.soundbank.SoundBankReader({})
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError):
            reader.load_file(f, "test")

    @pytest.mark.parametrize("object_type, obj_data", [
        # SFX with an invalid location.
        (b"\x02", b"\x01\0\0\0" + b"\x05" + b"\x03\0\0\0" + b"\x04\0\0\0" + b"\x01\0\0\0"),
        # Event action with an invalid scope.
        (b"\x03", b"\x07\x04\xdd\xcc\xbb\xaa\0"),
        # Event with a zero action ID.
        (b"\x04", b"\x01\0\0\0\0\0\0\0"),
    ])
    def test_hirc_invalid_values(self, object_type: bytes, obj_data: bytes) -> None:
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError):
            load_hirc(object_type, 1, obj_data)


def load_hirc(object_type: bytes, object_id: int, obj_data: bytes) -> pycozmo.audiokinetic.soundbank.SoundBank:
    """ Load a SoundBank with one HIRC object. """
    obj = object_type + struct.pack("<LL", len(obj_data) + 4, object_id) + obj_data
    hirc = struct.pack("<L", 1) + obj
    f = io.BytesIO(
        b"BKHD\x20\0\0\0\x78\0\0\0\x11\x22\x33\x44\0\0\0\0\0\0\0\0\x6b\x0a\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
        b"HIRC" + struct.pack("<L", len(hirc)) + hirc)
    return pycozmo.audiokinetic.soundbank.SoundBankReader({}).load_file(f, "test")
