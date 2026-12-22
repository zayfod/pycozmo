"""

Cozmo protocol abstract syntax tree (AST) declaration.

"""

from .protocol_ast import *


__all__ = [
    "FRAME_ID",
    "MIN_FRAME_SIZE",
    "MAX_FRAME_PAYLOAD_SIZE",
    "FIRST_ROBOT_PACKET_ID",
    "FIRMWARE_VERSION",
    "MAX_SEQ",
    "OOB_SEQ",

    "PROTOCOL",
]


FRAME_ID = b"COZ\x03RE\x01"
MIN_FRAME_SIZE = len(FRAME_ID) + 1 + 2 + 2 + 2
MAX_FRAME_SIZE = 1051
# The robot drops frames with payload size, larger than 1037 B.
MAX_FRAME_PAYLOAD_SIZE = MAX_FRAME_SIZE - MIN_FRAME_SIZE

FIRST_ROBOT_PACKET_ID = 0xb0

FIRMWARE_VERSION = 2381

# Maximum used sequence ID.
MAX_SEQ = 0xfffe
# Sequence ID used for out-of-band packets.
OOB_SEQ = 0xffff


BODY_COLOR = Enum("BodyColor", description="Robot body color.", members=[
    EnumMember("UNKNOWN", -1),
    EnumMember("WHITE_v10", 0),
    EnumMember("RESERVED", 1),
    EnumMember("WHITE_v15", 2, description="White."),
    EnumMember("CE_LM_v15", 3, description="Collectors edition, liquid metal."),
    EnumMember("LE_BL_v16", 4, description="Limited edition, blue."),
    EnumMember("WHITE_v17", 5, description="White, HW v1.7."),
])
NV_ENTRY_TAG = Enum("NvEntryTag", description="Non-volatile storage entry.", base=16, members=[
    EnumMember("NVEntry_Invalid", 0xffffffff),
    EnumMember("NVEntry_GameSkillLevels", 0x180000),
    EnumMember("NVEntry_OnboardingData", 0x181000),
    EnumMember("NVEntry_GameUnlocks", 0x182000),
    EnumMember("NVEntry_FaceEnrollData", 0x183000),
    EnumMember("NVEntry_FaceAlbumData", 0x184000),
    EnumMember("NVEntry_NurtureGameData", 0x194000),
    EnumMember("NVEntry_InventoryData", 0x195000),
    EnumMember("NVEntry_LabAssignments", 0x196000),
    EnumMember("NVEntry_SavedCubeIDs", 0x197000),
    EnumMember("NVEntry_NEXT_SLOT", 0x198000),
    EnumMember("NVEntry_FACTORY_RESERVED1", 0x1c0000),
    EnumMember("NVEntry_FACTORY_RESERVED2", 0x1de000),
    EnumMember("NVEntry_BirthCertificate", 0x80000000),
    EnumMember("NVEntry_CameraCalib", 0x80000001),
    EnumMember("NVEntry_ToolCodeInfo", 0x80000002),
    EnumMember("NVEntry_CalibPose", 0x80000003),
    EnumMember("NVEntry_CalibMetaInfo", 0x80000004),
    EnumMember("NVEntry_ObservedCubePose", 0x80000005),
    EnumMember("NVEntry_IMUInfo", 0x80000006),
    EnumMember("NVEntry_CliffValOnDrop", 0x80000007),
    EnumMember("NVEntry_CliffValOnGround", 0x80000008),
    EnumMember("NVEntry_PlaypenTestResults", 0x80000010),
    EnumMember("NVEntry_FactoryLock", 0x80000011),
    EnumMember("NVEntry_VersionMagic", 0x80000012),
    EnumMember("NVEntry_CalibImage1", 0x80010000),
    EnumMember("NVEntry_CalibImage2", 0x80020000),
    EnumMember("NVEntry_CalibImage3", 0x80030000),
    EnumMember("NVEntry_CalibImage4", 0x80040000),
    EnumMember("NVEntry_CalibImage5", 0x80050000),
    EnumMember("NVEntry_CalibImage6", 0x80060000),
    EnumMember("NVEntry_ToolCodeImageLeft", 0x80100000),
    EnumMember("NVEntry_ToolCodeImageRight", 0x80110000),
    EnumMember("NVEntry_PrePlaypenResults", 0xc0000000),
    EnumMember("NVEntry_PrePlaypenCentroids", 0xc0000001),
    EnumMember("NVEntry_IMUAverages", 0xc0000004),
    EnumMember("NVEntry_FactoryBaseTag", 0xde000),
    EnumMember("NVEntry_FactoryBaseTagWithBCOffset", 0xde030),
])
NV_OPERATION = Enum("NvOperation", description="Non-volatile storage operation.", members=[
    EnumMember("NVOP_READ", 0),
    EnumMember("NVOP_WRITE", 1),
    EnumMember("NVOP_ERASE", 2),
    EnumMember("NVOP_WIPEALL", 3),
])
NV_RESULT = Enum("NvResult", description="Non-volatile storage operation result.", members=[
    EnumMember("NV_OKAY", 0),
    EnumMember("NV_SCHEDULED", 1),
    EnumMember("NV_NO_DO", 2),
    EnumMember("NV_MORE", 3),
    EnumMember("NV_UNKNOWN_4", 4),
    EnumMember("NV_UNKNOWN_5", 5),
    EnumMember("NV_UNKNOWN_6", 6),
    EnumMember("NV_UNKNOWN_7", 7),
    EnumMember("NV_UNKNOWN_8", 8),
    EnumMember("NV_NOT_FOUND", -1),
    EnumMember("NV_NO_ROOM", -2),
    EnumMember("NV_ERROR", -3),
    EnumMember("NV_TIMEOUT", -4),
    EnumMember("NV_BUSY", -5),
    EnumMember("NV_BAD_ARGS", -6),
    EnumMember("NV_NO_MEM", -7),
    EnumMember("NV_LOOP", -8),
    EnumMember("NV_CORRUPT", -9),
])
UP_AXIS = Enum("UpAxis", description="Object axis that points up.", members=[
    EnumMember("XNegative", 0),
    EnumMember("XPositive", 1),
    EnumMember("YNegative", 2),
    EnumMember("YPositive", 3),
    EnumMember("ZNegative", 4),
    EnumMember("ZPositive", 5),
    EnumMember("NumAxes", 6),
    EnumMember("UnknownAxis", 7),
])
OBJECT_TYPE = Enum("ObjectType", description="Object type.", members=[
    EnumMember("InvalidObject", -1),
    EnumMember("UnknownObject", 0),
    EnumMember("Block_LIGHTCUBE1", 1),
    EnumMember("Block_LIGHTCUBE2", 2),
    EnumMember("Block_LIGHTCUBE3", 3),
    EnumMember("Block_LIGHTCUBE_GHOST", 4),
    EnumMember("FlatMat_GEARS_4x4", 5),
    EnumMember("FlatMat_LETTERS_4x4", 6),
    EnumMember("FlatMat_ANKI_LOGO_8BIT", 7),
    EnumMember("FlatMat_LAVA_PLAYTEST", 8),
    EnumMember("Platform_LARGE", 9),
    EnumMember("Bridge_LONG", 10),
    EnumMember("Bridge_SHORT", 11),
    EnumMember("Ramp_Basic", 12),
    EnumMember("Charger_Basic", 13),
    EnumMember("ProxObstacle", 14),
    EnumMember("CliffDetection", 15),
    EnumMember("CollisionObstacle", 16),
    EnumMember("CustomType00", 17),
    EnumMember("CustomType01", 18),
    EnumMember("CustomType02", 19),
    EnumMember("CustomType03", 20),
    EnumMember("CustomType04", 21),
    EnumMember("CustomType05", 22),
    EnumMember("CustomType06", 23),
    EnumMember("CustomType07", 24),
    EnumMember("CustomType08", 25),
    EnumMember("CustomType09", 26),
    EnumMember("CustomType10", 27),
    EnumMember("CustomType11", 28),
    EnumMember("CustomType12", 29),
    EnumMember("CustomType13", 30),
    EnumMember("CustomType14", 31),
    EnumMember("CustomType15", 32),
    EnumMember("CustomType16", 33),
    EnumMember("CustomType17", 34),
    EnumMember("CustomType18", 35),
    EnumMember("CustomType19", 36),
    EnumMember("CustomFixedObstacle", 37),
])
IMAGE_ENCODING = Enum("ImageEncoding", description="Camera image encoding.", members=[
    EnumMember("NoneImageEncoding", 0),
    EnumMember("RawGray", 1),
    EnumMember("RawRGB", 2),
    EnumMember("YUYV", 3),
    EnumMember("BAYER", 4),
    EnumMember("JPEGGray", 5),
    EnumMember("JPEGColor", 6),
    EnumMember("JPEGColorHalfWidth", 7),
    EnumMember("JPEGMinimizedGray", 8,
               description="JPEG without headers. The first byte is non-zero for color images."),
    EnumMember("JPEGMinimizedColor", 9),
])
IMAGE_RESOLUTION = Enum("ImageResolution", description="Camera image resolution.", members=[
    EnumMember("VerificationSnapshot", 0, description="16x16"),
    EnumMember("QQQQVGA", 1, description="40x30"),
    EnumMember("QQQVGA", 2, description="80x60"),
    EnumMember("QQVGA", 3, description="160x120"),
    EnumMember("QVGA", 4, description="320x240"),
    EnumMember("CVGA", 5, description="400x296"),
    EnumMember("VGA", 6, description="640x480"),
    EnumMember("SVGA", 7, description="800x600"),
    EnumMember("XGA", 8, description="1024x768"),
    EnumMember("SXGA", 9, description="1280x960"),
    EnumMember("UXGA", 10, description="1600x1200"),
    EnumMember("QXGA", 11, description="2048x1536"),
    EnumMember("QUXGA", 12, description="3200x2400"),
    EnumMember("ImageResolutionCount", 13),
    EnumMember("ImageResolutionNone", 14),
])
IMAGE_SEND_MODE = Enum("ImageSendMode", description="Camera image send mode.", members=[
    EnumMember("Off", 0, description="Do not send images."),
    EnumMember("Stream", 1, description="Send images continuously."),
    EnumMember("SingleShot", 2, description="Send a single image."),
])
MOTOR_ID = Enum("MotorID", description="Motor.", members=[
    EnumMember("MOTOR_LEFT_WHEEL", 0),
    EnumMember("MOTOR_RIGHT_WHEEL", 1),
    EnumMember("MOTOR_LIFT", 2),
    EnumMember("MOTOR_HEAD", 3),
])
PATH_EVENT_TYPE = Enum("PathEventType", description="Path following event.", members=[
    EnumMember("PATH_STARTED", 0),
    EnumMember("PATH_INTERRUPTED", 1),
    EnumMember("PATH_COMPLETED", 2),
])

