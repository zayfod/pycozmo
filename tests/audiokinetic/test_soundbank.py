import io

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
