"""

AudioKinetic WWise SoundBank representation and reading.

References:
    - http://wiki.xentax.com/index.php/Wwise_SoundBank_(%2A.bnk)
    - https://github.com/rickvg/Wwise-BNKExtract

"""

from typing import BinaryIO
from collections.abc import Iterable
import struct

from . import exception
from .chunk import Chunk
from . import soundbanksinfo


# HIRC object types.
OBJ_SFX = 2
OBJ_EVENT_ACTION = 3
OBJ_EVENT = 4
OBJ_RANDOM_SEQUENCE_CONTAINER = 5
OBJ_SWITCH_CONTAINER = 6
OBJ_ACTOR_MIXER = 7
OBJ_LAYER_CONTAINER = 9
CONTAINER_TYPES = (OBJ_RANDOM_SEQUENCE_CONTAINER, OBJ_SWITCH_CONTAINER, OBJ_ACTOR_MIXER, OBJ_LAYER_CONTAINER)

# Event action type that plays its reference.
ACTION_PLAY = 4

# Offset of the node base parameters in an SFX object: plugin ID (4), location (1), file ID (4), length (4),
# source bits (1).
SFX_BASE_PARAMS_OFFSET = 14
# Node base parameters up to the parent ID, without effects.
NODE_BASE_PARAMS_MIN_SIZE = 11


class File:
    """ AudioKinetic WWise WEM File. """

    __slots__ = [
        "soundbank_id",
        "id",
        "offset",
        "length",
    ]

    def __init__(self, soundbank_id: int, file_id: int, offset: int, length: int) -> None:
        # SoundBank ID.
        self.soundbank_id = int(soundbank_id)
        # File ID.
        self.id = int(file_id)
        # Offset from start of DATA chunk.
        self.offset = int(offset)
        # Length in bytes.
        self.length = int(length)


class SFX:
    """ AudioKinetic WWise sound effect/voice. """

    __slots__ = [
        "soundbank_id",
        "id",
        "name",
        "location",
        "file_id",
        "length",
        "type",
        "parent_id",
    ]

    def __init__(self, soundbank_id: int, sfx_id: int, name: str,
                 location: int, file_id: int, length: int, sfx_type: int, parent_id: int = 0) -> None:
        # SoundBank ID.
        self.soundbank_id = int(soundbank_id)
        # SFX ID.
        self.id = int(sfx_id)
        # SFX from SoundbankInfo.xml, if available.
        self.name = str(name)
        # Location.
        #   - 0: "embedded"
        #       - the file is in the SoundBank
        #       - length is the same as in DIDX
        #   - 1: "streamed"
        #       - the file is in the SoundBank
        #       - length is the same as in DIDX
        #   - 2: "streamed, zero latency"
        #       - the file is in the file-system as .wem
        #       - length does not match file size?
        self.location = int(location)
        # File ID.
        self.file_id = int(file_id)
        # Length in bytes.
        self.length = int(length)
        # Type:
        #   - 0: SFX
        #   - 1: voice
        self.type = int(sfx_type)
        # Parent container ID, 0 if none.
        self.parent_id = int(parent_id)


class Container:
    """
    AudioKinetic WWise container: random/sequence, switch or layer container, or actor-mixer.

    Containers do not list their children; each child names its parent.
    """

    __slots__ = [
        "soundbank_id",
        "id",
        "type",
        "parent_id",
    ]

    def __init__(self, soundbank_id: int, container_id: int, container_type: int, parent_id: int) -> None:
        # SoundBank ID.
        self.soundbank_id = int(soundbank_id)
        # Container ID.
        self.id = int(container_id)
        # HIRC object type, one of CONTAINER_TYPES.
        self.type = int(container_type)
        # Parent container ID, 0 if none.
        self.parent_id = int(parent_id)


class EventAction:
    """ AudioKinetic WWise Event Action. """

    __slots__ = [
        "soundbank_id",
        "id",
        "scope",
        "type",
        "reference_id"
    ]

    def __init__(self, soundbank_id: int, ea_id: int, scope: int, ea_type: int, reference_id: int) -> None:
        # SoundBank ID.
        self.soundbank_id = int(soundbank_id)
        # Event action ID.
        self.id = int(ea_id)
        # Scope.
        self.scope = int(scope)
        # Event action ID.
        self.type = int(ea_type)
        # Event action ID.
        self.reference_id = int(reference_id)


