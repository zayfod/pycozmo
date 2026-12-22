"""

Cozmo protocol packet encoder classes, based on protocol version 2381.

Generated from protocol_declaration.py by protocol_generator.py .

Do not modify.

"""

import enum
from collections.abc import Sequence
from typing import Self

from .protocol_ast import PacketType
from .protocol_base import Struct, Packet as Packet
from .protocol_utils import \
    validate_float, validate_bool, validate_integer, validate_object, \
    validate_farray, validate_varray, validate_string, \
    get_varray_size, get_string_size, get_object_farray_size, \
    BinaryReader, BinaryWriter


class BodyColor(enum.Enum):
    """ Robot body color. """
    UNKNOWN = -1
    WHITE_v10 = 0
    RESERVED = 1
    # White.
    WHITE_v15 = 2
    # Collectors edition, liquid metal.
    CE_LM_v15 = 3
    # Limited edition, blue.
    LE_BL_v16 = 4
    # White, HW v1.7.
    WHITE_v17 = 5


class NvEntryTag(enum.Enum):
    """ Non-volatile storage entry. """
    NVEntry_Invalid = 0xffffffff
    NVEntry_GameSkillLevels = 0x180000
    NVEntry_OnboardingData = 0x181000
    NVEntry_GameUnlocks = 0x182000
    NVEntry_FaceEnrollData = 0x183000
    NVEntry_FaceAlbumData = 0x184000
    NVEntry_NurtureGameData = 0x194000
    NVEntry_InventoryData = 0x195000
    NVEntry_LabAssignments = 0x196000
    NVEntry_SavedCubeIDs = 0x197000
    NVEntry_NEXT_SLOT = 0x198000
    NVEntry_FACTORY_RESERVED1 = 0x1c0000
    NVEntry_FACTORY_RESERVED2 = 0x1de000
    NVEntry_BirthCertificate = 0x80000000
    NVEntry_CameraCalib = 0x80000001
    NVEntry_ToolCodeInfo = 0x80000002
    NVEntry_CalibPose = 0x80000003
    NVEntry_CalibMetaInfo = 0x80000004
    NVEntry_ObservedCubePose = 0x80000005
    NVEntry_IMUInfo = 0x80000006
    NVEntry_CliffValOnDrop = 0x80000007
    NVEntry_CliffValOnGround = 0x80000008
    NVEntry_PlaypenTestResults = 0x80000010
    NVEntry_FactoryLock = 0x80000011
    NVEntry_VersionMagic = 0x80000012
    NVEntry_CalibImage1 = 0x80010000
    NVEntry_CalibImage2 = 0x80020000
    NVEntry_CalibImage3 = 0x80030000
    NVEntry_CalibImage4 = 0x80040000
    NVEntry_CalibImage5 = 0x80050000
    NVEntry_CalibImage6 = 0x80060000
    NVEntry_ToolCodeImageLeft = 0x80100000
    NVEntry_ToolCodeImageRight = 0x80110000
    NVEntry_PrePlaypenResults = 0xc0000000
    NVEntry_PrePlaypenCentroids = 0xc0000001
    NVEntry_IMUAverages = 0xc0000004
    NVEntry_FactoryBaseTag = 0xde000
    NVEntry_FactoryBaseTagWithBCOffset = 0xde030


class NvOperation(enum.Enum):
    """ Non-volatile storage operation. """
    NVOP_READ = 0
    NVOP_WRITE = 1
    NVOP_ERASE = 2
    NVOP_WIPEALL = 3


class NvResult(enum.Enum):
    """ Non-volatile storage operation result. """
    NV_OKAY = 0
    NV_SCHEDULED = 1
    NV_NO_DO = 2
    NV_MORE = 3
    NV_UNKNOWN_4 = 4
    NV_UNKNOWN_5 = 5
    NV_UNKNOWN_6 = 6
    NV_UNKNOWN_7 = 7
    NV_UNKNOWN_8 = 8
    NV_NOT_FOUND = -1
    NV_NO_ROOM = -2
    NV_ERROR = -3
    NV_TIMEOUT = -4
    NV_BUSY = -5
    NV_BAD_ARGS = -6
    NV_NO_MEM = -7
    NV_LOOP = -8
    NV_CORRUPT = -9


class UpAxis(enum.Enum):
    """ Object axis that points up. """
    XNegative = 0
    XPositive = 1
    YNegative = 2
    YPositive = 3
    ZNegative = 4
    ZPositive = 5
    NumAxes = 6
    UnknownAxis = 7


class ObjectType(enum.Enum):
    """ Object type. """
    InvalidObject = -1
    UnknownObject = 0
    Block_LIGHTCUBE1 = 1
    Block_LIGHTCUBE2 = 2
    Block_LIGHTCUBE3 = 3
    Block_LIGHTCUBE_GHOST = 4
    FlatMat_GEARS_4x4 = 5
    FlatMat_LETTERS_4x4 = 6
    FlatMat_ANKI_LOGO_8BIT = 7
    FlatMat_LAVA_PLAYTEST = 8
    Platform_LARGE = 9
    Bridge_LONG = 10
    Bridge_SHORT = 11
    Ramp_Basic = 12
    Charger_Basic = 13
    ProxObstacle = 14
    CliffDetection = 15
    CollisionObstacle = 16
    CustomType00 = 17
    CustomType01 = 18
    CustomType02 = 19
    CustomType03 = 20
    CustomType04 = 21
    CustomType05 = 22
    CustomType06 = 23
    CustomType07 = 24
    CustomType08 = 25
    CustomType09 = 26
    CustomType10 = 27
    CustomType11 = 28
    CustomType12 = 29
    CustomType13 = 30
    CustomType14 = 31
    CustomType15 = 32
    CustomType16 = 33
    CustomType17 = 34
    CustomType18 = 35
    CustomType19 = 36
    CustomFixedObstacle = 37


class ImageEncoding(enum.Enum):
    """ Camera image encoding. """
    NoneImageEncoding = 0
    RawGray = 1
    RawRGB = 2
    YUYV = 3
    BAYER = 4
    JPEGGray = 5
    JPEGColor = 6
    JPEGColorHalfWidth = 7
    # JPEG without headers. The first byte is non-zero for color images.
    JPEGMinimizedGray = 8
    JPEGMinimizedColor = 9


class ImageResolution(enum.Enum):
    """ Camera image resolution. """
    # 16x16
    VerificationSnapshot = 0
    # 40x30
    QQQQVGA = 1
    # 80x60
    QQQVGA = 2
    # 160x120
    QQVGA = 3
    # 320x240
    QVGA = 4
    # 400x296
    CVGA = 5
    # 640x480
    VGA = 6
    # 800x600
    SVGA = 7
    # 1024x768
    XGA = 8
    # 1280x960
    SXGA = 9
    # 1600x1200
    UXGA = 10
    # 2048x1536
    QXGA = 11
    # 3200x2400
    QUXGA = 12
    ImageResolutionCount = 13
    ImageResolutionNone = 14


class ImageSendMode(enum.Enum):
    """ Camera image send mode. """
    # Do not send images.
    Off = 0
    # Send images continuously.
    Stream = 1
    # Send a single image.
    SingleShot = 2


class MotorID(enum.Enum):
    """ Motor. """
    MOTOR_LEFT_WHEEL = 0
    MOTOR_RIGHT_WHEEL = 1
    MOTOR_LIFT = 2
    MOTOR_HEAD = 3


class PathEventType(enum.Enum):
    """ Path following event. """
    PATH_STARTED = 0
    PATH_INTERRUPTED = 1
    PATH_COMPLETED = 2


class LightState(Struct):
    """ LED pattern. Colors have 5 bits each of red, green and blue, and an IR bit. """

    __slots__ = (
        "_on_color",  # uint16
        "_off_color",  # uint16
        "_on_frames",  # uint8
        "_off_frames",  # uint8
        "_transition_on_frames",  # uint8
        "_transition_off_frames",  # uint8
        "_offset",  # int16
    )

    _on_color: int
    _off_color: int
    _on_frames: int
    _off_frames: int
    _transition_on_frames: int
    _transition_off_frames: int
    _offset: int

    def __init__(self,
                 on_color: int = 0,
                 off_color: int = 0,
                 on_frames: int = 0,
                 off_frames: int = 0,
                 transition_on_frames: int = 0,
                 transition_off_frames: int = 0,
                 offset: int = 0) -> None:
        # Color while on.
        self.on_color = on_color
        # Color while off.
        self.off_color = off_color
        # Number of frames to stay on.
        self.on_frames = on_frames
        # Number of frames to stay off.
        self.off_frames = off_frames
        # Number of frames to fade from off to on.
        self.transition_on_frames = transition_on_frames
        # Number of frames to fade from on to off.
        self.transition_off_frames = transition_off_frames
        # Phase offset in frames.
        self.offset = offset

    @property
    def on_color(self) -> int:
        """ uint16: Color while on. """
        return self._on_color

    @on_color.setter
    def on_color(self, value: int) -> None:
        self._on_color = validate_integer("on_color", value, 0, 65535)

    @property
    def off_color(self) -> int:
        """ uint16: Color while off. """
        return self._off_color

    @off_color.setter
    def off_color(self, value: int) -> None:
        self._off_color = validate_integer("off_color", value, 0, 65535)

    @property
    def on_frames(self) -> int:
        """ uint8: Number of frames to stay on. """
        return self._on_frames

    @on_frames.setter
    def on_frames(self, value: int) -> None:
        self._on_frames = validate_integer("on_frames", value, 0, 255)

    @property
    def off_frames(self) -> int:
        """ uint8: Number of frames to stay off. """
        return self._off_frames

    @off_frames.setter
    def off_frames(self, value: int) -> None:
        self._off_frames = validate_integer("off_frames", value, 0, 255)

    @property
    def transition_on_frames(self) -> int:
        """ uint8: Number of frames to fade from off to on. """
        return self._transition_on_frames

    @transition_on_frames.setter
    def transition_on_frames(self, value: int) -> None:
        self._transition_on_frames = validate_integer("transition_on_frames", value, 0, 255)

    @property
    def transition_off_frames(self) -> int:
        """ uint8: Number of frames to fade from on to off. """
        return self._transition_off_frames

    @transition_off_frames.setter
    def transition_off_frames(self, value: int) -> None:
        self._transition_off_frames = validate_integer("transition_off_frames", value, 0, 255)

    @property
    def offset(self) -> int:
        """ int16: Phase offset in frames. """
        return self._offset

    @offset.setter
    def offset(self, value: int) -> None:
        self._offset = validate_integer("offset", value, -32768, 32767)

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            1 + \
            1 + \
            1 + \
            1 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "on_color={on_color}, " \
               "off_color={off_color}, " \
               "on_frames={on_frames}, " \
               "off_frames={off_frames}, " \
               "transition_on_frames={transition_on_frames}, " \
               "transition_off_frames={transition_off_frames}, " \
               "offset={offset})".format(
                type=type(self).__name__,
                on_color=self._on_color,
                off_color=self._off_color,
                on_frames=self._on_frames,
                off_frames=self._off_frames,
                transition_on_frames=self._transition_on_frames,
                transition_off_frames=self._transition_off_frames,
                offset=self._offset)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._on_color, "H")
        writer.write(self._off_color, "H")
        writer.write(self._on_frames, "B")
        writer.write(self._off_frames, "B")
        writer.write(self._transition_on_frames, "B")
        writer.write(self._transition_off_frames, "B")
        writer.write(self._offset, "h")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        on_color = reader.read("H")
        off_color = reader.read("H")
        on_frames = reader.read("B")
        off_frames = reader.read("B")
        transition_on_frames = reader.read("B")
        transition_off_frames = reader.read("B")
        offset = reader.read("h")
        return cls(
            on_color=on_color,
            off_color=off_color,
            on_frames=on_frames,
            off_frames=off_frames,
            transition_on_frames=transition_on_frames,
            transition_off_frames=transition_off_frames,
            offset=offset)


class PathSegmentSpeed(Struct):
    """ Path segment speed. """

    __slots__ = (
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
    )

    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float

    def __init__(self,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0) -> None:
        # Speed in millimeters per second.
        self.speed_mmps = speed_mmps
        # Acceleration in millimeters per second squared.
        self.accel_mmps2 = accel_mmps2
        # Deceleration in millimeters per second squared.
        self.decel_mmps2 = decel_mmps2

    @property
    def speed_mmps(self) -> float:
        """ float: Speed in millimeters per second. """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float: Acceleration in millimeters per second squared. """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float: Deceleration in millimeters per second squared. """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2})".format(
                type=type(self).__name__,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        return cls(
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2)