LIGHT_STATE = Struct("LightState",
                     description="LED pattern. Colors have 5 bits each of red, green and blue, and an IR bit.",
                     arguments=[
    UInt16Argument("on_color", description="Color while on."),
    UInt16Argument("off_color", description="Color while off."),
    UInt8Argument("on_frames", description="Number of frames to stay on."),
    UInt8Argument("off_frames", description="Number of frames to stay off."),
    UInt8Argument("transition_on_frames", description="Number of frames to fade from off to on."),
    UInt8Argument("transition_off_frames", description="Number of frames to fade from on to off."),
    Int16Argument("offset", description="Phase offset in frames."),
])
PATH_SEGMENT_SPEED = Struct("PathSegmentSpeed", description="Path segment speed.", arguments=[
    FloatArgument("speed_mmps", description="Speed in millimeters per second."),
    FloatArgument("accel_mmps2", description="Acceleration in millimeters per second squared."),
    FloatArgument("decel_mmps2", description="Deceleration in millimeters per second squared."),
])


#: Cozmo protocol declaration.
PROTOCOL = Protocol(

    enums=[
        BODY_COLOR,
        NV_ENTRY_TAG,
        NV_OPERATION,
        NV_RESULT,
        UP_AXIS,
        OBJECT_TYPE,
        IMAGE_ENCODING,
        IMAGE_RESOLUTION,
        IMAGE_SEND_MODE,
        MOTOR_ID,
        PATH_EVENT_TYPE,
    ],

    structs=[
        LIGHT_STATE,
        PATH_SEGMENT_SPEED,
    ],

    packets=[
        Connect(),
        Disconnect(),
        Ping(),
        Keyframe(),

        Command(0x03, "LightStateCenter", group="lights", description="Set the center backpack lights.", arguments=[
            FArrayArgument("states", data_type=LIGHT_STATE, length=3,
                           description="Top, middle, and bottom light state."),
            UInt8Argument("unknown"),
        ]),
        Command(0x04, "CubeLights", group="objects",
                description="Set the lights of the cube selected with CubeId.", arguments=[
            FArrayArgument("states", data_type=LIGHT_STATE, length=4, description="One state per LED.")
        ]),
        Command(0x05, "ObjectConnect", group="objects",
                description="Connect an object, such as a cube, to a radio slot, or disconnect it.", arguments=[
            UInt32Argument("factory_id", description="Factory ID, or 0 to disconnect the slot."),
            UInt8Argument("object_id", description="Connection slot 0-3."),
        ]),
        Command(0x08, "StreamObjectAccel", group="objects",
                description="Enable or disable ObjectAccel events from an object.", arguments=[
            UInt32Argument("object_id"),
            BoolArgument("enable"),
        ]),
        Command(0x0a, "SetAccessoryDiscovery", group="objects",
                description="Enable or disable ObjectAvailable events from objects that are not connected.", arguments=[
            BoolArgument("enable")
        ]),
        Command(0x0b, "SetHeadLight", group="camera", description="Turn the IR head light on or off.", arguments=[
            BoolArgument("enable")
        ]),
        Command(0x10, "CubeId", group="objects",
                description="Select the cube for the next CubeLights command.", arguments=[
            UInt32Argument("object_id"),
            UInt8Argument("rotation_period_frames"),
        ]),
        Command(0x11, "LightStateSide", group="lights", description="Set the side backpack lights.", arguments=[
            FArrayArgument("states", data_type=LIGHT_STATE, length=2,
                           description="Left and right light state."),
            UInt8Argument("unknown"),
        ]),
        Command(0x25, "Enable", group="system", description="Power on the body."),
        Command(0x32, "DriveWheels", group="motors",
                description="Drive the left and right wheels at the given speeds.", arguments=[
            FloatArgument("lwheel_speed_mmps"),
            FloatArgument("rwheel_speed_mmps"),
            FloatArgument("lwheel_accel_mmps2"),
            FloatArgument("rwheel_accel_mmps2"),
        ]),
        Command(0x33, "DriveArc", group="motors", description="Drive along an arc, or turn in place.", arguments=[
            FloatArgument("speed", description="Speed in mm/s, or rad/s when turning in place."),
            FloatArgument("accel", description="Acceleration in mm/s^2, or rad/s^2 when turning in place."),
            Int16Argument("radius_mm",
                          description="Positive turns left. See robot.RADIUS_STRAIGHT and robot.RADIUS_TURN_IN_PLACE."),
        ]),
        Command(0x34, "MoveLift", group="motors", description="Move the lift at a speed.", arguments=[
            FloatArgument("speed_rad_per_sec"),
        ]),
        Command(0x35, "MoveHead", group="motors", description="Move the head at a speed.", arguments=[
            FloatArgument("speed_rad_per_sec"),
        ]),
        Command(0x36, "SetLiftHeight", group="motors", description="Move the lift to a height.", arguments=[
            FloatArgument("height_mm"),
            FloatArgument("max_speed_rad_per_sec", default=3.0),
            FloatArgument("accel_rad_per_sec2", default=20.0),
            FloatArgument("duration_sec"),
            UInt8Argument("action_id", description="Not present in v2214 and older."),
        ]),
        Command(0x37, "SetHeadAngle", group="motors", description="Move the head to an angle.", arguments=[
            FloatArgument("angle_rad"),
            FloatArgument("max_speed_rad_per_sec", default=15.0),
            FloatArgument("accel_rad_per_sec2", default=20.0),
            FloatArgument("duration_sec"),
            UInt8Argument("action_id", description="Not present in v2214 and older."),
        ]),
        Command(0x39, "TurnInPlace", group="motors",
                description="Turn in place by an angle, or to an absolute heading.", arguments=[
            FloatArgument("angle_rad"),
            FloatArgument("speed_rad_per_sec"),
            FloatArgument("accel_rad_per_sec2"),
            FloatArgument("angle_tolerance_rad"),
            UInt8Argument("unknown4"),
            UInt8Argument("unknown5"),
            BoolArgument("is_absolute", description="Turn to an absolute heading instead of by an angle."),
            UInt8Argument("action_id"),
        ]),
        Command(0x3b, "StopAllMotors", group="motors", description="Stop all motors."),
        Command(0x3c, "ClearPath", group="motors", description="Clear the path to follow.", arguments=[
            UInt16Argument("unknown"),
        ]),
        Command(0x3d, "AppendPathSegLine", group="motors",
                description="Add a straight segment to the path.", arguments=[
            FloatArgument("from_x"),
            FloatArgument("from_y"),
            FloatArgument("to_x"),
            FloatArgument("to_y"),
            FloatArgument("speed_mmps"),        # TODO: PathSegmentSpeed
            FloatArgument("accel_mmps2"),
            FloatArgument("decel_mmps2"),
        ]),
        Command(0x3e, "AppendPathSegArc", group="motors", description="Add an arc segment to the path.", arguments=[
            FloatArgument("center_x"),
            FloatArgument("center_y"),
            FloatArgument("radius_mm"),
            FloatArgument("start_angle_rad"),
            FloatArgument("sweep_rad"),
            FloatArgument("speed_mmps"),        # TODO: PathSegmentSpeed
            FloatArgument("accel_mmps2"),
            FloatArgument("decel_mmps2"),
        ]),
        Command(0x3f, "AppendPathSegPointTurn", group="motors",
                description="Add a turn in place to the path.", arguments=[
            FloatArgument("x"),
            FloatArgument("y"),
            FloatArgument("angle_rad"),
            FloatArgument("angle_tolerance_rad"),
            FloatArgument("speed_mmps"),        # TODO: PathSegmentSpeed
            FloatArgument("accel_mmps2"),
            FloatArgument("decel_mmps2"),
            BoolArgument("unknown")
        ]),
        Command(0x40, "TrimPath", group="motors",
                description="Remove segments from the start and the end of the path.", arguments=[
            UInt8Argument("head"),
            UInt8Argument("tail"),
        ]),
        Command(0x41, "ExecutePath", group="motors", description="Start following the path.", arguments=[
            UInt16Argument("event_id", description="Reported in PathFollowingEvent."),
            BoolArgument("unknown"),
        ]),
        Command(0x45, "SetOrigin", group="localization", description="Set the pose origin.", arguments=[
            UInt32Argument("unknown0"),
            UInt32Argument("pose_frame_id"),
            UInt32Argument("pose_origin_id", default=1),
            FloatArgument("pose_x"),
            FloatArgument("pose_y"),
            UInt32Argument("unknown5", default=0x80000000),
        ]),
        Command(0x4b, "SyncTime", group="system", description="Synchronize the robot time.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("unknown"),
            # UInt32Argument("unknown2"),             # Available in v2214.
        ]),
        Command(0x4c, "EnableCamera", group="camera", description="Enable or disable camera images.", arguments=[
            EnumArgument("image_send_mode", IMAGE_SEND_MODE, default=1),
            EnumArgument("image_resolution", IMAGE_RESOLUTION, default=4),
        ]),
        Command(0x57, "SetCameraParams", group="camera", description="Set the camera gain and exposure.", arguments=[
            FloatArgument("gain"),
            UInt16Argument("exposure_ms"),
            BoolArgument("auto_exposure_enabled"),
        ]),
        Command(0x58, "StartMotorCalibration", group="motors",
                description="Calibrate the head and lift motors.", arguments=[
            BoolArgument("head"),
            BoolArgument("lift"),
        ]),
        Command(0x60, "EnableStopOnCliff", group="motors",
                description="Enable or disable stopping at cliffs.", arguments=[
            BoolArgument("enable"),
        ]),
        Command(0x64, "SetRobotVolume", group="audio", description="Set the speaker volume.", arguments=[
            UInt16Argument("level", description="0-65535."),
        ]),
        Command(0x66, "EnableColorImages", group="camera",
                description="Enable color camera images instead of grayscale.", arguments=[
            BoolArgument("enable"),
        ]),
        Command(0x81, "NvStorageOp", group="nv",
                description="Read, write or erase non-volatile storage. The robot replies with NvStorageOpResult.",
                arguments=[
            EnumArgument("tag", NV_ENTRY_TAG, data_type=UInt32Argument(), default=0xffffffff),
            Int32Argument("length"),
            EnumArgument("op", NV_OPERATION, data_type=UInt8Argument()),
            UInt8Argument("unknown"),
            VArrayArgument("data"),
        ]),
        Command(0x8d, "AbortAnimation", group="anim", description="Clear the animation buffer."),
        Command(0x8e, "OutputAudio", group="audio",
                description="One animation frame with audio. See docs/audio.md.", arguments=[
            FArrayArgument("samples", length=744, description="744 samples at 22,320 Hz."),
        ]),
        Command(0x8f, "OutputSilence", group="audio", description="One animation frame without audio."),
        Command(0x91, "RecordHeading", group="anim",
                description="Record the current heading for TurnToRecordedHeading."),
        Command(0x92, "TurnToRecordedHeading", group="anim",
                description="Turn to a heading relative to the recorded heading.", arguments=[
            Int16Argument("offset_deg", description="Added to the recorded heading."),
            Int16Argument("speed_deg_per_sec"),
            Int16Argument("accel_deg_per_sec_2", default=1000),
            Int16Argument("decel_deg_per_sec_2", default=1000),
            UInt16Argument("tolerance_deg", default=2),
            UInt16Argument("num_half_revs"),
            BoolArgument("use_shortest_dir"),
        ]),
        Command(0x93, "AnimHead", group="anim",
                description="Move the head to an angle over a duration, in an animation.", arguments=[
            UInt16Argument("duration_ms"),
            Int8Argument("angle_deg"),
        ]),
        Command(0x94, "AnimLift", group="anim",
                description="Move the lift to a height over a duration, in an animation.", arguments=[
            UInt16Argument("duration_ms"),
            UInt8Argument("height_mm"),
        ]),
        Command(0x97, "DisplayImage", group="display",
                description="Show a 128x32 run-length encoded image on the display.", arguments=[
            VArrayArgument("image"),
        ]),
        Command(0x98, "AnimBackpackLights", group="anim",
                description="Set the backpack lights, in an animation.", arguments=[
            FArrayArgument("colors", data_type=UInt16Argument(), length=5,
                           description="Left, front, middle, back, and right."),
        ]),
        Command(0x99, "AnimBody", group="anim",
                description="Drive along an arc, or turn in place, in an animation.", arguments=[
            Int16Argument("speed", description="Speed in mm/s, or degrees per second when turning in place."),
            Int16Argument("radius_mm", description="0 turns in place. 32767 drives straight."),
        ]),
        Command(0x9a, "EndAnimation", group="anim",
                description="End the active animation tracks and stop body motion."),
        Command(0x9b, "StartAnimation", group="anim",
                description="Start an animation. The robot replies with AnimationStarted.", arguments=[
            UInt8Argument("anim_id")
        ]),
        Command(0x9f, "InitAnimController", group="system",
                description="Initialize the animation controller. The robot then sends AnimationState events."),
        Command(0xa9, "ShutdownRobot", group="system", description="Turn the robot off."),
        Command(0xae, "WifiOff", group="system", arguments=[
            BoolArgument("enable"),
        ]),
        Command(0xaf, "FirmwareUpdate", group="firmware", description="Firmware update chunk.", arguments=[
            UInt16Argument("chunk_id"),
            FArrayArgument("data", length=1024)
        ]),

        Command(0xb0, "DebugData", group="debug", description="Robot log message.", arguments=[
            UInt16Argument("format_id", description="AnkiLogStringTables.json formatTable key."),
            UInt16Argument("unused", description="Always 0."),
            UInt16Argument("name_id", description="AnkiLogStringTables.json nameTable key."),
            Int8Argument("level", description="Log level. Observed: -1, 1, 2, 3, 5."),
            VArrayArgument("args", data_type=UInt32Argument(), length_type=UInt8Argument())
        ]),
        Command(0xb4, "ObjectMoved", group="objects", description="An object started moving.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("object_id"),
            FloatArgument("active_accel_x"),
            FloatArgument("active_accel_y"),
            FloatArgument("active_accel_z"),
            EnumArgument("axis_of_accel", UP_AXIS, data_type=UInt8Argument(), default=7),
        ]),
        Command(0xb5, "ObjectStoppedMoving", group="objects", description="An object stopped moving.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("object_id"),
        ]),
        Command(0xb6, "ObjectTapped", group="objects", description="An object was tapped.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("object_id"),
            UInt8Argument("num_taps"),
            UInt8Argument("tap_time"),
            Int8Argument("tap_neg"),
            Int8Argument("tap_pos"),
        ]),
        Command(0xb9, "ObjectTapFiltered", group="objects", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("object_id"),
            UInt8Argument("time"),
            UInt8Argument("intensity"),
        ]),
        Command(0xc4, "AcknowledgeAction", group="motors",
                description="Acknowledges a motion command with an action ID.", arguments=[
            UInt8Argument("action_id"),
        ]),
        Command(0xc2, "RobotDelocalized", group="localization", description="The robot lost track of its position."),
        Command(0xc3, "RobotPoked", group="localization", description="The robot was poked."),
        Command(0xc6, "PathFollowingEvent", group="motors",
                description="Path following started, was interrupted or completed.", arguments=[
            UInt16Argument("event_id"),
            EnumArgument("event_type", PATH_EVENT_TYPE, data_type=UInt8Argument()),
        ]),
        Command(0xc9, "HardwareInfo", group="system",
                description="Head hardware information, sent on connection.", arguments=[
            UInt32Argument("serial_number_head", description="Head serial number."),
            UInt8Argument("unknown1"),
            UInt8Argument("unknown2"),
        ]),
        Command(0xca, "AnimationStarted", group="anim", description="An animation started.", arguments=[
            UInt8Argument("anim_id")
        ]),
        Command(0xcb, "AnimationEnded", group="anim", description="An animation ended.", arguments=[
            UInt8Argument("anim_id")
        ]),
        Command(0xcd, "NvStorageOpResult", group="nv", description="Result of an NvStorageOp.", arguments=[
            EnumArgument("tag", NV_ENTRY_TAG, data_type=UInt32Argument(), default=0xffffffff),
            Int32Argument("length"),
            EnumArgument("op", NV_OPERATION, data_type=UInt8Argument()),
            EnumArgument("result", NV_RESULT, data_type=Int8Argument()),
            VArrayArgument("data"),
        ]),
        Command(0xce, "ObjectPowerLevel", group="objects", description="Object battery level.", arguments=[
            UInt32Argument("object_id"),
            UInt32Argument("missed_packets"),
            UInt8Argument("battery_level"),
        ]),
        Command(0xd0, "ObjectConnectionState", group="objects",
                description="An object connected or disconnected.", arguments=[
            UInt32Argument("object_id"),
            UInt32Argument("factory_id"),
            EnumArgument("object_type", OBJECT_TYPE, data_type=Int32Argument(), default=-1),
            BoolArgument("connected"),
        ]),
        Command(0xd1, "MotorCalibration", group="motors",
                description="Motor calibration started or finished.", arguments=[
            EnumArgument("motor_id", MOTOR_ID, data_type=UInt8Argument()),
            BoolArgument("calib_started"),
            BoolArgument("auto_started"),
        ]),
        Command(0xd7, "ObjectUpAxisChanged", group="objects",
                description="An object was turned to another side.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("object_id"),
            EnumArgument("axis", UP_AXIS, data_type=UInt8Argument(), default=7),
        ]),
        Command(0xd8, "MotorAutoEnabled", group="motors",
                description="The robot disabled or re-enabled the head or lift motor, e.g. to protect a blocked motor.",
                arguments=[
            EnumArgument("motor_id", MOTOR_ID, data_type=UInt8Argument()),
            BoolArgument("enabled"),
        ]),
        Command(0xdb, "ButtonPressed", group="system",
                description="The backpack button was pressed or released. Newer models only.", arguments=[
            BoolArgument("pressed"),
        ]),
        Command(0xdd, "FallingStarted", group="localization", description="The robot started falling.", arguments=[
            UInt32Argument("unknown"),
        ]),
        Command(0xde, "FallingStopped", group="localization", description="The robot stopped falling.", arguments=[
            UInt32Argument("unknown"),
            UInt32Argument("duration_ms"),
            FloatArgument("impact_intensity"),
        ]),
        Command(0xed, "BodyInfo", group="system",
                description="Body hardware information, sent after Enable.", arguments=[
            UInt32Argument("serial_number"),
            UInt32Argument("body_hw_version", description="Production units report 5. Development units report 7."),
            EnumArgument("body_color", BODY_COLOR, data_type=Int32Argument(), default=-1),
        ]),
        Command(0xee, "FirmwareSignature", group="system",
                description="Firmware version, sent on connection.", arguments=[
            UInt16Argument("unknown", description="Last 2 bytes of head s/n?"),
            StringArgument("signature"),
        ]),
        Command(0xef, "FirmwareUpdateResult", group="firmware", description="Firmware update progress.", arguments=[
            UInt32Argument("byte_count"),
            UInt16Argument("chunk_id"),
            UInt8Argument("status", description="0=OK; 0x0a=complete?"),
        ]),

        Event(0xf0, "RobotState", group="state", description="Robot state.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("pose_frame_id"),
            UInt32Argument("pose_origin_id"),
            FloatArgument("pose_x"),
            FloatArgument("pose_y"),
            FloatArgument("pose_z"),
            FloatArgument("pose_angle_rad"),
            FloatArgument("pose_pitch_rad"),
            FloatArgument("lwheel_speed_mmps"),
            FloatArgument("rwheel_speed_mmps"),
            FloatArgument("head_angle_rad"),
            FloatArgument("lift_angle_rad", description="Lift arm angle in radians."),
            FloatArgument("accel_x"),
            FloatArgument("accel_y"),
            FloatArgument("accel_z"),
            FloatArgument("gyro_x"),
            FloatArgument("gyro_y"),
            FloatArgument("gyro_z"),
            FloatArgument("battery_voltage", description="Battery voltage in volts."),
            UInt32Argument("status", description="Status flags. See robot.RobotStatusFlag."),
            FArrayArgument("cliff_data_raw", data_type=UInt16Argument(), length=4,
                           description="Raw cliff sensor readings."),
            UInt16Argument("backpack_touch_sensor_raw", description="Raw backpack touch sensor reading."),
            UInt8Argument("curr_path_segment"),
        ]),
        Event(0xf1, "AnimationState", group="state", description="Animation playback state.", arguments=[
            UInt32Argument("timestamp"),
            Int32Argument("num_anim_bytes_played"),
            Int32Argument("num_audio_frames_played"),
            UInt8Argument("enabled_anim_tracks"),
            UInt8Argument("tag"),
            UInt8Argument("client_drop_count", description="Not present in v2214 and older."),
        ]),
        Event(0xf2, "ImageChunk", group="state", description="Part of a camera image.", arguments=[
            UInt32Argument("frame_timestamp"),
            UInt32Argument("image_id"),
            UInt32Argument("chunk_debug"),
            EnumArgument("image_encoding", IMAGE_ENCODING),
            EnumArgument("image_resolution", IMAGE_RESOLUTION),
            UInt8Argument("image_chunk_count"),
            UInt8Argument("chunk_id"),
            UInt16Argument("status"),
            VArrayArgument("data"),
        ]),
        Event(0xf3, "ObjectAvailable", group="state",
              description="An object that is not connected announced itself. See SetAccessoryDiscovery.", arguments=[
            UInt32Argument("factory_id"),
            EnumArgument("object_type", OBJECT_TYPE, data_type=Int32Argument(), default=-1),
            Int8Argument("rssi", description="Received signal strength."),
        ]),
        Event(0xf4, "ImageImuData", group="state", arguments=[
            UInt32Argument("image_id"),
            FloatArgument("rate_x"),
            FloatArgument("rate_y"),
            FloatArgument("rate_z"),
            UInt8Argument("line_2_number"),
        ]),
        Event(0xf5, "ObjectAccel", group="state",
              description="Object accelerometer reading. See StreamObjectAccel.", arguments=[
            UInt32Argument("timestamp"),
            UInt32Argument("object_id"),
            FloatArgument("accel_x"),
            FloatArgument("accel_y"),
            FloatArgument("accel_z"),
        ]),
    ]

)
