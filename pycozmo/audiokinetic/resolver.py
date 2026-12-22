"""

AudioKinetic WWise event resolution.

Animation audio keyframes refer to WWise events. An event's play actions refer to sounds or containers, and
containers do not list their children: each child names its parent. EventResolver follows this hierarchy across
SoundBanks to the WEM files that an event can play.

Only what Cozmo's animations need is modelled: play actions on sounds, random/sequence, switch and layer containers
and actor-mixers.

"""

from collections.abc import Iterable
from dataclasses import dataclass
import pathlib

from . import soundbank
from . import soundbanksinfo


__all__ = [
    "AudioSource",
    "EventResolver",
]


# Containers nest only a few levels deep. This bounds the search for malformed hierarchies with cycles.
MAX_DEPTH = 16


@dataclass(frozen=True)
class AudioSource:
    """ A WEM file, either a file of its own or embedded in a SoundBank. """
    file_id: int
    path: str
    # Offset and length in path, for embedded files. A length of -1 means the whole file.
    offset: int = 0
    length: int = -1

    def read(self) -> bytes:
        """ Read the WEM file data. """
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            return f.read(self.length)


class EventResolver:
    """ Resolves WWise event IDs to the WEM files that they can play. """

    def __init__(self, soundbanks: Iterable[soundbank.SoundBank], wem_files: dict[int, str] | None = None) -> None:
        """
        soundbanks are the loaded SoundBanks; wem_files maps file IDs to WEM files of their own, which take precedence
        over files embedded in a SoundBank.
        """
        self.objs: dict[int, soundbank.SFX | soundbank.Container | soundbank.EventAction | soundbank.Event] = {}
        self.children: dict[int, list[int]] = {}
        self.sources: dict[int, AudioSource] = {
            file_id: AudioSource(file_id, path) for file_id, path in (wem_files or {}).items()}
        for bank in soundbanks:
            for obj in bank.objs.values():
                if isinstance(obj, soundbank.File):
                    if bank.data_offset >= 0:
                        self.sources.setdefault(
                            obj.id, AudioSource(obj.id, bank.fspec, bank.data_offset + obj.offset, obj.length))
                    continue
                self.objs[obj.id] = obj
                if isinstance(obj, (soundbank.SFX, soundbank.Container)) and obj.parent_id:
                    self.children.setdefault(obj.parent_id, []).append(obj.id)

    @classmethod
    def load(cls, sound_dir: str | pathlib.Path) -> "EventResolver":
        """ Load all SoundBanks and WEM files in a directory, e.g. Cozmo's cozmo_resources/sound directory. """
        sound_dir = pathlib.Path(sound_dir)
        info_fspec = sound_dir / "SoundbanksInfo.xml"
        info = soundbanksinfo.load_soundbanksinfo(str(info_fspec)) if info_fspec.exists() else {}
        reader = soundbank.SoundBankReader(info)
        banks = [reader.load(str(fspec)) for fspec in sorted(sound_dir.rglob("*.bnk"))]
        wem_files = {int(fspec.stem): str(fspec) for fspec in sorted(sound_dir.rglob("*.wem")) if fspec.stem.isdigit()}
        return cls(banks, wem_files)

    def resolve(self, event_id: int) -> list[list[AudioSource]]:
        """
        Return the alternatives that an event can play, each a list of sources that play together. The list is empty
        for unknown events and for events that play nothing.

        WWise picks among the children of random/sequence and switch containers by their settings, at random, in
        sequence or by a game state switch. These are not modelled, so all children are returned as alternatives and
        callers pick at random.
        """
        event = self.objs.get(event_id)
        if not isinstance(event, soundbank.Event):
            return []
        options: list[list[AudioSource]] = []
        for action_id in event.action_ids:
            action = self.objs.get(action_id)
            if isinstance(action, soundbank.EventAction) and action.type == soundbank.ACTION_PLAY:
                options.extend(self._options(action.reference_id, 0))
        return options

    def _options(self, obj_id: int, depth: int) -> list[list[AudioSource]]:
        obj = self.objs.get(obj_id)
        if depth > MAX_DEPTH or obj is None:
            return []
        if isinstance(obj, soundbank.SFX):
            source = self.sources.get(obj.file_id)
            return [[source]] if source else []
        if not isinstance(obj, soundbank.Container):
            return []
        child_options = [self._options(child_id, depth + 1) for child_id in self.children.get(obj_id, [])]
        if obj.type == soundbank.OBJ_LAYER_CONTAINER:
            # Layers play together. The first alternative of each layer stands for it.
            layers = [source for options in child_options if options for source in options[0]]
            return [layers] if layers else []
        return [option for options in child_options for option in options]