class Connect(Packet):
    """ Connect packet. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.CONNECT, packet_id=None)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class Disconnect(Packet):
    """ Disconnect packet. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.DISCONNECT, packet_id=None)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class Ping(Packet):
    """ Ping packet. """

    __slots__ = (
        "_time_sent_ms",  # double
        "_counter",  # uint32
        "_last",  # uint32
        "_unknown",  # uint8
    )

    _time_sent_ms: float
    _counter: int
    _last: int
    _unknown: int

    def __init__(self,
                 time_sent_ms: float = 0.0,
                 counter: int = 0,
                 last: int = 0,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.PING, packet_id=None)
        self.time_sent_ms = time_sent_ms
        self.counter = counter
        self.last = last
        self.unknown = unknown

    @property
    def time_sent_ms(self) -> float:
        """ double """
        return self._time_sent_ms

    @time_sent_ms.setter
    def time_sent_ms(self, value: float) -> None:
        self._time_sent_ms = validate_float("time_sent_ms", value)

    @property
    def counter(self) -> int:
        """ uint32 """
        return self._counter

    @counter.setter
    def counter(self, value: int) -> None:
        self._counter = validate_integer("counter", value, 0, 4294967295)

    @property
    def last(self) -> int:
        """ uint32 """
        return self._last

    @last.setter
    def last(self, value: int) -> None:
        self._last = validate_integer("last", value, 0, 4294967295)

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    def __len__(self) -> int:
        return \
            8 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "time_sent_ms={time_sent_ms}, " \
               "counter={counter}, " \
               "last={last}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                time_sent_ms=self._time_sent_ms,
                counter=self._counter,
                last=self._last,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._time_sent_ms, "d")
        writer.write(self._counter, "L")
        writer.write(self._last, "L")
        writer.write(self._unknown, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        time_sent_ms = reader.read("d")
        counter = reader.read("L")
        last = reader.read("L")
        unknown = reader.read("B")
        return cls(
            time_sent_ms=time_sent_ms,
            counter=counter,
            last=last,
            unknown=unknown)


class Keyframe(Packet):
    """ Keyframe packet. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.KEYFRAME, packet_id=None)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class LightStateCenter(Packet):
    """ Set the center backpack lights. """

    __slots__ = (
        "_states",  # LightState[3]
        "_unknown",  # uint8
    )

    _states: Sequence[LightState]
    _unknown: int

    def __init__(self,
                 states: Sequence[LightState] = (),
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x03)
        # Top, middle, and bottom light state.
        self.states = states
        self.unknown = unknown

    @property
    def states(self) -> Sequence[LightState]:
        """ LightState[3]: Top, middle, and bottom light state. """
        return self._states

    @states.setter
    def states(self, value: Sequence[LightState]) -> None:
        self._states = validate_farray(
            "states", value, 3, lambda name, value_inner: validate_object(name, value_inner, LightState))

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    def __len__(self) -> int:
        return \
            get_object_farray_size(self._states, 3) + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "states={states}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                states=self._states,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_object_farray(self._states, 3)
        writer.write(self._unknown, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        states = reader.read_object_farray(LightState.from_reader, 3)
        unknown = reader.read("B")
        return cls(
            states=states,
            unknown=unknown)


class CubeLights(Packet):
    """ Set the lights of the cube selected with CubeId. """

    __slots__ = (
        "_states",  # LightState[4]
    )

    _states: Sequence[LightState]

    def __init__(self,
                 states: Sequence[LightState] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x04)
        # One state per LED.
        self.states = states

    @property
    def states(self) -> Sequence[LightState]:
        """ LightState[4]: One state per LED. """
        return self._states

    @states.setter
    def states(self, value: Sequence[LightState]) -> None:
        self._states = validate_farray(
            "states", value, 4, lambda name, value_inner: validate_object(name, value_inner, LightState))

    def __len__(self) -> int:
        return \
            get_object_farray_size(self._states, 4)

    def __repr__(self) -> str:
        return "{type}(" \
               "states={states})".format(
                type=type(self).__name__,
                states=self._states)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_object_farray(self._states, 4)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        states = reader.read_object_farray(LightState.from_reader, 4)
        return cls(
            states=states)


class ObjectConnect(Packet):
    """ Connect an object, such as a cube, to a radio slot, or disconnect it. """

    __slots__ = (
        "_factory_id",  # uint32
        "_object_id",  # uint8
    )

    _factory_id: int
    _object_id: int

    def __init__(self,
                 factory_id: int = 0,
                 object_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x05)
        # Factory ID, or 0 to disconnect the slot.
        self.factory_id = factory_id
        # Connection slot 0-3.
        self.object_id = object_id

    @property
    def factory_id(self) -> int:
        """ uint32: Factory ID, or 0 to disconnect the slot. """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint8: Connection slot 0-3. """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "factory_id={factory_id}, " \
               "object_id={object_id})".format(
                type=type(self).__name__,
                factory_id=self._factory_id,
                object_id=self._object_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._factory_id, "L")
        writer.write(self._object_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        factory_id = reader.read("L")
        object_id = reader.read("B")
        return cls(
            factory_id=factory_id,
            object_id=object_id)


class StreamObjectAccel(Packet):
    """ Enable or disable ObjectAccel events from an object. """

    __slots__ = (
        "_object_id",  # uint32
        "_enable",  # bool
    )

    _object_id: int
    _enable: bool

    def __init__(self,
                 object_id: int = 0,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x08)
        self.object_id = object_id
        self.enable = enable

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "enable={enable})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        enable = bool(reader.read("b"))
        return cls(
            object_id=object_id,
            enable=enable)


class SetAccessoryDiscovery(Packet):
    """ Enable or disable ObjectAvailable events from objects that are not connected. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0a)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class SetHeadLight(Packet):
    """ Turn the IR head light on or off. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0b)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class CubeId(Packet):
    """ Select the cube for the next CubeLights command. """

    __slots__ = (
        "_object_id",  # uint32
        "_rotation_period_frames",  # uint8
    )

    _object_id: int
    _rotation_period_frames: int

    def __init__(self,
                 object_id: int = 0,
                 rotation_period_frames: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x10)
        self.object_id = object_id
        self.rotation_period_frames = rotation_period_frames

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def rotation_period_frames(self) -> int:
        """ uint8 """
        return self._rotation_period_frames

    @rotation_period_frames.setter
    def rotation_period_frames(self, value: int) -> None:
        self._rotation_period_frames = validate_integer("rotation_period_frames", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "rotation_period_frames={rotation_period_frames})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                rotation_period_frames=self._rotation_period_frames)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._rotation_period_frames, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        rotation_period_frames = reader.read("B")
        return cls(
            object_id=object_id,
            rotation_period_frames=rotation_period_frames)


class LightStateSide(Packet):
    """ Set the side backpack lights. """

    __slots__ = (
        "_states",  # LightState[2]
        "_unknown",  # uint8
    )

    _states: Sequence[LightState]
    _unknown: int

    def __init__(self,
                 states: Sequence[LightState] = (),
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x11)
        # Left and right light state.
        self.states = states
        self.unknown = unknown

    @property
    def states(self) -> Sequence[LightState]:
        """ LightState[2]: Left and right light state. """
        return self._states

    @states.setter
    def states(self, value: Sequence[LightState]) -> None:
        self._states = validate_farray(
            "states", value, 2, lambda name, value_inner: validate_object(name, value_inner, LightState))

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    def __len__(self) -> int:
        return \
            get_object_farray_size(self._states, 2) + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "states={states}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                states=self._states,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_object_farray(self._states, 2)
        writer.write(self._unknown, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        states = reader.read_object_farray(LightState.from_reader, 2)
        unknown = reader.read("B")
        return cls(
            states=states,
            unknown=unknown)


class Enable(Packet):
    """ Power on the body. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x25)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class DriveWheels(Packet):
    """ Drive the left and right wheels at the given speeds. """

    __slots__ = (
        "_lwheel_speed_mmps",  # float
        "_rwheel_speed_mmps",  # float
        "_lwheel_accel_mmps2",  # float
        "_rwheel_accel_mmps2",  # float
    )

    _lwheel_speed_mmps: float
    _rwheel_speed_mmps: float
    _lwheel_accel_mmps2: float
    _rwheel_accel_mmps2: float

    def __init__(self,
                 lwheel_speed_mmps: float = 0.0,
                 rwheel_speed_mmps: float = 0.0,
                 lwheel_accel_mmps2: float = 0.0,
                 rwheel_accel_mmps2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x32)
        self.lwheel_speed_mmps = lwheel_speed_mmps
        self.rwheel_speed_mmps = rwheel_speed_mmps
        self.lwheel_accel_mmps2 = lwheel_accel_mmps2
        self.rwheel_accel_mmps2 = rwheel_accel_mmps2

    @property
    def lwheel_speed_mmps(self) -> float:
        """ float """
        return self._lwheel_speed_mmps

    @lwheel_speed_mmps.setter
    def lwheel_speed_mmps(self, value: float) -> None:
        self._lwheel_speed_mmps = validate_float("lwheel_speed_mmps", value)

    @property
    def rwheel_speed_mmps(self) -> float:
        """ float """
        return self._rwheel_speed_mmps

    @rwheel_speed_mmps.setter
    def rwheel_speed_mmps(self, value: float) -> None:
        self._rwheel_speed_mmps = validate_float("rwheel_speed_mmps", value)

    @property
    def lwheel_accel_mmps2(self) -> float:
        """ float """
        return self._lwheel_accel_mmps2

    @lwheel_accel_mmps2.setter
    def lwheel_accel_mmps2(self, value: float) -> None:
        self._lwheel_accel_mmps2 = validate_float("lwheel_accel_mmps2", value)

    @property
    def rwheel_accel_mmps2(self) -> float:
        """ float """
        return self._rwheel_accel_mmps2

    @rwheel_accel_mmps2.setter
    def rwheel_accel_mmps2(self, value: float) -> None:
        self._rwheel_accel_mmps2 = validate_float("rwheel_accel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "lwheel_speed_mmps={lwheel_speed_mmps}, " \
               "rwheel_speed_mmps={rwheel_speed_mmps}, " \
               "lwheel_accel_mmps2={lwheel_accel_mmps2}, " \
               "rwheel_accel_mmps2={rwheel_accel_mmps2})".format(
                type=type(self).__name__,
                lwheel_speed_mmps=self._lwheel_speed_mmps,
                rwheel_speed_mmps=self._rwheel_speed_mmps,
                lwheel_accel_mmps2=self._lwheel_accel_mmps2,
                rwheel_accel_mmps2=self._rwheel_accel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._lwheel_speed_mmps, "f")
        writer.write(self._rwheel_speed_mmps, "f")
        writer.write(self._lwheel_accel_mmps2, "f")
        writer.write(self._rwheel_accel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        lwheel_speed_mmps = reader.read("f")
        rwheel_speed_mmps = reader.read("f")
        lwheel_accel_mmps2 = reader.read("f")
        rwheel_accel_mmps2 = reader.read("f")
        return cls(
            lwheel_speed_mmps=lwheel_speed_mmps,
            rwheel_speed_mmps=rwheel_speed_mmps,
            lwheel_accel_mmps2=lwheel_accel_mmps2,
            rwheel_accel_mmps2=rwheel_accel_mmps2)


class DriveArc(Packet):
    """ Drive along an arc, or turn in place. """

    __slots__ = (
        "_speed",  # float
        "_accel",  # float
        "_radius_mm",  # int16
    )

    _speed: float
    _accel: float
    _radius_mm: int

    def __init__(self,
                 speed: float = 0.0,
                 accel: float = 0.0,
                 radius_mm: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x33)
        # Speed in mm/s, or rad/s when turning in place.
        self.speed = speed
        # Acceleration in mm/s^2, or rad/s^2 when turning in place.
        self.accel = accel
        # Positive turns left. See robot.RADIUS_STRAIGHT and robot.RADIUS_TURN_IN_PLACE.
        self.radius_mm = radius_mm

    @property
    def speed(self) -> float:
        """ float: Speed in mm/s, or rad/s when turning in place. """
        return self._speed

    @speed.setter
    def speed(self, value: float) -> None:
        self._speed = validate_float("speed", value)

    @property
    def accel(self) -> float:
        """ float: Acceleration in mm/s^2, or rad/s^2 when turning in place. """
        return self._accel

    @accel.setter
    def accel(self, value: float) -> None:
        self._accel = validate_float("accel", value)

    @property
    def radius_mm(self) -> int:
        """ int16: Positive turns left. See robot.RADIUS_STRAIGHT and robot.RADIUS_TURN_IN_PLACE. """
        return self._radius_mm

    @radius_mm.setter
    def radius_mm(self, value: int) -> None:
        self._radius_mm = validate_integer("radius_mm", value, -32768, 32767)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "speed={speed}, " \
               "accel={accel}, " \
               "radius_mm={radius_mm})".format(
                type=type(self).__name__,
                speed=self._speed,
                accel=self._accel,
                radius_mm=self._radius_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed, "f")
        writer.write(self._accel, "f")
        writer.write(self._radius_mm, "h")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed = reader.read("f")
        accel = reader.read("f")
        radius_mm = reader.read("h")
        return cls(
            speed=speed,
            accel=accel,
            radius_mm=radius_mm)


class MoveLift(Packet):
    """ Move the lift at a speed. """

    __slots__ = (
        "_speed_rad_per_sec",  # float
    )

    _speed_rad_per_sec: float

    def __init__(self,
                 speed_rad_per_sec: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x34)
        self.speed_rad_per_sec = speed_rad_per_sec

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_rad_per_sec={speed_rad_per_sec})".format(
                type=type(self).__name__,
                speed_rad_per_sec=self._speed_rad_per_sec)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_rad_per_sec, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_rad_per_sec = reader.read("f")
        return cls(
            speed_rad_per_sec=speed_rad_per_sec)


class MoveHead(Packet):
    """ Move the head at a speed. """

    __slots__ = (
        "_speed_rad_per_sec",  # float
    )

    _speed_rad_per_sec: float

    def __init__(self,
                 speed_rad_per_sec: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x35)
        self.speed_rad_per_sec = speed_rad_per_sec

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_rad_per_sec={speed_rad_per_sec})".format(
                type=type(self).__name__,
                speed_rad_per_sec=self._speed_rad_per_sec)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_rad_per_sec, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_rad_per_sec = reader.read("f")
        return cls(
            speed_rad_per_sec=speed_rad_per_sec)


class SetLiftHeight(Packet):
    """ Move the lift to a height. """

    __slots__ = (
        "_height_mm",  # float
        "_max_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
        "_duration_sec",  # float
        "_action_id",  # uint8
    )

    _height_mm: float
    _max_speed_rad_per_sec: float
    _accel_rad_per_sec2: float
    _duration_sec: float
    _action_id: int

    def __init__(self,
                 height_mm: float = 0.0,
                 max_speed_rad_per_sec: float = 3.0,
                 accel_rad_per_sec2: float = 20.0,
                 duration_sec: float = 0.0,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x36)
        self.height_mm = height_mm
        self.max_speed_rad_per_sec = max_speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2
        self.duration_sec = duration_sec
        # Not present in v2214 and older.
        self.action_id = action_id

    @property
    def height_mm(self) -> float:
        """ float """
        return self._height_mm

    @height_mm.setter
    def height_mm(self, value: float) -> None:
        self._height_mm = validate_float("height_mm", value)

    @property
    def max_speed_rad_per_sec(self) -> float:
        """ float """
        return self._max_speed_rad_per_sec

    @max_speed_rad_per_sec.setter
    def max_speed_rad_per_sec(self, value: float) -> None:
        self._max_speed_rad_per_sec = validate_float("max_speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    @property
    def duration_sec(self) -> float:
        """ float """
        return self._duration_sec

    @duration_sec.setter
    def duration_sec(self, value: float) -> None:
        self._duration_sec = validate_float("duration_sec", value)

    @property
    def action_id(self) -> int:
        """ uint8: Not present in v2214 and older. """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "height_mm={height_mm}, " \
               "max_speed_rad_per_sec={max_speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2}, " \
               "duration_sec={duration_sec}, " \
               "action_id={action_id})".format(
                type=type(self).__name__,
                height_mm=self._height_mm,
                max_speed_rad_per_sec=self._max_speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2,
                duration_sec=self._duration_sec,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._height_mm, "f")
        writer.write(self._max_speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")
        writer.write(self._duration_sec, "f")
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        height_mm = reader.read("f")
        max_speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        duration_sec = reader.read("f")
        action_id = reader.read("B")
        return cls(
            height_mm=height_mm,
            max_speed_rad_per_sec=max_speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2,
            duration_sec=duration_sec,
            action_id=action_id)


class SetHeadAngle(Packet):
    """ Move the head to an angle. """

    __slots__ = (
        "_angle_rad",  # float
        "_max_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
        "_duration_sec",  # float
        "_action_id",  # uint8
    )

    _angle_rad: float
    _max_speed_rad_per_sec: float
    _accel_rad_per_sec2: float
    _duration_sec: float
    _action_id: int

    def __init__(self,
                 angle_rad: float = 0.0,
                 max_speed_rad_per_sec: float = 15.0,
                 accel_rad_per_sec2: float = 20.0,
                 duration_sec: float = 0.0,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x37)
        self.angle_rad = angle_rad
        self.max_speed_rad_per_sec = max_speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2
        self.duration_sec = duration_sec
        # Not present in v2214 and older.
        self.action_id = action_id

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    @property
    def max_speed_rad_per_sec(self) -> float:
        """ float """
        return self._max_speed_rad_per_sec

    @max_speed_rad_per_sec.setter
    def max_speed_rad_per_sec(self, value: float) -> None:
        self._max_speed_rad_per_sec = validate_float("max_speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    @property
    def duration_sec(self) -> float:
        """ float """
        return self._duration_sec

    @duration_sec.setter
    def duration_sec(self, value: float) -> None:
        self._duration_sec = validate_float("duration_sec", value)

    @property
    def action_id(self) -> int:
        """ uint8: Not present in v2214 and older. """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "angle_rad={angle_rad}, " \
               "max_speed_rad_per_sec={max_speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2}, " \
               "duration_sec={duration_sec}, " \
               "action_id={action_id})".format(
                type=type(self).__name__,
                angle_rad=self._angle_rad,
                max_speed_rad_per_sec=self._max_speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2,
                duration_sec=self._duration_sec,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._angle_rad, "f")
        writer.write(self._max_speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")
        writer.write(self._duration_sec, "f")
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        angle_rad = reader.read("f")
        max_speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        duration_sec = reader.read("f")
        action_id = reader.read("B")
        return cls(
            angle_rad=angle_rad,
            max_speed_rad_per_sec=max_speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2,
            duration_sec=duration_sec,
            action_id=action_id)


class TurnInPlace(Packet):
    """ Turn in place by an angle, or to an absolute heading. """

    __slots__ = (
        "_angle_rad",  # float
        "_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
        "_angle_tolerance_rad",  # float
        "_unknown4",  # uint8
        "_unknown5",  # uint8
        "_is_absolute",  # bool
        "_action_id",  # uint8
    )

    _angle_rad: float
    _speed_rad_per_sec: float
    _accel_rad_per_sec2: float
    _angle_tolerance_rad: float
    _unknown4: int
    _unknown5: int
    _is_absolute: bool
    _action_id: int

    def __init__(self,
                 angle_rad: float = 0.0,
                 speed_rad_per_sec: float = 0.0,
                 accel_rad_per_sec2: float = 0.0,
                 angle_tolerance_rad: float = 0.0,
                 unknown4: int = 0,
                 unknown5: int = 0,
                 is_absolute: bool = False,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x39)
        self.angle_rad = angle_rad
        self.speed_rad_per_sec = speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2
        self.angle_tolerance_rad = angle_tolerance_rad
        self.unknown4 = unknown4
        self.unknown5 = unknown5
        # Turn to an absolute heading instead of by an angle.
        self.is_absolute = is_absolute
        self.action_id = action_id

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    @property
    def angle_tolerance_rad(self) -> float:
        """ float """
        return self._angle_tolerance_rad

    @angle_tolerance_rad.setter
    def angle_tolerance_rad(self, value: float) -> None:
        self._angle_tolerance_rad = validate_float("angle_tolerance_rad", value)

    @property
    def unknown4(self) -> int:
        """ uint8 """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: int) -> None:
        self._unknown4 = validate_integer("unknown4", value, 0, 255)

    @property
    def unknown5(self) -> int:
        """ uint8 """
        return self._unknown5

    @unknown5.setter
    def unknown5(self, value: int) -> None:
        self._unknown5 = validate_integer("unknown5", value, 0, 255)

    @property
    def is_absolute(self) -> bool:
        """ bool: Turn to an absolute heading instead of by an angle. """
        return self._is_absolute

    @is_absolute.setter
    def is_absolute(self, value: bool) -> None:
        self._is_absolute = validate_bool("is_absolute", value)

    @property
    def action_id(self) -> int:
        """ uint8 """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "angle_rad={angle_rad}, " \
               "speed_rad_per_sec={speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2}, " \
               "angle_tolerance_rad={angle_tolerance_rad}, " \
               "unknown4={unknown4}, " \
               "unknown5={unknown5}, " \
               "is_absolute={is_absolute}, " \
               "action_id={action_id})".format(
                type=type(self).__name__,
                angle_rad=self._angle_rad,
                speed_rad_per_sec=self._speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2,
                angle_tolerance_rad=self._angle_tolerance_rad,
                unknown4=self._unknown4,
                unknown5=self._unknown5,
                is_absolute=self._is_absolute,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._angle_rad, "f")
        writer.write(self._speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")
        writer.write(self._angle_tolerance_rad, "f")
        writer.write(self._unknown4, "B")
        writer.write(self._unknown5, "B")
        writer.write(int(self._is_absolute), "b")
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        angle_rad = reader.read("f")
        speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        angle_tolerance_rad = reader.read("f")
        unknown4 = reader.read("B")
        unknown5 = reader.read("B")
        is_absolute = bool(reader.read("b"))
        action_id = reader.read("B")
        return cls(
            angle_rad=angle_rad,
            speed_rad_per_sec=speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2,
            angle_tolerance_rad=angle_tolerance_rad,
            unknown4=unknown4,
            unknown5=unknown5,
            is_absolute=is_absolute,
            action_id=action_id)


class StopAllMotors(Packet):
    """ Stop all motors. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3b)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class ClearPath(Packet):
    """ Clear the path to follow. """

    __slots__ = (
        "_unknown",  # uint16
    )

    _unknown: int

    def __init__(self,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3c)
        self.unknown = unknown

    @property
    def unknown(self) -> int:
        """ uint16 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 65535)

    def __len__(self) -> int:
        return \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown})".format(
                type=type(self).__name__,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("H")
        return cls(
            unknown=unknown)


class AppendPathSegLine(Packet):
    """ Add a straight segment to the path. """

    __slots__ = (
        "_from_x",  # float
        "_from_y",  # float
        "_to_x",  # float
        "_to_y",  # float
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
    )

    _from_x: float
    _from_y: float
    _to_x: float
    _to_y: float
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float

    def __init__(self,
                 from_x: float = 0.0,
                 from_y: float = 0.0,
                 to_x: float = 0.0,
                 to_y: float = 0.0,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3d)
        self.from_x = from_x
        self.from_y = from_y
        self.to_x = to_x
        self.to_y = to_y
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2

    @property
    def from_x(self) -> float:
        """ float """
        return self._from_x

    @from_x.setter
    def from_x(self, value: float) -> None:
        self._from_x = validate_float("from_x", value)

    @property
    def from_y(self) -> float:
        """ float """
        return self._from_y

    @from_y.setter
    def from_y(self, value: float) -> None:
        self._from_y = validate_float("from_y", value)

    @property
    def to_x(self) -> float:
        """ float """
        return self._to_x

    @to_x.setter
    def to_x(self, value: float) -> None:
        self._to_x = validate_float("to_x", value)

    @property
    def to_y(self) -> float:
        """ float """
        return self._to_y

    @to_y.setter
    def to_y(self, value: float) -> None:
        self._to_y = validate_float("to_y", value)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "from_x={from_x}, " \
               "from_y={from_y}, " \
               "to_x={to_x}, " \
               "to_y={to_y}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2})".format(
                type=type(self).__name__,
                from_x=self._from_x,
                from_y=self._from_y,
                to_x=self._to_x,
                to_y=self._to_y,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._from_x, "f")
        writer.write(self._from_y, "f")
        writer.write(self._to_x, "f")
        writer.write(self._to_y, "f")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        from_x = reader.read("f")
        from_y = reader.read("f")
        to_x = reader.read("f")
        to_y = reader.read("f")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        return cls(
            from_x=from_x,
            from_y=from_y,
            to_x=to_x,
            to_y=to_y,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2)


class AppendPathSegArc(Packet):
    """ Add an arc segment to the path. """

    __slots__ = (
        "_center_x",  # float
        "_center_y",  # float
        "_radius_mm",  # float
        "_start_angle_rad",  # float
        "_sweep_rad",  # float
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
    )

    _center_x: float
    _center_y: float
    _radius_mm: float
    _start_angle_rad: float
    _sweep_rad: float
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float

    def __init__(self,
                 center_x: float = 0.0,
                 center_y: float = 0.0,
                 radius_mm: float = 0.0,
                 start_angle_rad: float = 0.0,
                 sweep_rad: float = 0.0,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3e)
        self.center_x = center_x
        self.center_y = center_y
        self.radius_mm = radius_mm
        self.start_angle_rad = start_angle_rad
        self.sweep_rad = sweep_rad
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2

    @property
    def center_x(self) -> float:
        """ float """
        return self._center_x

    @center_x.setter
    def center_x(self, value: float) -> None:
        self._center_x = validate_float("center_x", value)

    @property
    def center_y(self) -> float:
        """ float """
        return self._center_y

    @center_y.setter
    def center_y(self, value: float) -> None:
        self._center_y = validate_float("center_y", value)

    @property
    def radius_mm(self) -> float:
        """ float """
        return self._radius_mm

    @radius_mm.setter
    def radius_mm(self, value: float) -> None:
        self._radius_mm = validate_float("radius_mm", value)

    @property
    def start_angle_rad(self) -> float:
        """ float """
        return self._start_angle_rad

    @start_angle_rad.setter
    def start_angle_rad(self, value: float) -> None:
        self._start_angle_rad = validate_float("start_angle_rad", value)

    @property
    def sweep_rad(self) -> float:
        """ float """
        return self._sweep_rad

    @sweep_rad.setter
    def sweep_rad(self, value: float) -> None:
        self._sweep_rad = validate_float("sweep_rad", value)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "center_x={center_x}, " \
               "center_y={center_y}, " \
               "radius_mm={radius_mm}, " \
               "start_angle_rad={start_angle_rad}, " \
               "sweep_rad={sweep_rad}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2})".format(
                type=type(self).__name__,
                center_x=self._center_x,
                center_y=self._center_y,
                radius_mm=self._radius_mm,
                start_angle_rad=self._start_angle_rad,
                sweep_rad=self._sweep_rad,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._center_x, "f")
        writer.write(self._center_y, "f")
        writer.write(self._radius_mm, "f")
        writer.write(self._start_angle_rad, "f")
        writer.write(self._sweep_rad, "f")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        center_x = reader.read("f")
        center_y = reader.read("f")
        radius_mm = reader.read("f")
        start_angle_rad = reader.read("f")
        sweep_rad = reader.read("f")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        return cls(
            center_x=center_x,
            center_y=center_y,
            radius_mm=radius_mm,
            start_angle_rad=start_angle_rad,
            sweep_rad=sweep_rad,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2)


class AppendPathSegPointTurn(Packet):
    """ Add a turn in place to the path. """

    __slots__ = (
        "_x",  # float
        "_y",  # float
        "_angle_rad",  # float
        "_angle_tolerance_rad",  # float
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
        "_unknown",  # bool
    )

    _x: float
    _y: float
    _angle_rad: float
    _angle_tolerance_rad: float
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float
    _unknown: bool

    def __init__(self,
                 x: float = 0.0,
                 y: float = 0.0,
                 angle_rad: float = 0.0,
                 angle_tolerance_rad: float = 0.0,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0,
                 unknown: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3f)
        self.x = x
        self.y = y
        self.angle_rad = angle_rad
        self.angle_tolerance_rad = angle_tolerance_rad
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2
        self.unknown = unknown

    @property
    def x(self) -> float:
        """ float """
        return self._x

    @x.setter
    def x(self, value: float) -> None:
        self._x = validate_float("x", value)

    @property
    def y(self) -> float:
        """ float """
        return self._y

    @y.setter
    def y(self, value: float) -> None:
        self._y = validate_float("y", value)

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    @property
    def angle_tolerance_rad(self) -> float:
        """ float """
        return self._angle_tolerance_rad

    @angle_tolerance_rad.setter
    def angle_tolerance_rad(self, value: float) -> None:
        self._angle_tolerance_rad = validate_float("angle_tolerance_rad", value)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    @property
    def unknown(self) -> bool:
        """ bool """
        return self._unknown

    @unknown.setter
    def unknown(self, value: bool) -> None:
        self._unknown = validate_bool("unknown", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "x={x}, " \
               "y={y}, " \
               "angle_rad={angle_rad}, " \
               "angle_tolerance_rad={angle_tolerance_rad}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                x=self._x,
                y=self._y,
                angle_rad=self._angle_rad,
                angle_tolerance_rad=self._angle_tolerance_rad,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._x, "f")
        writer.write(self._y, "f")
        writer.write(self._angle_rad, "f")
        writer.write(self._angle_tolerance_rad, "f")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")
        writer.write(int(self._unknown), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        x = reader.read("f")
        y = reader.read("f")
        angle_rad = reader.read("f")
        angle_tolerance_rad = reader.read("f")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        unknown = bool(reader.read("b"))
        return cls(
            x=x,
            y=y,
            angle_rad=angle_rad,
            angle_tolerance_rad=angle_tolerance_rad,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2,
            unknown=unknown)


class TrimPath(Packet):
    """ Remove segments from the start and the end of the path. """

    __slots__ = (
        "_head",  # uint8
        "_tail",  # uint8
    )

    _head: int
    _tail: int

    def __init__(self,
                 head: int = 0,
                 tail: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x40)
        self.head = head
        self.tail = tail

    @property
    def head(self) -> int:
        """ uint8 """
        return self._head

    @head.setter
    def head(self, value: int) -> None:
        self._head = validate_integer("head", value, 0, 255)

    @property
    def tail(self) -> int:
        """ uint8 """
        return self._tail

    @tail.setter
    def tail(self, value: int) -> None:
        self._tail = validate_integer("tail", value, 0, 255)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "head={head}, " \
               "tail={tail})".format(
                type=type(self).__name__,
                head=self._head,
                tail=self._tail)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._head, "B")
        writer.write(self._tail, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        head = reader.read("B")
        tail = reader.read("B")
        return cls(
            head=head,
            tail=tail)


class ExecutePath(Packet):
    """ Start following the path. """

    __slots__ = (
        "_event_id",  # uint16
        "_unknown",  # bool
    )

    _event_id: int
    _unknown: bool

    def __init__(self,
                 event_id: int = 0,
                 unknown: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x41)
        # Reported in PathFollowingEvent.
        self.event_id = event_id
        self.unknown = unknown

    @property
    def event_id(self) -> int:
        """ uint16: Reported in PathFollowingEvent. """
        return self._event_id

    @event_id.setter
    def event_id(self, value: int) -> None:
        self._event_id = validate_integer("event_id", value, 0, 65535)

    @property
    def unknown(self) -> bool:
        """ bool """
        return self._unknown

    @unknown.setter
    def unknown(self, value: bool) -> None:
        self._unknown = validate_bool("unknown", value)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "event_id={event_id}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                event_id=self._event_id,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._event_id, "H")
        writer.write(int(self._unknown), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        event_id = reader.read("H")
        unknown = bool(reader.read("b"))
        return cls(
            event_id=event_id,
            unknown=unknown)


class SetOrigin(Packet):
    """ Set the pose origin. """

    __slots__ = (
        "_unknown0",  # uint32
        "_pose_frame_id",  # uint32
        "_pose_origin_id",  # uint32
        "_pose_x",  # float
        "_pose_y",  # float
        "_unknown5",  # uint32
    )

    _unknown0: int
    _pose_frame_id: int
    _pose_origin_id: int
    _pose_x: float
    _pose_y: float
    _unknown5: int

    def __init__(self,
                 unknown0: int = 0,
                 pose_frame_id: int = 0,
                 pose_origin_id: int = 1,
                 pose_x: float = 0.0,
                 pose_y: float = 0.0,
                 unknown5: int = 2147483648) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x45)
        self.unknown0 = unknown0
        self.pose_frame_id = pose_frame_id
        self.pose_origin_id = pose_origin_id
        self.pose_x = pose_x
        self.pose_y = pose_y
        self.unknown5 = unknown5

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def pose_frame_id(self) -> int:
        """ uint32 """
        return self._pose_frame_id

    @pose_frame_id.setter
    def pose_frame_id(self, value: int) -> None:
        self._pose_frame_id = validate_integer("pose_frame_id", value, 0, 4294967295)

    @property
    def pose_origin_id(self) -> int:
        """ uint32 """
        return self._pose_origin_id

    @pose_origin_id.setter
    def pose_origin_id(self, value: int) -> None:
        self._pose_origin_id = validate_integer("pose_origin_id", value, 0, 4294967295)

    @property
    def pose_x(self) -> float:
        """ float """
        return self._pose_x

    @pose_x.setter
    def pose_x(self, value: float) -> None:
        self._pose_x = validate_float("pose_x", value)

    @property
    def pose_y(self) -> float:
        """ float """
        return self._pose_y

    @pose_y.setter
    def pose_y(self, value: float) -> None:
        self._pose_y = validate_float("pose_y", value)

    @property
    def unknown5(self) -> int:
        """ uint32 """
        return self._unknown5

    @unknown5.setter
    def unknown5(self, value: int) -> None:
        self._unknown5 = validate_integer("unknown5", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "pose_frame_id={pose_frame_id}, " \
               "pose_origin_id={pose_origin_id}, " \
               "pose_x={pose_x}, " \
               "pose_y={pose_y}, " \
               "unknown5={unknown5})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                pose_frame_id=self._pose_frame_id,
                pose_origin_id=self._pose_origin_id,
                pose_x=self._pose_x,
                pose_y=self._pose_y,
                unknown5=self._unknown5)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._pose_frame_id, "L")
        writer.write(self._pose_origin_id, "L")
        writer.write(self._pose_x, "f")
        writer.write(self._pose_y, "f")
        writer.write(self._unknown5, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        pose_frame_id = reader.read("L")
        pose_origin_id = reader.read("L")
        pose_x = reader.read("f")
        pose_y = reader.read("f")
        unknown5 = reader.read("L")
        return cls(
            unknown0=unknown0,
            pose_frame_id=pose_frame_id,
            pose_origin_id=pose_origin_id,
            pose_x=pose_x,
            pose_y=pose_y,
            unknown5=unknown5)


class SyncTime(Packet):
    """ Synchronize the robot time. """

    __slots__ = (
        "_timestamp",  # uint32
        "_unknown",  # uint32
    )

    _timestamp: int
    _unknown: int

    def __init__(self,
                 timestamp: int = 0,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4b)
        self.timestamp = timestamp
        self.unknown = unknown

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def unknown(self) -> int:
        """ uint32 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._unknown, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        unknown = reader.read("L")
        return cls(
            timestamp=timestamp,
            unknown=unknown)


class EnableCamera(Packet):
    """ Enable or disable camera images. """

    __slots__ = (
        "_image_send_mode",  # ImageSendMode
        "_image_resolution",  # ImageResolution
    )

    _image_send_mode: ImageSendMode
    _image_resolution: ImageResolution

    def __init__(self,
                 image_send_mode: ImageSendMode | int = 1,
                 image_resolution: ImageResolution | int = 4) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4c)
        self.image_send_mode = ImageSendMode(image_send_mode)
        self.image_resolution = ImageResolution(image_resolution)

    @property
    def image_send_mode(self) -> ImageSendMode:
        """ ImageSendMode """
        return self._image_send_mode

    @image_send_mode.setter
    def image_send_mode(self, value: ImageSendMode) -> None:
        self._image_send_mode = value
        validate_integer("image_send_mode", value.value, -128, 127)

    @property
    def image_resolution(self) -> ImageResolution:
        """ ImageResolution """
        return self._image_resolution

    @image_resolution.setter
    def image_resolution(self, value: ImageResolution) -> None:
        self._image_resolution = value
        validate_integer("image_resolution", value.value, -128, 127)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "image_send_mode={image_send_mode}, " \
               "image_resolution={image_resolution})".format(
                type=type(self).__name__,
                image_send_mode=self._image_send_mode,
                image_resolution=self._image_resolution)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._image_send_mode.value, "b")
        writer.write(self._image_resolution.value, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        image_send_mode = reader.read("b")
        image_resolution = reader.read("b")
        return cls(
            image_send_mode=image_send_mode,
            image_resolution=image_resolution)


class SetCameraParams(Packet):
    """ Set the camera gain and exposure. """

    __slots__ = (
        "_gain",  # float
        "_exposure_ms",  # uint16
        "_auto_exposure_enabled",  # bool
    )

    _gain: float
    _exposure_ms: int
    _auto_exposure_enabled: bool

    def __init__(self,
                 gain: float = 0.0,
                 exposure_ms: int = 0,
                 auto_exposure_enabled: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x57)
        self.gain = gain
        self.exposure_ms = exposure_ms
        self.auto_exposure_enabled = auto_exposure_enabled

    @property
    def gain(self) -> float:
        """ float """
        return self._gain

    @gain.setter
    def gain(self, value: float) -> None:
        self._gain = validate_float("gain", value)

    @property
    def exposure_ms(self) -> int:
        """ uint16 """
        return self._exposure_ms

    @exposure_ms.setter
    def exposure_ms(self, value: int) -> None:
        self._exposure_ms = validate_integer("exposure_ms", value, 0, 65535)

    @property
    def auto_exposure_enabled(self) -> bool:
        """ bool """
        return self._auto_exposure_enabled

    @auto_exposure_enabled.setter
    def auto_exposure_enabled(self, value: bool) -> None:
        self._auto_exposure_enabled = validate_bool("auto_exposure_enabled", value)

    def __len__(self) -> int:
        return \
            4 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "gain={gain}, " \
               "exposure_ms={exposure_ms}, " \
               "auto_exposure_enabled={auto_exposure_enabled})".format(
                type=type(self).__name__,
                gain=self._gain,
                exposure_ms=self._exposure_ms,
                auto_exposure_enabled=self._auto_exposure_enabled)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._gain, "f")
        writer.write(self._exposure_ms, "H")
        writer.write(int(self._auto_exposure_enabled), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        gain = reader.read("f")
        exposure_ms = reader.read("H")
        auto_exposure_enabled = bool(reader.read("b"))
        return cls(
            gain=gain,
            exposure_ms=exposure_ms,
            auto_exposure_enabled=auto_exposure_enabled)


class StartMotorCalibration(Packet):
    """ Calibrate the head and lift motors. """

    __slots__ = (
        "_head",  # bool
        "_lift",  # bool
    )

    _head: bool
    _lift: bool

    def __init__(self,
                 head: bool = False,
                 lift: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x58)
        self.head = head
        self.lift = lift

    @property
    def head(self) -> bool:
        """ bool """
        return self._head

    @head.setter
    def head(self, value: bool) -> None:
        self._head = validate_bool("head", value)

    @property
    def lift(self) -> bool:
        """ bool """
        return self._lift

    @lift.setter
    def lift(self, value: bool) -> None:
        self._lift = validate_bool("lift", value)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "head={head}, " \
               "lift={lift})".format(
                type=type(self).__name__,
                head=self._head,
                lift=self._lift)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._head), "b")
        writer.write(int(self._lift), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        head = bool(reader.read("b"))
        lift = bool(reader.read("b"))
        return cls(
            head=head,
            lift=lift)


class EnableStopOnCliff(Packet):
    """ Enable or disable stopping at cliffs. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x60)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class SetRobotVolume(Packet):
    """ Set the speaker volume. """

    __slots__ = (
        "_level",  # uint16
    )

    _level: int

    def __init__(self,
                 level: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x64)
        # 0-65535.
        self.level = level

    @property
    def level(self) -> int:
        """ uint16: 0-65535. """
        return self._level

    @level.setter
    def level(self, value: int) -> None:
        self._level = validate_integer("level", value, 0, 65535)

    def __len__(self) -> int:
        return \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "level={level})".format(
                type=type(self).__name__,
                level=self._level)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._level, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        level = reader.read("H")
        return cls(
            level=level)


class EnableColorImages(Packet):
    """ Enable color camera images instead of grayscale. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x66)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class NvStorageOp(Packet):
    """ Read, write or erase non-volatile storage. The robot replies with NvStorageOpResult. """

    __slots__ = (
        "_tag",  # NvEntryTag
        "_length",  # int32
        "_op",  # NvOperation
        "_unknown",  # uint8
        "_data",  # uint8[uint16]
    )

    _tag: NvEntryTag
    _length: int
    _op: NvOperation
    _unknown: int
    _data: Sequence[int]

    def __init__(self,
                 tag: NvEntryTag | int = 4294967295,
                 length: int = 0,
                 op: NvOperation | int = 0,
                 unknown: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x81)
        self.tag = NvEntryTag(tag)
        self.length = length
        self.op = NvOperation(op)
        self.unknown = unknown
        self.data = data

    @property
    def tag(self) -> NvEntryTag:
        """ NvEntryTag """
        return self._tag

    @tag.setter
    def tag(self, value: NvEntryTag) -> None:
        self._tag = value
        validate_integer("tag", value.value, 0, 4294967295)

    @property
    def length(self) -> int:
        """ int32 """
        return self._length

    @length.setter
    def length(self, value: int) -> None:
        self._length = validate_integer("length", value, -2147483648, 2147483647)

    @property
    def op(self) -> NvOperation:
        """ NvOperation """
        return self._op

    @op.setter
    def op(self, value: NvOperation) -> None:
        self._op = value
        validate_integer("op", value.value, 0, 255)

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1 + \
            get_varray_size(self._data, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "tag={tag}, " \
               "length={length}, " \
               "op={op}, " \
               "unknown={unknown}, " \
               "data={data})".format(
                type=type(self).__name__,
                tag=self._tag,
                length=self._length,
                op=self._op,
                unknown=self._unknown,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._tag.value, "L")
        writer.write(self._length, "l")
        writer.write(self._op.value, "B")
        writer.write(self._unknown, "B")
        writer.write_varray(self._data, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        tag = reader.read("L")
        length = reader.read("l")
        op = reader.read("B")
        unknown = reader.read("B")
        data = reader.read_varray("B", "H")
        return cls(
            tag=tag,
            length=length,
            op=op,
            unknown=unknown,
            data=data)


class AbortAnimation(Packet):
    """ Clear the animation buffer. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x8d)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class OutputAudio(Packet):
    """ One animation frame with audio. See docs/audio.md. """

    __slots__ = (
        "_samples",  # uint8[744]
    )

    _samples: Sequence[int]

    def __init__(self,
                 samples: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x8e)
        # 744 samples at 22,320 Hz.
        self.samples = samples

    @property
    def samples(self) -> Sequence[int]:
        """ uint8[744]: 744 samples at 22,320 Hz. """
        return self._samples

    @samples.setter
    def samples(self, value: Sequence[int]) -> None:
        self._samples = validate_farray(
            "samples", value, 744, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            744

    def __repr__(self) -> str:
        return "{type}(" \
               "samples={samples})".format(
                type=type(self).__name__,
                samples=self._samples)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._samples, "B", 744)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        samples = reader.read_farray("B", 744)
        return cls(
            samples=samples)


class OutputSilence(Packet):
    """ One animation frame without audio. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x8f)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class RecordHeading(Packet):
    """ Record the current heading for TurnToRecordedHeading. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x91)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class TurnToRecordedHeading(Packet):
    """ Turn to a heading relative to the recorded heading. """

    __slots__ = (
        "_offset_deg",  # int16
        "_speed_deg_per_sec",  # int16
        "_accel_deg_per_sec_2",  # int16
        "_decel_deg_per_sec_2",  # int16
        "_tolerance_deg",  # uint16
        "_num_half_revs",  # uint16
        "_use_shortest_dir",  # bool
    )

    _offset_deg: int
    _speed_deg_per_sec: int
    _accel_deg_per_sec_2: int
    _decel_deg_per_sec_2: int
    _tolerance_deg: int
    _num_half_revs: int
    _use_shortest_dir: bool

    def __init__(self,
                 offset_deg: int = 0,
                 speed_deg_per_sec: int = 0,
                 accel_deg_per_sec_2: int = 1000,
                 decel_deg_per_sec_2: int = 1000,
                 tolerance_deg: int = 2,
                 num_half_revs: int = 0,
                 use_shortest_dir: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x92)
        # Added to the recorded heading.
        self.offset_deg = offset_deg
        self.speed_deg_per_sec = speed_deg_per_sec
        self.accel_deg_per_sec_2 = accel_deg_per_sec_2
        self.decel_deg_per_sec_2 = decel_deg_per_sec_2
        self.tolerance_deg = tolerance_deg
        self.num_half_revs = num_half_revs
        self.use_shortest_dir = use_shortest_dir

    @property
    def offset_deg(self) -> int:
        """ int16: Added to the recorded heading. """
        return self._offset_deg

    @offset_deg.setter
    def offset_deg(self, value: int) -> None:
        self._offset_deg = validate_integer("offset_deg", value, -32768, 32767)

    @property
    def speed_deg_per_sec(self) -> int:
        """ int16 """
        return self._speed_deg_per_sec

    @speed_deg_per_sec.setter
    def speed_deg_per_sec(self, value: int) -> None:
        self._speed_deg_per_sec = validate_integer("speed_deg_per_sec", value, -32768, 32767)

    @property
    def accel_deg_per_sec_2(self) -> int:
        """ int16 """
        return self._accel_deg_per_sec_2

    @accel_deg_per_sec_2.setter
    def accel_deg_per_sec_2(self, value: int) -> None:
        self._accel_deg_per_sec_2 = validate_integer("accel_deg_per_sec_2", value, -32768, 32767)

    @property
    def decel_deg_per_sec_2(self) -> int:
        """ int16 """
        return self._decel_deg_per_sec_2

    @decel_deg_per_sec_2.setter
    def decel_deg_per_sec_2(self, value: int) -> None:
        self._decel_deg_per_sec_2 = validate_integer("decel_deg_per_sec_2", value, -32768, 32767)

    @property
    def tolerance_deg(self) -> int:
        """ uint16 """
        return self._tolerance_deg

    @tolerance_deg.setter
    def tolerance_deg(self, value: int) -> None:
        self._tolerance_deg = validate_integer("tolerance_deg", value, 0, 65535)

    @property
    def num_half_revs(self) -> int:
        """ uint16 """
        return self._num_half_revs

    @num_half_revs.setter
    def num_half_revs(self, value: int) -> None:
        self._num_half_revs = validate_integer("num_half_revs", value, 0, 65535)

    @property
    def use_shortest_dir(self) -> bool:
        """ bool """
        return self._use_shortest_dir

    @use_shortest_dir.setter
    def use_shortest_dir(self, value: bool) -> None:
        self._use_shortest_dir = validate_bool("use_shortest_dir", value)

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            2 + \
            2 + \
            2 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "offset_deg={offset_deg}, " \
               "speed_deg_per_sec={speed_deg_per_sec}, " \
               "accel_deg_per_sec_2={accel_deg_per_sec_2}, " \
               "decel_deg_per_sec_2={decel_deg_per_sec_2}, " \
               "tolerance_deg={tolerance_deg}, " \
               "num_half_revs={num_half_revs}, " \
               "use_shortest_dir={use_shortest_dir})".format(
                type=type(self).__name__,
                offset_deg=self._offset_deg,
                speed_deg_per_sec=self._speed_deg_per_sec,
                accel_deg_per_sec_2=self._accel_deg_per_sec_2,
                decel_deg_per_sec_2=self._decel_deg_per_sec_2,
                tolerance_deg=self._tolerance_deg,
                num_half_revs=self._num_half_revs,
                use_shortest_dir=self._use_shortest_dir)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._offset_deg, "h")
        writer.write(self._speed_deg_per_sec, "h")
        writer.write(self._accel_deg_per_sec_2, "h")
        writer.write(self._decel_deg_per_sec_2, "h")
        writer.write(self._tolerance_deg, "H")
        writer.write(self._num_half_revs, "H")
        writer.write(int(self._use_shortest_dir), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        offset_deg = reader.read("h")
        speed_deg_per_sec = reader.read("h")
        accel_deg_per_sec_2 = reader.read("h")
        decel_deg_per_sec_2 = reader.read("h")
        tolerance_deg = reader.read("H")
        num_half_revs = reader.read("H")
        use_shortest_dir = bool(reader.read("b"))
        return cls(
            offset_deg=offset_deg,
            speed_deg_per_sec=speed_deg_per_sec,
            accel_deg_per_sec_2=accel_deg_per_sec_2,
            decel_deg_per_sec_2=decel_deg_per_sec_2,
            tolerance_deg=tolerance_deg,
            num_half_revs=num_half_revs,
            use_shortest_dir=use_shortest_dir)


class AnimHead(Packet):
    """ Move the head to an angle over a duration, in an animation. """

    __slots__ = (
        "_duration_ms",  # uint16
        "_angle_deg",  # int8
    )

    _duration_ms: int
    _angle_deg: int

    def __init__(self,
                 duration_ms: int = 0,
                 angle_deg: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x93)
        self.duration_ms = duration_ms
        self.angle_deg = angle_deg

    @property
    def duration_ms(self) -> int:
        """ uint16 """
        return self._duration_ms

    @duration_ms.setter
    def duration_ms(self, value: int) -> None:
        self._duration_ms = validate_integer("duration_ms", value, 0, 65535)

    @property
    def angle_deg(self) -> int:
        """ int8 """
        return self._angle_deg

    @angle_deg.setter
    def angle_deg(self, value: int) -> None:
        self._angle_deg = validate_integer("angle_deg", value, -128, 127)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "duration_ms={duration_ms}, " \
               "angle_deg={angle_deg})".format(
                type=type(self).__name__,
                duration_ms=self._duration_ms,
                angle_deg=self._angle_deg)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._duration_ms, "H")
        writer.write(self._angle_deg, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        duration_ms = reader.read("H")
        angle_deg = reader.read("b")
        return cls(
            duration_ms=duration_ms,
            angle_deg=angle_deg)


class AnimLift(Packet):
    """ Move the lift to a height over a duration, in an animation. """

    __slots__ = (
        "_duration_ms",  # uint16
        "_height_mm",  # uint8
    )

    _duration_ms: int
    _height_mm: int

    def __init__(self,
                 duration_ms: int = 0,
                 height_mm: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x94)
        self.duration_ms = duration_ms
        self.height_mm = height_mm

    @property
    def duration_ms(self) -> int:
        """ uint16 """
        return self._duration_ms

    @duration_ms.setter
    def duration_ms(self, value: int) -> None:
        self._duration_ms = validate_integer("duration_ms", value, 0, 65535)

    @property
    def height_mm(self) -> int:
        """ uint8 """
        return self._height_mm

    @height_mm.setter
    def height_mm(self, value: int) -> None:
        self._height_mm = validate_integer("height_mm", value, 0, 255)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "duration_ms={duration_ms}, " \
               "height_mm={height_mm})".format(
                type=type(self).__name__,
                duration_ms=self._duration_ms,
                height_mm=self._height_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._duration_ms, "H")
        writer.write(self._height_mm, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        duration_ms = reader.read("H")
        height_mm = reader.read("B")
        return cls(
            duration_ms=duration_ms,
            height_mm=height_mm)


class DisplayImage(Packet):
    """ Show a 128x32 run-length encoded image on the display. """

    __slots__ = (
        "_image",  # uint8[uint16]
    )

    _image: Sequence[int]

    def __init__(self,
                 image: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x97)
        self.image = image

    @property
    def image(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._image

    @image.setter
    def image(self, value: Sequence[int]) -> None:
        self._image = validate_varray(
            "image", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            get_varray_size(self._image, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "image={image})".format(
                type=type(self).__name__,
                image=self._image)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_varray(self._image, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        image = reader.read_varray("B", "H")
        return cls(
            image=image)


class AnimBackpackLights(Packet):
    """ Set the backpack lights, in an animation. """

    __slots__ = (
        "_colors",  # uint16[5]
    )

    _colors: Sequence[int]

    def __init__(self,
                 colors: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x98)
        # Left, front, middle, back, and right.
        self.colors = colors

    @property
    def colors(self) -> Sequence[int]:
        """ uint16[5]: Left, front, middle, back, and right. """
        return self._colors

    @colors.setter
    def colors(self, value: Sequence[int]) -> None:
        self._colors = validate_farray(
            "colors", value, 5, lambda name, value_inner: validate_integer(name, value_inner, 0, 65535))

    def __len__(self) -> int:
        return \
            10

    def __repr__(self) -> str:
        return "{type}(" \
               "colors={colors})".format(
                type=type(self).__name__,
                colors=self._colors)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._colors, "H", 5)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        colors = reader.read_farray("H", 5)
        return cls(
            colors=colors)


class AnimBody(Packet):
    """ Drive along an arc, or turn in place, in an animation. """

    __slots__ = (
        "_speed",  # int16
        "_radius_mm",  # int16
    )

    _speed: int
    _radius_mm: int

    def __init__(self,
                 speed: int = 0,
                 radius_mm: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x99)
        # Speed in mm/s, or degrees per second when turning in place.
        self.speed = speed
        # 0 turns in place. 32767 drives straight.
        self.radius_mm = radius_mm

    @property
    def speed(self) -> int:
        """ int16: Speed in mm/s, or degrees per second when turning in place. """
        return self._speed

    @speed.setter
    def speed(self, value: int) -> None:
        self._speed = validate_integer("speed", value, -32768, 32767)

    @property
    def radius_mm(self) -> int:
        """ int16: 0 turns in place. 32767 drives straight. """
        return self._radius_mm

    @radius_mm.setter
    def radius_mm(self, value: int) -> None:
        self._radius_mm = validate_integer("radius_mm", value, -32768, 32767)

    def __len__(self) -> int:
        return \
            2 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "speed={speed}, " \
               "radius_mm={radius_mm})".format(
                type=type(self).__name__,
                speed=self._speed,
                radius_mm=self._radius_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed, "h")
        writer.write(self._radius_mm, "h")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed = reader.read("h")
        radius_mm = reader.read("h")
        return cls(
            speed=speed,
            radius_mm=radius_mm)


class EndAnimation(Packet):
    """ End the active animation tracks and stop body motion. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x9a)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class StartAnimation(Packet):
    """ Start an animation. The robot replies with AnimationStarted. """

    __slots__ = (
        "_anim_id",  # uint8
    )

    _anim_id: int

    def __init__(self,
                 anim_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x9b)
        self.anim_id = anim_id

    @property
    def anim_id(self) -> int:
        """ uint8 """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "anim_id={anim_id})".format(
                type=type(self).__name__,
                anim_id=self._anim_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._anim_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        anim_id = reader.read("B")
        return cls(
            anim_id=anim_id)


class InitAnimController(Packet):
    """ Initialize the animation controller. The robot then sends AnimationState events. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x9f)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class ShutdownRobot(Packet):
    """ Turn the robot off. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa9)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class WifiOff(Packet):
    """ Command 0xae. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xae)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class FirmwareUpdate(Packet):
    """ Firmware update chunk. """

    __slots__ = (
        "_chunk_id",  # uint16
        "_data",  # uint8[1024]
    )

    _chunk_id: int
    _data: Sequence[int]

    def __init__(self,
                 chunk_id: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xaf)
        self.chunk_id = chunk_id
        self.data = data

    @property
    def chunk_id(self) -> int:
        """ uint16 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 65535)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[1024] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_farray(
            "data", value, 1024, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            2 + \
            1024

    def __repr__(self) -> str:
        return "{type}(" \
               "chunk_id={chunk_id}, " \
               "data={data})".format(
                type=type(self).__name__,
                chunk_id=self._chunk_id,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._chunk_id, "H")
        writer.write_farray(self._data, "B", 1024)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        chunk_id = reader.read("H")
        data = reader.read_farray("B", 1024)
        return cls(
            chunk_id=chunk_id,
            data=data)


class DebugData(Packet):
    """ Robot log message. """

    __slots__ = (
        "_format_id",  # uint16
        "_unused",  # uint16
        "_name_id",  # uint16
        "_level",  # int8
        "_args",  # uint32[uint8]
    )

    _format_id: int
    _unused: int
    _name_id: int
    _level: int
    _args: Sequence[int]

    def __init__(self,
                 format_id: int = 0,
                 unused: int = 0,
                 name_id: int = 0,
                 level: int = 0,
                 args: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb0)
        # AnkiLogStringTables.json formatTable key.
        self.format_id = format_id
        # Always 0.
        self.unused = unused
        # AnkiLogStringTables.json nameTable key.
        self.name_id = name_id
        # Log level. Observed: -1, 1, 2, 3, 5.
        self.level = level
        self.args = args

    @property
    def format_id(self) -> int:
        """ uint16: AnkiLogStringTables.json formatTable key. """
        return self._format_id

    @format_id.setter
    def format_id(self, value: int) -> None:
        self._format_id = validate_integer("format_id", value, 0, 65535)

    @property
    def unused(self) -> int:
        """ uint16: Always 0. """
        return self._unused

    @unused.setter
    def unused(self, value: int) -> None:
        self._unused = validate_integer("unused", value, 0, 65535)

    @property
    def name_id(self) -> int:
        """ uint16: AnkiLogStringTables.json nameTable key. """
        return self._name_id

    @name_id.setter
    def name_id(self, value: int) -> None:
        self._name_id = validate_integer("name_id", value, 0, 65535)

    @property
    def level(self) -> int:
        """ int8: Log level. Observed: -1, 1, 2, 3, 5. """
        return self._level

    @level.setter
    def level(self, value: int) -> None:
        self._level = validate_integer("level", value, -128, 127)

    @property
    def args(self) -> Sequence[int]:
        """ uint32[uint8] """
        return self._args

    @args.setter
    def args(self, value: Sequence[int]) -> None:
        self._args = validate_varray(
            "args", value, 255, lambda name, value_inner: validate_integer(name, value_inner, 0, 4294967295))

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            2 + \
            1 + \
            get_varray_size(self._args, 'B', 'L')

    def __repr__(self) -> str:
        return "{type}(" \
               "format_id={format_id}, " \
               "unused={unused}, " \
               "name_id={name_id}, " \
               "level={level}, " \
               "args={args})".format(
                type=type(self).__name__,
                format_id=self._format_id,
                unused=self._unused,
                name_id=self._name_id,
                level=self._level,
                args=self._args)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._format_id, "H")
        writer.write(self._unused, "H")
        writer.write(self._name_id, "H")
        writer.write(self._level, "b")
        writer.write_varray(self._args, "L", "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        format_id = reader.read("H")
        unused = reader.read("H")
        name_id = reader.read("H")
        level = reader.read("b")
        args = reader.read_varray("L", "B")
        return cls(
            format_id=format_id,
            unused=unused,
            name_id=name_id,
            level=level,
            args=args)


class ObjectMoved(Packet):
    """ An object started moving. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_active_accel_x",  # float
        "_active_accel_y",  # float
        "_active_accel_z",  # float
        "_axis_of_accel",  # UpAxis
    )

    _timestamp: int
    _object_id: int
    _active_accel_x: float
    _active_accel_y: float
    _active_accel_z: float
    _axis_of_accel: UpAxis

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 active_accel_x: float = 0.0,
                 active_accel_y: float = 0.0,
                 active_accel_z: float = 0.0,
                 axis_of_accel: UpAxis | int = 7) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb4)
        self.timestamp = timestamp
        self.object_id = object_id
        self.active_accel_x = active_accel_x
        self.active_accel_y = active_accel_y
        self.active_accel_z = active_accel_z
        self.axis_of_accel = UpAxis(axis_of_accel)

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def active_accel_x(self) -> float:
        """ float """
        return self._active_accel_x

    @active_accel_x.setter
    def active_accel_x(self, value: float) -> None:
        self._active_accel_x = validate_float("active_accel_x", value)

    @property
    def active_accel_y(self) -> float:
        """ float """
        return self._active_accel_y

    @active_accel_y.setter
    def active_accel_y(self, value: float) -> None:
        self._active_accel_y = validate_float("active_accel_y", value)

    @property
    def active_accel_z(self) -> float:
        """ float """
        return self._active_accel_z

    @active_accel_z.setter
    def active_accel_z(self, value: float) -> None:
        self._active_accel_z = validate_float("active_accel_z", value)

    @property
    def axis_of_accel(self) -> UpAxis:
        """ UpAxis """
        return self._axis_of_accel

    @axis_of_accel.setter
    def axis_of_accel(self, value: UpAxis) -> None:
        self._axis_of_accel = value
        validate_integer("axis_of_accel", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "active_accel_x={active_accel_x}, " \
               "active_accel_y={active_accel_y}, " \
               "active_accel_z={active_accel_z}, " \
               "axis_of_accel={axis_of_accel})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                active_accel_x=self._active_accel_x,
                active_accel_y=self._active_accel_y,
                active_accel_z=self._active_accel_z,
                axis_of_accel=self._axis_of_accel)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._active_accel_x, "f")
        writer.write(self._active_accel_y, "f")
        writer.write(self._active_accel_z, "f")
        writer.write(self._axis_of_accel.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        active_accel_x = reader.read("f")
        active_accel_y = reader.read("f")
        active_accel_z = reader.read("f")
        axis_of_accel = reader.read("B")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            active_accel_x=active_accel_x,
            active_accel_y=active_accel_y,
            active_accel_z=active_accel_z,
            axis_of_accel=axis_of_accel)


class ObjectStoppedMoving(Packet):
    """ An object stopped moving. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
    )

    _timestamp: int
    _object_id: int

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb5)
        self.timestamp = timestamp
        self.object_id = object_id

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        return cls(
            timestamp=timestamp,
            object_id=object_id)


