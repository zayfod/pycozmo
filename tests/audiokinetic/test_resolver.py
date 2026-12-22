import pathlib

from pycozmo.audiokinetic import resolver
from pycozmo.audiokinetic import soundbank


EVENT = 100
PLAY = 101
RANDOM = 200
LAYER = 300


def make_bank(*objs: soundbank.File | soundbank.SFX | soundbank.Container | soundbank.EventAction | soundbank.Event,
              fspec: str = "test.bnk", data_offset: int = -1) -> soundbank.SoundBank:
    bank = soundbank.SoundBank()
    bank.fspec = fspec
    bank.id = 1
    bank.data_offset = data_offset
    bank.objs = {obj.id: obj for obj in objs}
    return bank


def sfx(sfx_id: int, file_id: int, parent_id: int = 0) -> soundbank.SFX:
    return soundbank.SFX(1, sfx_id, "", 2, file_id, 0, 0, parent_id)


def play_event(reference_id: int) -> tuple[soundbank.Event, soundbank.EventAction]:
    return (soundbank.Event(1, EVENT, "", [PLAY]),
            soundbank.EventAction(1, PLAY, 3, soundbank.ACTION_PLAY, reference_id))


def file_ids(options: list[list[resolver.AudioSource]]) -> list[list[int]]:
    return [[source.file_id for source in option] for option in options]


class TestEventResolver:

    def test_sfx(self) -> None:
        bank = make_bank(*play_event(1), sfx(1, 11))
        assert file_ids(resolver.EventResolver([bank], {11: "11.wem"}).resolve(EVENT)) == [[11]]

    def test_random_container_children_are_alternatives(self) -> None:
        container = soundbank.Container(1, RANDOM, soundbank.OBJ_RANDOM_SEQUENCE_CONTAINER, 0)
        bank = make_bank(*play_event(RANDOM), container, sfx(1, 11, RANDOM), sfx(2, 12, RANDOM))
        options = resolver.EventResolver([bank], {11: "11.wem", 12: "12.wem"}).resolve(EVENT)
        assert file_ids(options) == [[11], [12]]

    def test_layer_container_children_play_together(self) -> None:
        # The children may be in another SoundBank than their parent.
        bank1 = make_bank(*play_event(LAYER), soundbank.Container(1, LAYER, soundbank.OBJ_LAYER_CONTAINER, 0))
        bank2 = make_bank(sfx(1, 11, LAYER), sfx(2, 12, LAYER))
        options = resolver.EventResolver([bank1, bank2], {11: "11.wem", 12: "12.wem"}).resolve(EVENT)
        assert file_ids(options) == [[11, 12]]

    def test_embedded_file(self) -> None:
        bank = make_bank(*play_event(1), sfx(1, 11), soundbank.File(1, 11, 20, 30), data_offset=100)
        source = resolver.EventResolver([bank]).resolve(EVENT)[0][0]
        assert source == resolver.AudioSource(11, "test.bnk", 120, 30)

    def test_own_file_takes_precedence(self) -> None:
        bank = make_bank(*play_event(1), sfx(1, 11), soundbank.File(1, 11, 20, 30), data_offset=100)
        source = resolver.EventResolver([bank], {11: "11.wem"}).resolve(EVENT)[0][0]
        assert source == resolver.AudioSource(11, "11.wem")

    def test_unresolvable(self) -> None:
        bank = make_bank(*play_event(1), sfx(1, 11), soundbank.Event(1, 2, "", []))
        events = resolver.EventResolver([bank])
        # Unknown event, event without actions, sound without a file.
        assert events.resolve(3) == []
        assert events.resolve(2) == []
        assert events.resolve(EVENT) == []

    def test_cycle(self) -> None:
        bank = make_bank(*play_event(RANDOM),
                         soundbank.Container(1, RANDOM, soundbank.OBJ_RANDOM_SEQUENCE_CONTAINER, RANDOM + 1),
                         soundbank.Container(1, RANDOM + 1, soundbank.OBJ_RANDOM_SEQUENCE_CONTAINER, RANDOM))
        assert resolver.EventResolver([bank]).resolve(EVENT) == []

    def test_load(self, tmp_path: pathlib.Path) -> None:
        (tmp_path / "11.wem").write_bytes(b"")
        (tmp_path / "SoundbanksInfo.wem").write_bytes(b"")
        events = resolver.EventResolver.load(tmp_path)
        assert events.sources == {11: resolver.AudioSource(11, str(tmp_path / "11.wem"))}