class Event:
    """ AudioKinetic WWise Event. """

    __slots__ = [
        "soundbank_id",
        "id",
        "name",
        "action_ids"
    ]

    def __init__(self, soundbank_id: int, event_id: int, name: str, action_ids: Iterable[int]) -> None:
        # SoundBank ID.
        self.soundbank_id = int(soundbank_id)
        # Event ID.
        self.id = int(event_id)
        # Event name from SoundbankInfo.xml, if available.
        self.name = str(name)
        # Action IDs.
        self.action_ids = list(action_ids)


class SoundBank:
    """ AudioKinetic WWise SoundBank (.bnk) file representation class. """

    __slots__ = [
        "fspec",
        "id",
        "name",
        "version",
        "data_offset",
        "objs",
    ]

    def __init__(self) -> None:
        # File specification.
        self.fspec = ""
        # SoundBank ID.
        self.id = -1
        # SoundBank name from SoundbankInfo.xml, if available.
        self.name = ""
        # SoundBank version.
        self.version = -1
        # DATA chunk start offset for loading WEM files.
        self.data_offset = -1
        # Object dictionary (ID -> File/SFX/EventAction/Event).
        self.objs: dict[int, File | SFX | Container | EventAction | Event] = {}


class SoundBankReader:
    """ WWise sound bank reader. """

    def __init__(self, soundbankinfo: dict[int, soundbanksinfo.Info]) -> None:
        self.soundbankinfo = soundbankinfo

    @staticmethod
    def _read_uint32(chunk: Chunk) -> int:
        """ Read uint32 value from chunk. """
        try:
            return int(struct.unpack('<L', chunk.read(4))[0])
        except struct.error as e:
            raise exception.AudioKineticIOError(f"Failed to read uint32 from {chunk.getname()!r} chunk.") from e

    @staticmethod
    def _read_parent_id(data: bytes, offset: int) -> int:
        """ Read the parent ID from node base parameters at offset. """
        num_fx = data[offset + 1]
        pos = offset + 3
        if num_fx:
            # FX bypass bits, then per effect: index (1), FX ID (4), is share set (1), is rendered (1).
            pos += 1 + 7 * num_fx
        # Skip the override bus ID.
        return int(struct.unpack_from("<L", data, pos + 4)[0])

    def _read_header(self, soundbank: SoundBank, f: BinaryIO) -> None:
        """ Read Bank Header (BKHD) chunk. """
        chunk = Chunk(f)
        if chunk.getname() != b"BKHD":
            raise exception.AudioKineticFormatError("Not an AudioKinetic WWise SoundBank file.")
        soundbank.version = self._read_uint32(chunk)
        soundbank.id = self._read_uint32(chunk)
        # There are additional 6 unknown uint32 values.
        chunk.skip()
        # Get name from SoundBankInfo
        info = self.soundbankinfo.get(soundbank.id)
        soundbank.name = info.name if isinstance(info, soundbanksinfo.SoundBankInfo) else ""

    def _read_data_index(self, soundbank: SoundBank, chunk: Chunk) -> None:
        """ Read Data Index (DIDX) chunk."""
        num_objects = chunk.getsize() // 12
        for i in range(num_objects):
            try:
                file_id, offset, length = struct.unpack("<LLL", chunk.read(12))
            except struct.error as e:
                raise exception.AudioKineticIOError("Failed to read Data Index (DIDX) chunk.") from e
            if file_id == 0 or length == 0 or file_id in soundbank.objs:
                raise exception.AudioKineticFormatError(f"Invalid Data Index (DIDX) entry for file {file_id}.")
            soundbank.objs[file_id] = File(soundbank.id, file_id, offset, length)

    def _read_hirc(self, soundbank: SoundBank, chunk: Chunk) -> None:
        """ Read HIRC chunk. """
        num_objects = self._read_uint32(chunk)
        for i in range(num_objects):
            try:
                object_type, object_len, object_id = struct.unpack("<BLL", chunk.read(9))
            except struct.error as e:
                raise exception.AudioKineticIOError("Failed to read HIRC chunk.") from e
            if object_id == 0 or object_type == 0 or object_len == 0:
                raise exception.AudioKineticFormatError("Invalid HIRC object header.")
            object_len -= 4
            obj_data = chunk.read(object_len)
            obj: SFX | Container | EventAction | Event
            if object_type == OBJ_SFX:
                # Sound effect/voice
                try:
                    _, location, file_id, length, sfx_type = struct.unpack_from('<LBLLL', obj_data)
                    # Node base parameters follow, unless the object ends with the source.
                    parent_id = self._read_parent_id(obj_data, SFX_BASE_PARAMS_OFFSET) \
                        if len(obj_data) >= SFX_BASE_PARAMS_OFFSET + NODE_BASE_PARAMS_MIN_SIZE else 0
                except (struct.error, IndexError) as e:
                    raise exception.AudioKineticIOError("Failed to read SFX object.") from e
                if location not in (0, 1, 2) or file_id == 0 or sfx_type not in (0, 1):
                    raise exception.AudioKineticFormatError(f"Invalid SFX object {object_id}.")
                # Get name from SoundBankInfo
                info = self.soundbankinfo.get(object_id)
                name = info.name if isinstance(info, soundbanksinfo.FileInfo) else ""
                obj = SFX(
                    soundbank.id, object_id, name, location, file_id, length, sfx_type, parent_id)
            elif object_type == OBJ_EVENT_ACTION:
                # Event Action
                try:
                    act_scope, act_type, reference_id, zero = struct.unpack_from('<BBLB', obj_data)
                except struct.error as e:
                    raise exception.AudioKineticIOError("Failed to read event action object.") from e
                if act_scope not in (1, 2, 3, 4, 8) or act_type not in (1, 2, 3, 4, 18, 19, 25, 30, 33) or zero != 0:
                    raise exception.AudioKineticFormatError(f"Invalid event action object {object_id}.")
                obj = EventAction(
                    soundbank.id, object_id, act_scope, act_type, reference_id)
            elif object_type == OBJ_EVENT:
                # Event
                action_ids = []
                try:
                    num_act_ids = struct.unpack_from('<L', obj_data)[0]
                except struct.error as e:
                    raise exception.AudioKineticIOError("Failed to event object.") from e
                for j in range(num_act_ids):
                    try:
                        action_id = struct.unpack_from('<L', obj_data, 4 + j * 4)[0]
                    except struct.error as e:
                        raise exception.AudioKineticIOError("Failed to read event object.") from e
                    if action_id == 0:
                        raise exception.AudioKineticFormatError(f"Invalid action ID in event object {object_id}.")
                    action_ids.append(action_id)
                # Get name from SoundBankInfo
                info = self.soundbankinfo.get(object_id)
                name = info.name if isinstance(info, soundbanksinfo.EventInfo) else ""
                obj = Event(soundbank.id, object_id, name, action_ids)
            elif object_type in CONTAINER_TYPES:
                try:
                    parent_id = self._read_parent_id(obj_data, 0)
                except (struct.error, IndexError) as e:
                    raise exception.AudioKineticIOError("Failed to read container object.") from e
                obj = Container(soundbank.id, object_id, object_type, parent_id)
            else:
                # Skip unknown objects.
                continue
            if object_id in soundbank.objs:
                raise exception.AudioKineticFormatError(f"Duplicate object ID {object_id}.")
            soundbank.objs[object_id] = obj

    def load_file(self, f: BinaryIO, fspec: str) -> SoundBank:
        """ Load a SoundBank .bnk file object and return a SoundBank object. """

        soundbank = SoundBank()
        soundbank.fspec = fspec

        # Read header.
        try:
            self._read_header(soundbank, f)
        except (EOFError, OSError, ValueError, RuntimeError) as e:
            raise exception.AudioKineticIOError("Failed to read SoundBank file header.") from e

        # Read subsequent chunks.
        while True:
            try:
                chunk = Chunk(f)
                chunkname = chunk.getname()
                if chunkname == b"DIDX":
                    self._read_data_index(soundbank, chunk)
                elif chunkname == b"DATA":
                    soundbank.data_offset = f.tell()
                elif chunkname == b"HIRC":
                    self._read_hirc(soundbank, chunk)
                else:
                    # Skip other unknown chunks (e.g. INIT, STMG, ENVS, PLAT).
                    pass
                chunk.skip()
            except EOFError:
                # Reached end of file.
                break
            except (OSError, ValueError, RuntimeError) as e:
                raise exception.AudioKineticIOError("Failed reading SoundBank file.") from e

        return soundbank

    def load(self, fspec: str) -> SoundBank:
        """ Load a SoundBank .bnk file and return a SoundBank object. """
        with open(fspec, "rb") as f:
            return self.load_file(f, fspec)