class ObjectTapped(Packet):
    """ An object was tapped. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_num_taps",  # uint8
        "_tap_time",  # uint8
        "_tap_neg",  # int8
        "_tap_pos",  # int8
    )

    _timestamp: int
    _object_id: int
    _num_taps: int
    _tap_time: int
    _tap_neg: int
    _tap_pos: int

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 num_taps: int = 0,
                 tap_time: int = 0,
                 tap_neg: int = 0,
                 tap_pos: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb6)
        self.timestamp = timestamp
        self.object_id = object_id
        self.num_taps = num_taps
        self.tap_time = tap_time
        self.tap_neg = tap_neg
        self.tap_pos = tap_pos

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def num_taps(self) -> int:
        """ uint8 """
        return self._num_taps

    @num_taps.setter
    def num_taps(self, value: int) -> None:
        self._num_taps = validate_integer("num_taps", value, 0, 255)

    @property
    def tap_time(self) -> int:
        """ uint8 """
        return self._tap_time

    @tap_time.setter
    def tap_time(self, value: int) -> None:
        self._tap_time = validate_integer("tap_time", value, 0, 255)

    @property
    def tap_neg(self) -> int:
        """ int8 """
        return self._tap_neg

    @tap_neg.setter
    def tap_neg(self, value: int) -> None:
        self._tap_neg = validate_integer("tap_neg", value, -128, 127)

    @property
    def tap_pos(self) -> int:
        """ int8 """
        return self._tap_pos

    @tap_pos.setter
    def tap_pos(self, value: int) -> None:
        self._tap_pos = validate_integer("tap_pos", value, -128, 127)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "num_taps={num_taps}, " \
               "tap_time={tap_time}, " \
               "tap_neg={tap_neg}, " \
               "tap_pos={tap_pos})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                num_taps=self._num_taps,
                tap_time=self._tap_time,
                tap_neg=self._tap_neg,
                tap_pos=self._tap_pos)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._num_taps, "B")
        writer.write(self._tap_time, "B")
        writer.write(self._tap_neg, "b")
        writer.write(self._tap_pos, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        num_taps = reader.read("B")
        tap_time = reader.read("B")
        tap_neg = reader.read("b")
        tap_pos = reader.read("b")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            num_taps=num_taps,
            tap_time=tap_time,
            tap_neg=tap_neg,
            tap_pos=tap_pos)


class ObjectTapFiltered(Packet):
    """ Command 0xb9. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_time",  # uint8
        "_intensity",  # uint8
    )

    _timestamp: int
    _object_id: int
    _time: int
    _intensity: int

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 time: int = 0,
                 intensity: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb9)
        self.timestamp = timestamp
        self.object_id = object_id
        self.time = time
        self.intensity = intensity

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def time(self) -> int:
        """ uint8 """
        return self._time

    @time.setter
    def time(self, value: int) -> None:
        self._time = validate_integer("time", value, 0, 255)

    @property
    def intensity(self) -> int:
        """ uint8 """
        return self._intensity

    @intensity.setter
    def intensity(self, value: int) -> None:
        self._intensity = validate_integer("intensity", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "time={time}, " \
               "intensity={intensity})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                time=self._time,
                intensity=self._intensity)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._time, "B")
        writer.write(self._intensity, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        time = reader.read("B")
        intensity = reader.read("B")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            time=time,
            intensity=intensity)


