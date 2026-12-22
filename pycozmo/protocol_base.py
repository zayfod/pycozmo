"""

Cozmo protocol implementation base.

"""

from abc import ABC, abstractmethod
from typing import Self

from .protocol_ast import PacketType
from .protocol_declaration import FIRST_ROBOT_PACKET_ID, OOB_SEQ
from .protocol_utils import BinaryReader, BinaryWriter
from .util import hex_dump


__all__ = [
    "Struct",
    "Packet",
    "UnknownPacket",
    "UnknownCommand",
    "UnknownEvent",
]


class Struct(ABC):
    """ Base class for protocol structures and packets. """

    @abstractmethod
    def __len__(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def __repr__(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def to_bytes(self) -> bytes:
        """ Encode to bytes. """
        raise NotImplementedError

    @abstractmethod
    def to_writer(self, writer: BinaryWriter) -> None:
        """ Encode to a binary writer. """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        """ Decode from bytes. """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        """ Decode from a binary reader. """
        raise NotImplementedError


class Packet(Struct, ABC):
    """ Base class for protocol packets. """

    __slots__ = (
        "_type",
        "_id",
        "seq",
        "ack",
    )

    def __init__(self, packet_type: PacketType, packet_id: int | None = None) -> None:
        self.type = packet_type
        self.id = packet_id
        self.seq = OOB_SEQ
        self.ack = OOB_SEQ

    @property
    def type(self) -> PacketType:
        """ Packet type. """
        return self._type

    @type.setter
    def type(self, value: PacketType) -> None:
        self._type = PacketType(value)

    @property
    def id(self) -> int | None:
        """ Command or event ID. None for other packet types. """
        return self._id

    @id.setter
    def id(self, value: int | None) -> None:
        self._id = value

    def is_oob(self) -> bool:
        """ Return whether the packet is out-of-band, i.e. not tracked by sequence numbers. """
        res: bool = self.type.value >= PacketType.EVENT.value
        return res

    def is_from_robot(self) -> bool:
        """ Return whether the packet is sent by the robot. """
        if self.id is not None:
            res = self.id >= FIRST_ROBOT_PACKET_ID
        else:
            res = self.type == PacketType.CONNECT or (self.type == PacketType.PING and self.seq > 0)
        return res

    def is_from_engine(self) -> bool:
        """ Return whether the packet is sent by the engine (the client). """
        return not self.is_from_robot()


class UnknownPacket(Packet):
    """ Packet that PyCozmo cannot decode. Keeps the raw data. """

    __slots__ = (
        "_data",
    )

    def __init__(self, packet_type: PacketType, data: bytes, packet_id: int | None = None) -> None:
        super().__init__(packet_type, packet_id)
        self.data = data

    @property
    def data(self) -> bytes:
        """ Raw packet data. """
        return self._data

    @data.setter
    def data(self, value: bytes) -> None:
        self._data = bytes(value)

    def __len__(self) -> int:
        return len(self._data)

    def __repr__(self) -> str:
        return "{type_name}({type:02x}, {data})".format(
            type=self.type.value, type_name=type(self).__name__, data=hex_dump(data=self._data))

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._data, "B", len(self._data))

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        # The size is not known.
        raise NotImplementedError

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        # The size is not known.
        raise NotImplementedError


class UnknownCommand(UnknownPacket):
    """ Command that PyCozmo cannot decode. """

    def __init__(self, packet_id: int, data: bytes = b"") -> None:
        super().__init__(PacketType.COMMAND, data, packet_id=packet_id)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        # The size is not known.
        raise NotImplementedError

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        # The size is not known.
        raise NotImplementedError

    def __repr__(self) -> str:
        return "{type}({id:02x}, {data})".format(
            id=self.id or 0, type=type(self).__name__, data=hex_dump(data=self._data))


class UnknownEvent(UnknownPacket):
    """ Event that PyCozmo cannot decode. """

    def __init__(self, packet_id: int, data: bytes = b"") -> None:
        super().__init__(PacketType.EVENT, data, packet_id=packet_id)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        # The size is not known.
        raise NotImplementedError

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        # The size is not known.
        raise NotImplementedError

    def __repr__(self) -> str:
        return "{type}({id:02x}, {data})".format(
            id=self.id or 0, type=type(self).__name__, data=hex_dump(data=self._data))