class AcknowledgeAction(Packet):
    """ Acknowledges a motion command with an action ID. """

    __slots__ = (
        "_action_id",  # uint8
    )

    _action_id: int

    def __init__(self,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc4)
        self.action_id = action_id

    @property
    def action_id(self) -> int:
        """ uint8 """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "action_id={action_id})".format(
                type=type(self).__name__,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        action_id = reader.read("B")
        return cls(
            action_id=action_id)


class RobotDelocalized(Packet):
    """ The robot lost track of its position. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc2)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class RobotPoked(Packet):
    """ The robot was poked. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc3)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class PathFollowingEvent(Packet):
    """ Path following started, was interrupted or completed. """

    __slots__ = (
        "_event_id",  # uint16
        "_event_type",  # PathEventType
    )

    _event_id: int
    _event_type: PathEventType

    def __init__(self,
                 event_id: int = 0,
                 event_type: PathEventType | int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc6)
        self.event_id = event_id
        self.event_type = PathEventType(event_type)

    @property
    def event_id(self) -> int:
        """ uint16 """
        return self._event_id

    @event_id.setter
    def event_id(self, value: int) -> None:
        self._event_id = validate_integer("event_id", value, 0, 65535)

    @property
    def event_type(self) -> PathEventType:
        """ PathEventType """
        return self._event_type

    @event_type.setter
    def event_type(self, value: PathEventType) -> None:
        self._event_type = value
        validate_integer("event_type", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "event_id={event_id}, " \
               "event_type={event_type})".format(
                type=type(self).__name__,
                event_id=self._event_id,
                event_type=self._event_type)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._event_id, "H")
        writer.write(self._event_type.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        event_id = reader.read("H")
        event_type = reader.read("B")
        return cls(
            event_id=event_id,
            event_type=event_type)


class HardwareInfo(Packet):
    """ Head hardware information, sent on connection. """

    __slots__ = (
        "_serial_number_head",  # uint32
        "_unknown1",  # uint8
        "_unknown2",  # uint8
    )

    _serial_number_head: int
    _unknown1: int
    _unknown2: int

    def __init__(self,
                 serial_number_head: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc9)
        # Head serial number.
        self.serial_number_head = serial_number_head
        self.unknown1 = unknown1
        self.unknown2 = unknown2

    @property
    def serial_number_head(self) -> int:
        """ uint32: Head serial number. """
        return self._serial_number_head

    @serial_number_head.setter
    def serial_number_head(self, value: int) -> None:
        self._serial_number_head = validate_integer("serial_number_head", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ uint8 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, 0, 255)

    @property
    def unknown2(self) -> int:
        """ uint8 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "serial_number_head={serial_number_head}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2})".format(
                type=type(self).__name__,
                serial_number_head=self._serial_number_head,
                unknown1=self._unknown1,
                unknown2=self._unknown2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._serial_number_head, "L")
        writer.write(self._unknown1, "B")
        writer.write(self._unknown2, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        serial_number_head = reader.read("L")
        unknown1 = reader.read("B")
        unknown2 = reader.read("B")
        return cls(
            serial_number_head=serial_number_head,
            unknown1=unknown1,
            unknown2=unknown2)


class AnimationStarted(Packet):
    """ An animation started. """

    __slots__ = (
        "_anim_id",  # uint8
    )

    _anim_id: int

    def __init__(self,
                 anim_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xca)
        self.anim_id = anim_id

    @property
    def anim_id(self) -> int:
        """ uint8 """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "anim_id={anim_id})".format(
                type=type(self).__name__,
                anim_id=self._anim_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._anim_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        anim_id = reader.read("B")
        return cls(
            anim_id=anim_id)


class AnimationEnded(Packet):
    """ An animation ended. """

    __slots__ = (
        "_anim_id",  # uint8
    )

    _anim_id: int

    def __init__(self,
                 anim_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xcb)
        self.anim_id = anim_id

    @property
    def anim_id(self) -> int:
        """ uint8 """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "anim_id={anim_id})".format(
                type=type(self).__name__,
                anim_id=self._anim_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._anim_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        anim_id = reader.read("B")
        return cls(
            anim_id=anim_id)


class NvStorageOpResult(Packet):
    """ Result of an NvStorageOp. """

    __slots__ = (
        "_tag",  # NvEntryTag
        "_length",  # int32
        "_op",  # NvOperation
        "_result",  # NvResult
        "_data",  # uint8[uint16]
    )

    _tag: NvEntryTag
    _length: int
    _op: NvOperation
    _result: NvResult
    _data: Sequence[int]

    def __init__(self,
                 tag: NvEntryTag | int = 4294967295,
                 length: int = 0,
                 op: NvOperation | int = 0,
                 result: NvResult | int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xcd)
        self.tag = NvEntryTag(tag)
        self.length = length
        self.op = NvOperation(op)
        self.result = NvResult(result)
        self.data = data

    @property
    def tag(self) -> NvEntryTag:
        """ NvEntryTag """
        return self._tag

    @tag.setter
    def tag(self, value: NvEntryTag) -> None:
        self._tag = value
        validate_integer("tag", value.value, 0, 4294967295)

    @property
    def length(self) -> int:
        """ int32 """
        return self._length

    @length.setter
    def length(self, value: int) -> None:
        self._length = validate_integer("length", value, -2147483648, 2147483647)

    @property
    def op(self) -> NvOperation:
        """ NvOperation """
        return self._op

    @op.setter
    def op(self, value: NvOperation) -> None:
        self._op = value
        validate_integer("op", value.value, 0, 255)

    @property
    def result(self) -> NvResult:
        """ NvResult """
        return self._result

    @result.setter
    def result(self, value: NvResult) -> None:
        self._result = value
        validate_integer("result", value.value, -128, 127)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1 + \
            get_varray_size(self._data, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "tag={tag}, " \
               "length={length}, " \
               "op={op}, " \
               "result={result}, " \
               "data={data})".format(
                type=type(self).__name__,
                tag=self._tag,
                length=self._length,
                op=self._op,
                result=self._result,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._tag.value, "L")
        writer.write(self._length, "l")
        writer.write(self._op.value, "B")
        writer.write(self._result.value, "b")
        writer.write_varray(self._data, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        tag = reader.read("L")
        length = reader.read("l")
        op = reader.read("B")
        result = reader.read("b")
        data = reader.read_varray("B", "H")
        return cls(
            tag=tag,
            length=length,
            op=op,
            result=result,
            data=data)


class ObjectPowerLevel(Packet):
    """ Object battery level. """

    __slots__ = (
        "_object_id",  # uint32
        "_missed_packets",  # uint32
        "_battery_level",  # uint8
    )

    _object_id: int
    _missed_packets: int
    _battery_level: int

    def __init__(self,
                 object_id: int = 0,
                 missed_packets: int = 0,
                 battery_level: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xce)
        self.object_id = object_id
        self.missed_packets = missed_packets
        self.battery_level = battery_level

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def missed_packets(self) -> int:
        """ uint32 """
        return self._missed_packets

    @missed_packets.setter
    def missed_packets(self, value: int) -> None:
        self._missed_packets = validate_integer("missed_packets", value, 0, 4294967295)

    @property
    def battery_level(self) -> int:
        """ uint8 """
        return self._battery_level

    @battery_level.setter
    def battery_level(self, value: int) -> None:
        self._battery_level = validate_integer("battery_level", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "missed_packets={missed_packets}, " \
               "battery_level={battery_level})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                missed_packets=self._missed_packets,
                battery_level=self._battery_level)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._missed_packets, "L")
        writer.write(self._battery_level, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        missed_packets = reader.read("L")
        battery_level = reader.read("B")
        return cls(
            object_id=object_id,
            missed_packets=missed_packets,
            battery_level=battery_level)


class ObjectConnectionState(Packet):
    """ An object connected or disconnected. """

    __slots__ = (
        "_object_id",  # uint32
        "_factory_id",  # uint32
        "_object_type",  # ObjectType
        "_connected",  # bool
    )

    _object_id: int
    _factory_id: int
    _object_type: ObjectType
    _connected: bool

    def __init__(self,
                 object_id: int = 0,
                 factory_id: int = 0,
                 object_type: ObjectType | int = -1,
                 connected: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd0)
        self.object_id = object_id
        self.factory_id = factory_id
        self.object_type = ObjectType(object_type)
        self.connected = connected

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def factory_id(self) -> int:
        """ uint32 """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_type(self) -> ObjectType:
        """ ObjectType """
        return self._object_type

    @object_type.setter
    def object_type(self, value: ObjectType) -> None:
        self._object_type = value
        validate_integer("object_type", value.value, -2147483648, 2147483647)

    @property
    def connected(self) -> bool:
        """ bool """
        return self._connected

    @connected.setter
    def connected(self, value: bool) -> None:
        self._connected = validate_bool("connected", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "factory_id={factory_id}, " \
               "object_type={object_type}, " \
               "connected={connected})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                factory_id=self._factory_id,
                object_type=self._object_type,
                connected=self._connected)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._factory_id, "L")
        writer.write(self._object_type.value, "l")
        writer.write(int(self._connected), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        factory_id = reader.read("L")
        object_type = reader.read("l")
        connected = bool(reader.read("b"))
        return cls(
            object_id=object_id,
            factory_id=factory_id,
            object_type=object_type,
            connected=connected)


class MotorCalibration(Packet):
    """ Motor calibration started or finished. """

    __slots__ = (
        "_motor_id",  # MotorID
        "_calib_started",  # bool
        "_auto_started",  # bool
    )

    _motor_id: MotorID
    _calib_started: bool
    _auto_started: bool

    def __init__(self,
                 motor_id: MotorID | int = 0,
                 calib_started: bool = False,
                 auto_started: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd1)
        self.motor_id = MotorID(motor_id)
        self.calib_started = calib_started
        self.auto_started = auto_started

    @property
    def motor_id(self) -> MotorID:
        """ MotorID """
        return self._motor_id

    @motor_id.setter
    def motor_id(self, value: MotorID) -> None:
        self._motor_id = value
        validate_integer("motor_id", value.value, 0, 255)

    @property
    def calib_started(self) -> bool:
        """ bool """
        return self._calib_started

    @calib_started.setter
    def calib_started(self, value: bool) -> None:
        self._calib_started = validate_bool("calib_started", value)

    @property
    def auto_started(self) -> bool:
        """ bool """
        return self._auto_started

    @auto_started.setter
    def auto_started(self, value: bool) -> None:
        self._auto_started = validate_bool("auto_started", value)

    def __len__(self) -> int:
        return \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "motor_id={motor_id}, " \
               "calib_started={calib_started}, " \
               "auto_started={auto_started})".format(
                type=type(self).__name__,
                motor_id=self._motor_id,
                calib_started=self._calib_started,
                auto_started=self._auto_started)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._motor_id.value, "B")
        writer.write(int(self._calib_started), "b")
        writer.write(int(self._auto_started), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        motor_id = reader.read("B")
        calib_started = bool(reader.read("b"))
        auto_started = bool(reader.read("b"))
        return cls(
            motor_id=motor_id,
            calib_started=calib_started,
            auto_started=auto_started)


class ObjectUpAxisChanged(Packet):
    """ An object was turned to another side. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_axis",  # UpAxis
    )

    _timestamp: int
    _object_id: int
    _axis: UpAxis

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 axis: UpAxis | int = 7) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd7)
        self.timestamp = timestamp
        self.object_id = object_id
        self.axis = UpAxis(axis)

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def axis(self) -> UpAxis:
        """ UpAxis """
        return self._axis

    @axis.setter
    def axis(self, value: UpAxis) -> None:
        self._axis = value
        validate_integer("axis", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "axis={axis})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                axis=self._axis)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._axis.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        axis = reader.read("B")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            axis=axis)


class MotorAutoEnabled(Packet):
    """ The robot disabled or re-enabled the head or lift motor, e.g. to protect a blocked motor. """

    __slots__ = (
        "_motor_id",  # MotorID
        "_enabled",  # bool
    )

    _motor_id: MotorID
    _enabled: bool

    def __init__(self,
                 motor_id: MotorID | int = 0,
                 enabled: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd8)
        self.motor_id = MotorID(motor_id)
        self.enabled = enabled

    @property
    def motor_id(self) -> MotorID:
        """ MotorID """
        return self._motor_id

    @motor_id.setter
    def motor_id(self, value: MotorID) -> None:
        self._motor_id = value
        validate_integer("motor_id", value.value, 0, 255)

    @property
    def enabled(self) -> bool:
        """ bool """
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = validate_bool("enabled", value)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "motor_id={motor_id}, " \
               "enabled={enabled})".format(
                type=type(self).__name__,
                motor_id=self._motor_id,
                enabled=self._enabled)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._motor_id.value, "B")
        writer.write(int(self._enabled), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        motor_id = reader.read("B")
        enabled = bool(reader.read("b"))
        return cls(
            motor_id=motor_id,
            enabled=enabled)


class ButtonPressed(Packet):
    """ The backpack button was pressed or released. Newer models only. """

    __slots__ = (
        "_pressed",  # bool
    )

    _pressed: bool

    def __init__(self,
                 pressed: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xdb)
        self.pressed = pressed

    @property
    def pressed(self) -> bool:
        """ bool """
        return self._pressed

    @pressed.setter
    def pressed(self, value: bool) -> None:
        self._pressed = validate_bool("pressed", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "pressed={pressed})".format(
                type=type(self).__name__,
                pressed=self._pressed)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._pressed), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        pressed = bool(reader.read("b"))
        return cls(
            pressed=pressed)


class FallingStarted(Packet):
    """ The robot started falling. """

    __slots__ = (
        "_unknown",  # uint32
    )

    _unknown: int

    def __init__(self,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xdd)
        self.unknown = unknown

    @property
    def unknown(self) -> int:
        """ uint32 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown})".format(
                type=type(self).__name__,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("L")
        return cls(
            unknown=unknown)


class FallingStopped(Packet):
    """ The robot stopped falling. """

    __slots__ = (
        "_unknown",  # uint32
        "_duration_ms",  # uint32
        "_impact_intensity",  # float
    )

    _unknown: int
    _duration_ms: int
    _impact_intensity: float

    def __init__(self,
                 unknown: int = 0,
                 duration_ms: int = 0,
                 impact_intensity: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xde)
        self.unknown = unknown
        self.duration_ms = duration_ms
        self.impact_intensity = impact_intensity

    @property
    def unknown(self) -> int:
        """ uint32 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 4294967295)

    @property
    def duration_ms(self) -> int:
        """ uint32 """
        return self._duration_ms

    @duration_ms.setter
    def duration_ms(self, value: int) -> None:
        self._duration_ms = validate_integer("duration_ms", value, 0, 4294967295)

    @property
    def impact_intensity(self) -> float:
        """ float """
        return self._impact_intensity

    @impact_intensity.setter
    def impact_intensity(self, value: float) -> None:
        self._impact_intensity = validate_float("impact_intensity", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown}, " \
               "duration_ms={duration_ms}, " \
               "impact_intensity={impact_intensity})".format(
                type=type(self).__name__,
                unknown=self._unknown,
                duration_ms=self._duration_ms,
                impact_intensity=self._impact_intensity)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "L")
        writer.write(self._duration_ms, "L")
        writer.write(self._impact_intensity, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("L")
        duration_ms = reader.read("L")
        impact_intensity = reader.read("f")
        return cls(
            unknown=unknown,
            duration_ms=duration_ms,
            impact_intensity=impact_intensity)


class BodyInfo(Packet):
    """ Body hardware information, sent after Enable. """

    __slots__ = (
        "_serial_number",  # uint32
        "_body_hw_version",  # uint32
        "_body_color",  # BodyColor
    )

    _serial_number: int
    _body_hw_version: int
    _body_color: BodyColor

    def __init__(self,
                 serial_number: int = 0,
                 body_hw_version: int = 0,
                 body_color: BodyColor | int = -1) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xed)
        self.serial_number = serial_number
        # Production units report 5. Development units report 7.
        self.body_hw_version = body_hw_version
        self.body_color = BodyColor(body_color)

    @property
    def serial_number(self) -> int:
        """ uint32 """
        return self._serial_number

    @serial_number.setter
    def serial_number(self, value: int) -> None:
        self._serial_number = validate_integer("serial_number", value, 0, 4294967295)

    @property
    def body_hw_version(self) -> int:
        """ uint32: Production units report 5. Development units report 7. """
        return self._body_hw_version

    @body_hw_version.setter
    def body_hw_version(self, value: int) -> None:
        self._body_hw_version = validate_integer("body_hw_version", value, 0, 4294967295)

    @property
    def body_color(self) -> BodyColor:
        """ BodyColor """
        return self._body_color

    @body_color.setter
    def body_color(self, value: BodyColor) -> None:
        self._body_color = value
        validate_integer("body_color", value.value, -2147483648, 2147483647)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "serial_number={serial_number}, " \
               "body_hw_version={body_hw_version}, " \
               "body_color={body_color})".format(
                type=type(self).__name__,
                serial_number=self._serial_number,
                body_hw_version=self._body_hw_version,
                body_color=self._body_color)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._serial_number, "L")
        writer.write(self._body_hw_version, "L")
        writer.write(self._body_color.value, "l")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        serial_number = reader.read("L")
        body_hw_version = reader.read("L")
        body_color = reader.read("l")
        return cls(
            serial_number=serial_number,
            body_hw_version=body_hw_version,
            body_color=body_color)


class FirmwareSignature(Packet):
    """ Firmware version, sent on connection. """

    __slots__ = (
        "_unknown",  # uint16
        "_signature",  # str
    )

    _unknown: int
    _signature: str

    def __init__(self,
                 unknown: int = 0,
                 signature: str = '') -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xee)
        # Last 2 bytes of head s/n?
        self.unknown = unknown
        self.signature = signature

    @property
    def unknown(self) -> int:
        """ uint16: Last 2 bytes of head s/n? """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 65535)

    @property
    def signature(self) -> str:
        """ str """
        return self._signature

    @signature.setter
    def signature(self, value: str) -> None:
        self._signature = validate_string("signature", value, 65535)

    def __len__(self) -> int:
        return \
            2 + \
            get_string_size(self._signature, 'H')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown}, " \
               "signature={signature})".format(
                type=type(self).__name__,
                unknown=self._unknown,
                signature=self._signature)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "H")
        writer.write_string(self._signature, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("H")
        signature = reader.read_string("H")
        return cls(
            unknown=unknown,
            signature=signature)


class FirmwareUpdateResult(Packet):
    """ Firmware update progress. """

    __slots__ = (
        "_byte_count",  # uint32
        "_chunk_id",  # uint16
        "_status",  # uint8
    )

    _byte_count: int
    _chunk_id: int
    _status: int

    def __init__(self,
                 byte_count: int = 0,
                 chunk_id: int = 0,
                 status: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xef)
        self.byte_count = byte_count
        self.chunk_id = chunk_id
        # 0=OK; 0x0a=complete?
        self.status = status

    @property
    def byte_count(self) -> int:
        """ uint32 """
        return self._byte_count

    @byte_count.setter
    def byte_count(self, value: int) -> None:
        self._byte_count = validate_integer("byte_count", value, 0, 4294967295)

    @property
    def chunk_id(self) -> int:
        """ uint16 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 65535)

    @property
    def status(self) -> int:
        """ uint8: 0=OK; 0x0a=complete? """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "byte_count={byte_count}, " \
               "chunk_id={chunk_id}, " \
               "status={status})".format(
                type=type(self).__name__,
                byte_count=self._byte_count,
                chunk_id=self._chunk_id,
                status=self._status)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._byte_count, "L")
        writer.write(self._chunk_id, "H")
        writer.write(self._status, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        byte_count = reader.read("L")
        chunk_id = reader.read("H")
        status = reader.read("B")
        return cls(
            byte_count=byte_count,
            chunk_id=chunk_id,
            status=status)


class RobotState(Packet):
    """ Robot state. """

    __slots__ = (
        "_timestamp",  # uint32
        "_pose_frame_id",  # uint32
        "_pose_origin_id",  # uint32
        "_pose_x",  # float
        "_pose_y",  # float
        "_pose_z",  # float
        "_pose_angle_rad",  # float
        "_pose_pitch_rad",  # float
        "_lwheel_speed_mmps",  # float
        "_rwheel_speed_mmps",  # float
        "_head_angle_rad",  # float
        "_lift_angle_rad",  # float
        "_accel_x",  # float
        "_accel_y",  # float
        "_accel_z",  # float
        "_gyro_x",  # float
        "_gyro_y",  # float
        "_gyro_z",  # float
        "_battery_voltage",  # float
        "_status",  # uint32
        "_cliff_data_raw",  # uint16[4]
        "_backpack_touch_sensor_raw",  # uint16
        "_curr_path_segment",  # uint8
    )

    _timestamp: int
    _pose_frame_id: int
    _pose_origin_id: int
    _pose_x: float
    _pose_y: float
    _pose_z: float
    _pose_angle_rad: float
    _pose_pitch_rad: float
    _lwheel_speed_mmps: float
    _rwheel_speed_mmps: float
    _head_angle_rad: float
    _lift_angle_rad: float
    _accel_x: float
    _accel_y: float
    _accel_z: float
    _gyro_x: float
    _gyro_y: float
    _gyro_z: float
    _battery_voltage: float
    _status: int
    _cliff_data_raw: Sequence[int]
    _backpack_touch_sensor_raw: int
    _curr_path_segment: int

    def __init__(self,
                 timestamp: int = 0,
                 pose_frame_id: int = 0,
                 pose_origin_id: int = 0,
                 pose_x: float = 0.0,
                 pose_y: float = 0.0,
                 pose_z: float = 0.0,
                 pose_angle_rad: float = 0.0,
                 pose_pitch_rad: float = 0.0,
                 lwheel_speed_mmps: float = 0.0,
                 rwheel_speed_mmps: float = 0.0,
                 head_angle_rad: float = 0.0,
                 lift_angle_rad: float = 0.0,
                 accel_x: float = 0.0,
                 accel_y: float = 0.0,
                 accel_z: float = 0.0,
                 gyro_x: float = 0.0,
                 gyro_y: float = 0.0,
                 gyro_z: float = 0.0,
                 battery_voltage: float = 0.0,
                 status: int = 0,
                 cliff_data_raw: Sequence[int] = (),
                 backpack_touch_sensor_raw: int = 0,
                 curr_path_segment: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf0)
        self.timestamp = timestamp
        self.pose_frame_id = pose_frame_id
        self.pose_origin_id = pose_origin_id
        self.pose_x = pose_x
        self.pose_y = pose_y
        self.pose_z = pose_z
        self.pose_angle_rad = pose_angle_rad
        self.pose_pitch_rad = pose_pitch_rad
        self.lwheel_speed_mmps = lwheel_speed_mmps
        self.rwheel_speed_mmps = rwheel_speed_mmps
        self.head_angle_rad = head_angle_rad
        # Lift arm angle in radians.
        self.lift_angle_rad = lift_angle_rad
        self.accel_x = accel_x
        self.accel_y = accel_y
        self.accel_z = accel_z
        self.gyro_x = gyro_x
        self.gyro_y = gyro_y
        self.gyro_z = gyro_z
        # Battery voltage in volts.
        self.battery_voltage = battery_voltage
        # Status flags. See robot.RobotStatusFlag.
        self.status = status
        # Raw cliff sensor readings.
        self.cliff_data_raw = cliff_data_raw
        # Raw backpack touch sensor reading.
        self.backpack_touch_sensor_raw = backpack_touch_sensor_raw
        self.curr_path_segment = curr_path_segment

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def pose_frame_id(self) -> int:
        """ uint32 """
        return self._pose_frame_id

    @pose_frame_id.setter
    def pose_frame_id(self, value: int) -> None:
        self._pose_frame_id = validate_integer("pose_frame_id", value, 0, 4294967295)

    @property
    def pose_origin_id(self) -> int:
        """ uint32 """
        return self._pose_origin_id

    @pose_origin_id.setter
    def pose_origin_id(self, value: int) -> None:
        self._pose_origin_id = validate_integer("pose_origin_id", value, 0, 4294967295)

    @property
    def pose_x(self) -> float:
        """ float """
        return self._pose_x

    @pose_x.setter
    def pose_x(self, value: float) -> None:
        self._pose_x = validate_float("pose_x", value)

    @property
    def pose_y(self) -> float:
        """ float """
        return self._pose_y

    @pose_y.setter
    def pose_y(self, value: float) -> None:
        self._pose_y = validate_float("pose_y", value)

    @property
    def pose_z(self) -> float:
        """ float """
        return self._pose_z

    @pose_z.setter
    def pose_z(self, value: float) -> None:
        self._pose_z = validate_float("pose_z", value)

    @property
    def pose_angle_rad(self) -> float:
        """ float """
        return self._pose_angle_rad

    @pose_angle_rad.setter
    def pose_angle_rad(self, value: float) -> None:
        self._pose_angle_rad = validate_float("pose_angle_rad", value)

    @property
    def pose_pitch_rad(self) -> float:
        """ float """
        return self._pose_pitch_rad

    @pose_pitch_rad.setter
    def pose_pitch_rad(self, value: float) -> None:
        self._pose_pitch_rad = validate_float("pose_pitch_rad", value)

    @property
    def lwheel_speed_mmps(self) -> float:
        """ float """
        return self._lwheel_speed_mmps

    @lwheel_speed_mmps.setter
    def lwheel_speed_mmps(self, value: float) -> None:
        self._lwheel_speed_mmps = validate_float("lwheel_speed_mmps", value)

    @property
    def rwheel_speed_mmps(self) -> float:
        """ float """
        return self._rwheel_speed_mmps

    @rwheel_speed_mmps.setter
    def rwheel_speed_mmps(self, value: float) -> None:
        self._rwheel_speed_mmps = validate_float("rwheel_speed_mmps", value)

    @property
    def head_angle_rad(self) -> float:
        """ float """
        return self._head_angle_rad

    @head_angle_rad.setter
    def head_angle_rad(self, value: float) -> None:
        self._head_angle_rad = validate_float("head_angle_rad", value)

    @property
    def lift_angle_rad(self) -> float:
        """ float: Lift arm angle in radians. """
        return self._lift_angle_rad

    @lift_angle_rad.setter
    def lift_angle_rad(self, value: float) -> None:
        self._lift_angle_rad = validate_float("lift_angle_rad", value)

    @property
    def accel_x(self) -> float:
        """ float """
        return self._accel_x

    @accel_x.setter
    def accel_x(self, value: float) -> None:
        self._accel_x = validate_float("accel_x", value)

    @property
    def accel_y(self) -> float:
        """ float """
        return self._accel_y

    @accel_y.setter
    def accel_y(self, value: float) -> None:
        self._accel_y = validate_float("accel_y", value)

    @property
    def accel_z(self) -> float:
        """ float """
        return self._accel_z

    @accel_z.setter
    def accel_z(self, value: float) -> None:
        self._accel_z = validate_float("accel_z", value)

    @property
    def gyro_x(self) -> float:
        """ float """
        return self._gyro_x

    @gyro_x.setter
    def gyro_x(self, value: float) -> None:
        self._gyro_x = validate_float("gyro_x", value)

    @property
    def gyro_y(self) -> float:
        """ float """
        return self._gyro_y

    @gyro_y.setter
    def gyro_y(self, value: float) -> None:
        self._gyro_y = validate_float("gyro_y", value)

    @property
    def gyro_z(self) -> float:
        """ float """
        return self._gyro_z

    @gyro_z.setter
    def gyro_z(self, value: float) -> None:
        self._gyro_z = validate_float("gyro_z", value)

    @property
    def battery_voltage(self) -> float:
        """ float: Battery voltage in volts. """
        return self._battery_voltage

    @battery_voltage.setter
    def battery_voltage(self, value: float) -> None:
        self._battery_voltage = validate_float("battery_voltage", value)

    @property
    def status(self) -> int:
        """ uint32: Status flags. See robot.RobotStatusFlag. """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 4294967295)

    @property
    def cliff_data_raw(self) -> Sequence[int]:
        """ uint16[4]: Raw cliff sensor readings. """
        return self._cliff_data_raw

    @cliff_data_raw.setter
    def cliff_data_raw(self, value: Sequence[int]) -> None:
        self._cliff_data_raw = validate_farray(
            "cliff_data_raw", value, 4, lambda name, value_inner: validate_integer(name, value_inner, 0, 65535))

    @property
    def backpack_touch_sensor_raw(self) -> int:
        """ uint16: Raw backpack touch sensor reading. """
        return self._backpack_touch_sensor_raw

    @backpack_touch_sensor_raw.setter
    def backpack_touch_sensor_raw(self, value: int) -> None:
        self._backpack_touch_sensor_raw = validate_integer("backpack_touch_sensor_raw", value, 0, 65535)

    @property
    def curr_path_segment(self) -> int:
        """ uint8 """
        return self._curr_path_segment

    @curr_path_segment.setter
    def curr_path_segment(self, value: int) -> None:
        self._curr_path_segment = validate_integer("curr_path_segment", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            8 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "pose_frame_id={pose_frame_id}, " \
               "pose_origin_id={pose_origin_id}, " \
               "pose_x={pose_x}, " \
               "pose_y={pose_y}, " \
               "pose_z={pose_z}, " \
               "pose_angle_rad={pose_angle_rad}, " \
               "pose_pitch_rad={pose_pitch_rad}, " \
               "lwheel_speed_mmps={lwheel_speed_mmps}, " \
               "rwheel_speed_mmps={rwheel_speed_mmps}, " \
               "head_angle_rad={head_angle_rad}, " \
               "lift_angle_rad={lift_angle_rad}, " \
               "accel_x={accel_x}, " \
               "accel_y={accel_y}, " \
               "accel_z={accel_z}, " \
               "gyro_x={gyro_x}, " \
               "gyro_y={gyro_y}, " \
               "gyro_z={gyro_z}, " \
               "battery_voltage={battery_voltage}, " \
               "status={status}, " \
               "cliff_data_raw={cliff_data_raw}, " \
               "backpack_touch_sensor_raw={backpack_touch_sensor_raw}, " \
               "curr_path_segment={curr_path_segment})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                pose_frame_id=self._pose_frame_id,
                pose_origin_id=self._pose_origin_id,
                pose_x=self._pose_x,
                pose_y=self._pose_y,
                pose_z=self._pose_z,
                pose_angle_rad=self._pose_angle_rad,
                pose_pitch_rad=self._pose_pitch_rad,
                lwheel_speed_mmps=self._lwheel_speed_mmps,
                rwheel_speed_mmps=self._rwheel_speed_mmps,
                head_angle_rad=self._head_angle_rad,
                lift_angle_rad=self._lift_angle_rad,
                accel_x=self._accel_x,
                accel_y=self._accel_y,
                accel_z=self._accel_z,
                gyro_x=self._gyro_x,
                gyro_y=self._gyro_y,
                gyro_z=self._gyro_z,
                battery_voltage=self._battery_voltage,
                status=self._status,
                cliff_data_raw=self._cliff_data_raw,
                backpack_touch_sensor_raw=self._backpack_touch_sensor_raw,
                curr_path_segment=self._curr_path_segment)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._pose_frame_id, "L")
        writer.write(self._pose_origin_id, "L")
        writer.write(self._pose_x, "f")
        writer.write(self._pose_y, "f")
        writer.write(self._pose_z, "f")
        writer.write(self._pose_angle_rad, "f")
        writer.write(self._pose_pitch_rad, "f")
        writer.write(self._lwheel_speed_mmps, "f")
        writer.write(self._rwheel_speed_mmps, "f")
        writer.write(self._head_angle_rad, "f")
        writer.write(self._lift_angle_rad, "f")
        writer.write(self._accel_x, "f")
        writer.write(self._accel_y, "f")
        writer.write(self._accel_z, "f")
        writer.write(self._gyro_x, "f")
        writer.write(self._gyro_y, "f")
        writer.write(self._gyro_z, "f")
        writer.write(self._battery_voltage, "f")
        writer.write(self._status, "L")
        writer.write_farray(self._cliff_data_raw, "H", 4)
        writer.write(self._backpack_touch_sensor_raw, "H")
        writer.write(self._curr_path_segment, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        pose_frame_id = reader.read("L")
        pose_origin_id = reader.read("L")
        pose_x = reader.read("f")
        pose_y = reader.read("f")
        pose_z = reader.read("f")
        pose_angle_rad = reader.read("f")
        pose_pitch_rad = reader.read("f")
        lwheel_speed_mmps = reader.read("f")
        rwheel_speed_mmps = reader.read("f")
        head_angle_rad = reader.read("f")
        lift_angle_rad = reader.read("f")
        accel_x = reader.read("f")
        accel_y = reader.read("f")
        accel_z = reader.read("f")
        gyro_x = reader.read("f")
        gyro_y = reader.read("f")
        gyro_z = reader.read("f")
        battery_voltage = reader.read("f")
        status = reader.read("L")
        cliff_data_raw = reader.read_farray("H", 4)
        backpack_touch_sensor_raw = reader.read("H")
        curr_path_segment = reader.read("B")
        return cls(
            timestamp=timestamp,
            pose_frame_id=pose_frame_id,
            pose_origin_id=pose_origin_id,
            pose_x=pose_x,
            pose_y=pose_y,
            pose_z=pose_z,
            pose_angle_rad=pose_angle_rad,
            pose_pitch_rad=pose_pitch_rad,
            lwheel_speed_mmps=lwheel_speed_mmps,
            rwheel_speed_mmps=rwheel_speed_mmps,
            head_angle_rad=head_angle_rad,
            lift_angle_rad=lift_angle_rad,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z,
            gyro_x=gyro_x,
            gyro_y=gyro_y,
            gyro_z=gyro_z,
            battery_voltage=battery_voltage,
            status=status,
            cliff_data_raw=cliff_data_raw,
            backpack_touch_sensor_raw=backpack_touch_sensor_raw,
            curr_path_segment=curr_path_segment)


class AnimationState(Packet):
    """ Animation playback state. """

    __slots__ = (
        "_timestamp",  # uint32
        "_num_anim_bytes_played",  # int32
        "_num_audio_frames_played",  # int32
        "_enabled_anim_tracks",  # uint8
        "_tag",  # uint8
        "_client_drop_count",  # uint8
    )

    _timestamp: int
    _num_anim_bytes_played: int
    _num_audio_frames_played: int
    _enabled_anim_tracks: int
    _tag: int
    _client_drop_count: int

    def __init__(self,
                 timestamp: int = 0,
                 num_anim_bytes_played: int = 0,
                 num_audio_frames_played: int = 0,
                 enabled_anim_tracks: int = 0,
                 tag: int = 0,
                 client_drop_count: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf1)
        self.timestamp = timestamp
        self.num_anim_bytes_played = num_anim_bytes_played
        self.num_audio_frames_played = num_audio_frames_played
        self.enabled_anim_tracks = enabled_anim_tracks
        self.tag = tag
        # Not present in v2214 and older.
        self.client_drop_count = client_drop_count

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def num_anim_bytes_played(self) -> int:
        """ int32 """
        return self._num_anim_bytes_played

    @num_anim_bytes_played.setter
    def num_anim_bytes_played(self, value: int) -> None:
        self._num_anim_bytes_played = validate_integer("num_anim_bytes_played", value, -2147483648, 2147483647)

    @property
    def num_audio_frames_played(self) -> int:
        """ int32 """
        return self._num_audio_frames_played

    @num_audio_frames_played.setter
    def num_audio_frames_played(self, value: int) -> None:
        self._num_audio_frames_played = validate_integer("num_audio_frames_played", value, -2147483648, 2147483647)

    @property
    def enabled_anim_tracks(self) -> int:
        """ uint8 """
        return self._enabled_anim_tracks

    @enabled_anim_tracks.setter
    def enabled_anim_tracks(self, value: int) -> None:
        self._enabled_anim_tracks = validate_integer("enabled_anim_tracks", value, 0, 255)

    @property
    def tag(self) -> int:
        """ uint8 """
        return self._tag

    @tag.setter
    def tag(self, value: int) -> None:
        self._tag = validate_integer("tag", value, 0, 255)

    @property
    def client_drop_count(self) -> int:
        """ uint8: Not present in v2214 and older. """
        return self._client_drop_count

    @client_drop_count.setter
    def client_drop_count(self, value: int) -> None:
        self._client_drop_count = validate_integer("client_drop_count", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "num_anim_bytes_played={num_anim_bytes_played}, " \
               "num_audio_frames_played={num_audio_frames_played}, " \
               "enabled_anim_tracks={enabled_anim_tracks}, " \
               "tag={tag}, " \
               "client_drop_count={client_drop_count})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                num_anim_bytes_played=self._num_anim_bytes_played,
                num_audio_frames_played=self._num_audio_frames_played,
                enabled_anim_tracks=self._enabled_anim_tracks,
                tag=self._tag,
                client_drop_count=self._client_drop_count)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._num_anim_bytes_played, "l")
        writer.write(self._num_audio_frames_played, "l")
        writer.write(self._enabled_anim_tracks, "B")
        writer.write(self._tag, "B")
        writer.write(self._client_drop_count, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        num_anim_bytes_played = reader.read("l")
        num_audio_frames_played = reader.read("l")
        enabled_anim_tracks = reader.read("B")
        tag = reader.read("B")
        client_drop_count = reader.read("B")
        return cls(
            timestamp=timestamp,
            num_anim_bytes_played=num_anim_bytes_played,
            num_audio_frames_played=num_audio_frames_played,
            enabled_anim_tracks=enabled_anim_tracks,
            tag=tag,
            client_drop_count=client_drop_count)


class ImageChunk(Packet):
    """ Part of a camera image. """

    __slots__ = (
        "_frame_timestamp",  # uint32
        "_image_id",  # uint32
        "_chunk_debug",  # uint32
        "_image_encoding",  # ImageEncoding
        "_image_resolution",  # ImageResolution
        "_image_chunk_count",  # uint8
        "_chunk_id",  # uint8
        "_status",  # uint16
        "_data",  # uint8[uint16]
    )

    _frame_timestamp: int
    _image_id: int
    _chunk_debug: int
    _image_encoding: ImageEncoding
    _image_resolution: ImageResolution
    _image_chunk_count: int
    _chunk_id: int
    _status: int
    _data: Sequence[int]

    def __init__(self,
                 frame_timestamp: int = 0,
                 image_id: int = 0,
                 chunk_debug: int = 0,
                 image_encoding: ImageEncoding | int = 0,
                 image_resolution: ImageResolution | int = 0,
                 image_chunk_count: int = 0,
                 chunk_id: int = 0,
                 status: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf2)
        self.frame_timestamp = frame_timestamp
        self.image_id = image_id
        self.chunk_debug = chunk_debug
        self.image_encoding = ImageEncoding(image_encoding)
        self.image_resolution = ImageResolution(image_resolution)
        self.image_chunk_count = image_chunk_count
        self.chunk_id = chunk_id
        self.status = status
        self.data = data

    @property
    def frame_timestamp(self) -> int:
        """ uint32 """
        return self._frame_timestamp

    @frame_timestamp.setter
    def frame_timestamp(self, value: int) -> None:
        self._frame_timestamp = validate_integer("frame_timestamp", value, 0, 4294967295)

    @property
    def image_id(self) -> int:
        """ uint32 """
        return self._image_id

    @image_id.setter
    def image_id(self, value: int) -> None:
        self._image_id = validate_integer("image_id", value, 0, 4294967295)

    @property
    def chunk_debug(self) -> int:
        """ uint32 """
        return self._chunk_debug

    @chunk_debug.setter
    def chunk_debug(self, value: int) -> None:
        self._chunk_debug = validate_integer("chunk_debug", value, 0, 4294967295)

    @property
    def image_encoding(self) -> ImageEncoding:
        """ ImageEncoding """
        return self._image_encoding

    @image_encoding.setter
    def image_encoding(self, value: ImageEncoding) -> None:
        self._image_encoding = value
        validate_integer("image_encoding", value.value, -128, 127)

    @property
    def image_resolution(self) -> ImageResolution:
        """ ImageResolution """
        return self._image_resolution

    @image_resolution.setter
    def image_resolution(self, value: ImageResolution) -> None:
        self._image_resolution = value
        validate_integer("image_resolution", value.value, -128, 127)

    @property
    def image_chunk_count(self) -> int:
        """ uint8 """
        return self._image_chunk_count

    @image_chunk_count.setter
    def image_chunk_count(self, value: int) -> None:
        self._image_chunk_count = validate_integer("image_chunk_count", value, 0, 255)

    @property
    def chunk_id(self) -> int:
        """ uint8 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 255)

    @property
    def status(self) -> int:
        """ uint16 """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 65535)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1 + \
            2 + \
            get_varray_size(self._data, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "frame_timestamp={frame_timestamp}, " \
               "image_id={image_id}, " \
               "chunk_debug={chunk_debug}, " \
               "image_encoding={image_encoding}, " \
               "image_resolution={image_resolution}, " \
               "image_chunk_count={image_chunk_count}, " \
               "chunk_id={chunk_id}, " \
               "status={status}, " \
               "data={data})".format(
                type=type(self).__name__,
                frame_timestamp=self._frame_timestamp,
                image_id=self._image_id,
                chunk_debug=self._chunk_debug,
                image_encoding=self._image_encoding,
                image_resolution=self._image_resolution,
                image_chunk_count=self._image_chunk_count,
                chunk_id=self._chunk_id,
                status=self._status,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._frame_timestamp, "L")
        writer.write(self._image_id, "L")
        writer.write(self._chunk_debug, "L")
        writer.write(self._image_encoding.value, "b")
        writer.write(self._image_resolution.value, "b")
        writer.write(self._image_chunk_count, "B")
        writer.write(self._chunk_id, "B")
        writer.write(self._status, "H")
        writer.write_varray(self._data, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        frame_timestamp = reader.read("L")
        image_id = reader.read("L")
        chunk_debug = reader.read("L")
        image_encoding = reader.read("b")
        image_resolution = reader.read("b")
        image_chunk_count = reader.read("B")
        chunk_id = reader.read("B")
        status = reader.read("H")
        data = reader.read_varray("B", "H")
        return cls(
            frame_timestamp=frame_timestamp,
            image_id=image_id,
            chunk_debug=chunk_debug,
            image_encoding=image_encoding,
            image_resolution=image_resolution,
            image_chunk_count=image_chunk_count,
            chunk_id=chunk_id,
            status=status,
            data=data)


class ObjectAvailable(Packet):
    """ An object that is not connected announced itself. See SetAccessoryDiscovery. """

    __slots__ = (
        "_factory_id",  # uint32
        "_object_type",  # ObjectType
        "_rssi",  # int8
    )

    _factory_id: int
    _object_type: ObjectType
    _rssi: int

    def __init__(self,
                 factory_id: int = 0,
                 object_type: ObjectType | int = -1,
                 rssi: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf3)
        self.factory_id = factory_id
        self.object_type = ObjectType(object_type)
        # Received signal strength.
        self.rssi = rssi

    @property
    def factory_id(self) -> int:
        """ uint32 """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_type(self) -> ObjectType:
        """ ObjectType """
        return self._object_type

    @object_type.setter
    def object_type(self, value: ObjectType) -> None:
        self._object_type = value
        validate_integer("object_type", value.value, -2147483648, 2147483647)

    @property
    def rssi(self) -> int:
        """ int8: Received signal strength. """
        return self._rssi

    @rssi.setter
    def rssi(self, value: int) -> None:
        self._rssi = validate_integer("rssi", value, -128, 127)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "factory_id={factory_id}, " \
               "object_type={object_type}, " \
               "rssi={rssi})".format(
                type=type(self).__name__,
                factory_id=self._factory_id,
                object_type=self._object_type,
                rssi=self._rssi)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._factory_id, "L")
        writer.write(self._object_type.value, "l")
        writer.write(self._rssi, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        factory_id = reader.read("L")
        object_type = reader.read("l")
        rssi = reader.read("b")
        return cls(
            factory_id=factory_id,
            object_type=object_type,
            rssi=rssi)


class ImageImuData(Packet):
    """ Event 0xf4. """

    __slots__ = (
        "_image_id",  # uint32
        "_rate_x",  # float
        "_rate_y",  # float
        "_rate_z",  # float
        "_line_2_number",  # uint8
    )

    _image_id: int
    _rate_x: float
    _rate_y: float
    _rate_z: float
    _line_2_number: int

    def __init__(self,
                 image_id: int = 0,
                 rate_x: float = 0.0,
                 rate_y: float = 0.0,
                 rate_z: float = 0.0,
                 line_2_number: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf4)
        self.image_id = image_id
        self.rate_x = rate_x
        self.rate_y = rate_y
        self.rate_z = rate_z
        self.line_2_number = line_2_number

    @property
    def image_id(self) -> int:
        """ uint32 """
        return self._image_id

    @image_id.setter
    def image_id(self, value: int) -> None:
        self._image_id = validate_integer("image_id", value, 0, 4294967295)

    @property
    def rate_x(self) -> float:
        """ float """
        return self._rate_x

    @rate_x.setter
    def rate_x(self, value: float) -> None:
        self._rate_x = validate_float("rate_x", value)

    @property
    def rate_y(self) -> float:
        """ float """
        return self._rate_y

    @rate_y.setter
    def rate_y(self, value: float) -> None:
        self._rate_y = validate_float("rate_y", value)

    @property
    def rate_z(self) -> float:
        """ float """
        return self._rate_z

    @rate_z.setter
    def rate_z(self, value: float) -> None:
        self._rate_z = validate_float("rate_z", value)

    @property
    def line_2_number(self) -> int:
        """ uint8 """
        return self._line_2_number

    @line_2_number.setter
    def line_2_number(self, value: int) -> None:
        self._line_2_number = validate_integer("line_2_number", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "image_id={image_id}, " \
               "rate_x={rate_x}, " \
               "rate_y={rate_y}, " \
               "rate_z={rate_z}, " \
               "line_2_number={line_2_number})".format(
                type=type(self).__name__,
                image_id=self._image_id,
                rate_x=self._rate_x,
                rate_y=self._rate_y,
                rate_z=self._rate_z,
                line_2_number=self._line_2_number)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._image_id, "L")
        writer.write(self._rate_x, "f")
        writer.write(self._rate_y, "f")
        writer.write(self._rate_z, "f")
        writer.write(self._line_2_number, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        image_id = reader.read("L")
        rate_x = reader.read("f")
        rate_y = reader.read("f")
        rate_z = reader.read("f")
        line_2_number = reader.read("B")
        return cls(
            image_id=image_id,
            rate_x=rate_x,
            rate_y=rate_y,
            rate_z=rate_z,
            line_2_number=line_2_number)


class ObjectAccel(Packet):
    """ Object accelerometer reading. See StreamObjectAccel. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_accel_x",  # float
        "_accel_y",  # float
        "_accel_z",  # float
    )

    _timestamp: int
    _object_id: int
    _accel_x: float
    _accel_y: float
    _accel_z: float

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 accel_x: float = 0.0,
                 accel_y: float = 0.0,
                 accel_z: float = 0.0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf5)
        self.timestamp = timestamp
        self.object_id = object_id
        self.accel_x = accel_x
        self.accel_y = accel_y
        self.accel_z = accel_z

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def accel_x(self) -> float:
        """ float """
        return self._accel_x

    @accel_x.setter
    def accel_x(self, value: float) -> None:
        self._accel_x = validate_float("accel_x", value)

    @property
    def accel_y(self) -> float:
        """ float """
        return self._accel_y

    @accel_y.setter
    def accel_y(self, value: float) -> None:
        self._accel_y = validate_float("accel_y", value)

    @property
    def accel_z(self) -> float:
        """ float """
        return self._accel_z

    @accel_z.setter
    def accel_z(self, value: float) -> None:
        self._accel_z = validate_float("accel_z", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "accel_x={accel_x}, " \
               "accel_y={accel_y}, " \
               "accel_z={accel_z})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                accel_x=self._accel_x,
                accel_y=self._accel_y,
                accel_z=self._accel_z)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._accel_x, "f")
        writer.write(self._accel_y, "f")
        writer.write(self._accel_z, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        accel_x = reader.read("f")
        accel_y = reader.read("f")
        accel_z = reader.read("f")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z)


PACKETS_BY_ID: dict[int, type[Packet]] = {
    0x03: LightStateCenter,  # 3
    0x04: CubeLights,  # 4
    0x05: ObjectConnect,  # 5
    0x08: StreamObjectAccel,  # 8
    0x0a: SetAccessoryDiscovery,  # 10
    0x0b: SetHeadLight,  # 11
    0x10: CubeId,  # 16
    0x11: LightStateSide,  # 17
    0x25: Enable,  # 37
    0x32: DriveWheels,  # 50
    0x33: DriveArc,  # 51
    0x34: MoveLift,  # 52
    0x35: MoveHead,  # 53
    0x36: SetLiftHeight,  # 54
    0x37: SetHeadAngle,  # 55
    0x39: TurnInPlace,  # 57
    0x3b: StopAllMotors,  # 59
    0x3c: ClearPath,  # 60
    0x3d: AppendPathSegLine,  # 61
    0x3e: AppendPathSegArc,  # 62
    0x3f: AppendPathSegPointTurn,  # 63
    0x40: TrimPath,  # 64
    0x41: ExecutePath,  # 65
    0x45: SetOrigin,  # 69
    0x4b: SyncTime,  # 75
    0x4c: EnableCamera,  # 76
    0x57: SetCameraParams,  # 87
    0x58: StartMotorCalibration,  # 88
    0x60: EnableStopOnCliff,  # 96
    0x64: SetRobotVolume,  # 100
    0x66: EnableColorImages,  # 102
    0x81: NvStorageOp,  # 129
    0x8d: AbortAnimation,  # 141
    0x8e: OutputAudio,  # 142
    0x8f: OutputSilence,  # 143
    0x91: RecordHeading,  # 145
    0x92: TurnToRecordedHeading,  # 146
    0x93: AnimHead,  # 147
    0x94: AnimLift,  # 148
    0x97: DisplayImage,  # 151
    0x98: AnimBackpackLights,  # 152
    0x99: AnimBody,  # 153
    0x9a: EndAnimation,  # 154
    0x9b: StartAnimation,  # 155
    0x9f: InitAnimController,  # 159
    0xa9: ShutdownRobot,  # 169
    0xae: WifiOff,  # 174
    0xaf: FirmwareUpdate,  # 175
    0xb0: DebugData,  # 176
    0xb4: ObjectMoved,  # 180
    0xb5: ObjectStoppedMoving,  # 181
    0xb6: ObjectTapped,  # 182
    0xb9: ObjectTapFiltered,  # 185
    0xc2: RobotDelocalized,  # 194
    0xc3: RobotPoked,  # 195
    0xc4: AcknowledgeAction,  # 196
    0xc6: PathFollowingEvent,  # 198
    0xc9: HardwareInfo,  # 201
    0xca: AnimationStarted,  # 202
    0xcb: AnimationEnded,  # 203
    0xcd: NvStorageOpResult,  # 205
    0xce: ObjectPowerLevel,  # 206
    0xd0: ObjectConnectionState,  # 208
    0xd1: MotorCalibration,  # 209
    0xd7: ObjectUpAxisChanged,  # 215
    0xd8: MotorAutoEnabled,  # 216
    0xdb: ButtonPressed,  # 219
    0xdd: FallingStarted,  # 221
    0xde: FallingStopped,  # 222
    0xed: BodyInfo,  # 237
    0xee: FirmwareSignature,  # 238
    0xef: FirmwareUpdateResult,  # 239
    0xf0: RobotState,  # 240
    0xf1: AnimationState,  # 241
    0xf2: ImageChunk,  # 242
    0xf3: ObjectAvailable,  # 243
    0xf4: ImageImuData,  # 244
    0xf5: ObjectAccel,  # 245
}


PACKETS_BY_GROUP: dict[str, set[int]] = {
    "anim": {
        0x8d,  # AbortAnimation
        0x91,  # RecordHeading
        0x92,  # TurnToRecordedHeading
        0x93,  # AnimHead
        0x94,  # AnimLift
        0x98,  # AnimBackpackLights
        0x99,  # AnimBody
        0x9a,  # EndAnimation
        0x9b,  # StartAnimation
        0xca,  # AnimationStarted
        0xcb,  # AnimationEnded
    },
    "audio": {
        0x64,  # SetRobotVolume
        0x8e,  # OutputAudio
        0x8f,  # OutputSilence
    },
    "camera": {
        0x0b,  # SetHeadLight
        0x4c,  # EnableCamera
        0x57,  # SetCameraParams
        0x66,  # EnableColorImages
    },
    "debug": {
        0xb0,  # DebugData
    },
    "display": {
        0x97,  # DisplayImage
    },
    "firmware": {
        0xaf,  # FirmwareUpdate
        0xef,  # FirmwareUpdateResult
    },
    "lights": {
        0x03,  # LightStateCenter
        0x11,  # LightStateSide
    },
    "localization": {
        0x45,  # SetOrigin
        0xc2,  # RobotDelocalized
        0xc3,  # RobotPoked
        0xdd,  # FallingStarted
        0xde,  # FallingStopped
    },
    "motors": {
        0x32,  # DriveWheels
        0x33,  # DriveArc
        0x34,  # MoveLift
        0x35,  # MoveHead
        0x36,  # SetLiftHeight
        0x37,  # SetHeadAngle
        0x39,  # TurnInPlace
        0x3b,  # StopAllMotors
        0x3c,  # ClearPath
        0x3d,  # AppendPathSegLine
        0x3e,  # AppendPathSegArc
        0x3f,  # AppendPathSegPointTurn
        0x40,  # TrimPath
        0x41,  # ExecutePath
        0x58,  # StartMotorCalibration
        0x60,  # EnableStopOnCliff
        0xc4,  # AcknowledgeAction
        0xc6,  # PathFollowingEvent
        0xd1,  # MotorCalibration
        0xd8,  # MotorAutoEnabled
    },
    "nv": {
        0x81,  # NvStorageOp
        0xcd,  # NvStorageOpResult
    },
    "objects": {
        0x04,  # CubeLights
        0x05,  # ObjectConnect
        0x08,  # StreamObjectAccel
        0x0a,  # SetAccessoryDiscovery
        0x10,  # CubeId
        0xb4,  # ObjectMoved
        0xb5,  # ObjectStoppedMoving
        0xb6,  # ObjectTapped
        0xb9,  # ObjectTapFiltered
        0xce,  # ObjectPowerLevel
        0xd0,  # ObjectConnectionState
        0xd7,  # ObjectUpAxisChanged
    },
    "state": {
        0xf0,  # RobotState
        0xf1,  # AnimationState
        0xf2,  # ImageChunk
        0xf3,  # ObjectAvailable
        0xf4,  # ImageImuData
        0xf5,  # ObjectAccel
    },
    "system": {
        0x25,  # Enable
        0x4b,  # SyncTime
        0x9f,  # InitAnimController
        0xa9,  # ShutdownRobot
        0xae,  # WifiOff
        0xc9,  # HardwareInfo
        0xdb,  # ButtonPressed
        0xed,  # BodyInfo
        0xee,  # FirmwareSignature
    },
}
