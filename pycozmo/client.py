"""

Cozmo protocol client and high-level API.

"""

from collections.abc import Iterable
from functools import partial
from threading import Event
from typing import TYPE_CHECKING, Any
import json
import math
import pathlib
import time
import io

import numpy as np
from PIL import Image

from .logger import logger, logger_robot, logger_animation
from . import protocol_encoder
from . import protocol_utils
from . import event
from . import camera
from . import vision
from . import objects
from . import util
from . import robot
from . import exception
from . import filter
from . import protocol_declaration
from . import conn
from . import lights
from . import image_encoder
from . import anim
from . import anim_encoder
from . import anim_audio
from . import audio
from . import anim_controller
from . import robot_debug
from . import singing
from .audiokinetic import exception as audiokinetic_exception
from .audiokinetic import midi
from .audiokinetic import resolver
from .audiokinetic import soundbanksinfo

if TYPE_CHECKING:
    from .behavior import Behavior


__all__ = [
    "Client",
]


# Tempos of the singing animations, in beats per minute.
SINGING_TEMPOS = (80, 100, 120)
# Cozmo raises its head to sing without dancing.
SINGING_HEAD_ANGLE_DEG = 30
SINGING_HEAD_DURATION_MS = 300


class Client(event.Dispatcher):
    """ Cozmo protocol client and high-level API class. """

    def __init__(self,
                 robot_addr: tuple[str, int] | None = None,
                 protocol_log_messages: list[str] | None = None,
                 auto_initialize: bool = True,
                 enable_animations: bool = True,
                 enable_procedural_face: bool = True) -> None:
        super().__init__()
        # Whether to automatically initialize the robot when connection is established.
        self.auto_initialize = bool(auto_initialize)
        self._robot_ready = Event()

        self.conn = conn.Connection(robot_addr, protocol_log_messages)
        self.conn.add_child_dispatcher(self)
        self.anim_controller = anim_controller.AnimationController(self)
        self.anim_controller.enable_animations(auto_initialize and enable_animations)
        self.anim_controller.enable_procedural_face(auto_initialize and enable_animations and enable_procedural_face)

        self.serial_number_head: int | None = None
        self.robot_fw_sig: dict[str, Any] | None = None
        self.serial_number: int | None = None
        self.body_hw_version: int | None = None
        self.body_color: protocol_encoder.BodyColor | None = None
        # Camera parameters.
        self.camera_config: camera.CameraConfig | None = None
        self.vision = vision.Vision(self)
        # Saved object IDs.
        self.saved_objects: list[int] = []
        # Robot state
        # Heading in X-Y plane.
        self.pose_frame_id = 0
        self.pose = util.Pose(0.0, 0.0, 0.0, angle_z=util.Angle(radians=0.0), origin_id=1)
        self.pose_pitch = util.Angle(radians=0.0)
        self.head_angle = util.Angle(radians=robot.MIN_HEAD_ANGLE.radians)
        self.left_wheel_speed = util.Speed(mmps=0.0)
        self.right_wheel_speed = util.Speed(mmps=0.0)
        self.lift_position = robot.LiftPosition(height=robot.MIN_LIFT_HEIGHT)
        self.battery_voltage = 0.0
        self.accel = util.Vector3(0.0, 0.0, 0.0)
        self.gyro = util.Vector3(0.0, 0.0, 0.0)
        self.robot_status = 0
        self.robot_orientation = robot.RobotOrientation.ON_THREADS
        self.is_picked_up = False
        self.is_on_charger = False
        self.is_charging = False
        # Raw cliff sensor readings. Cozmo has one cliff sensor, at index 0.
        self.cliff_data_raw: tuple[int, ...] = (0, 0, 0, 0)
        # Whether the head and lift motors are enabled. The robot disables them when they are forced out of position.
        self.head_motor_enabled = True
        self.lift_motor_enabled = True
        # Animation state
        self.num_anim_bytes_played = 0
        self.num_audio_frames_played = 0
        self.enabled_anim_tracks = 0
        self.tag = 0
        self.client_drop_count = 0
        # Camera state
        self.last_image_timestamp: int | None = None
        # Object state
        self.available_objects: dict[int, objects.Object] = dict()
        self.connected_objects: dict[int, dict[str, Any]] = dict()
        # Filters
        self.packet_type_filter = filter.Filter()
        self.packet_type_filter.deny_ids({protocol_declaration.PacketType.PING.value})
        self.packet_id_filter = filter.Filter()
        self._reset_partial_state()
        # Animations
        self._clip_metadata: dict[str, anim_encoder.ClipMetadata] = {}
        self._clips: dict[str, anim_encoder.AnimClip] = {}
        self._ppclips: dict[str, anim.PreprocessedClip] = {}
        self._next_anim_id = 1
        self.animation_groups: dict[str, anim.AnimationGroup] = {}
        # Mixes animation sound. Created by load_anims(), if Cozmo's sound resources are available.
        self.anim_audio_mixer: anim_audio.AnimAudioMixer | None = None
        # Cozmo's singing voice and songs, by name. Loaded by load_anims(), if Cozmo's sound resources are available.
        self.singing_voice: singing.SingingVoice | None = None
        self.songs: dict[str, midi.MidiTrack] = {}

    def start(self) -> None:
        """ Start the connection and animation threads. """
        logger.debug("Starting client...")
        self.add_handler(protocol_encoder.HardwareInfo, self._on_hardware_info)
        self.add_handler(protocol_encoder.FirmwareSignature, self._on_firmware_signature)
        self.add_handler(protocol_encoder.BodyInfo, self._on_body_info)
        self.add_handler(protocol_encoder.ImageChunk, self._on_image_chunk)
        self.add_handler(protocol_encoder.RobotState, self._on_robot_state)
        self.add_handler(protocol_encoder.AnimationState, self._on_animation_state)
        self.add_handler(protocol_encoder.ObjectAvailable, self._on_object_available)
        self.add_handler(protocol_encoder.ObjectConnectionState, self._on_object_connection_state)
        self.add_handler(protocol_encoder.ObjectTapped, self._on_object_tapped)
        self.add_handler(protocol_encoder.DebugData, self._on_debug_data)
        self.add_handler(protocol_encoder.NvStorageOpResult, self._on_nv_storage_op_result)
        self.add_handler(protocol_encoder.MotorAutoEnabled, self._on_motor_auto_enabled)
        self.add_handler(event.EvtRobotPickedUpChange, self._on_robot_picked_up)
        self.add_handler(event.EvtRobotOnChargerChange, self._on_robot_on_charger)
        self.add_handler(event.EvtRobotChargingChange, self._on_robot_charging)
        self.conn.start()

    def stop(self) -> None:
        """ Stop the connection and animation threads. """
        logger.debug("Stopping client...")
        self.vision.stop()
        self.conn.stop()
        self.anim_controller.stop()
        self.del_all_handlers()

    def connect(self) -> None:
        """ Start connecting to the robot. Use wait_for_robot() to wait for the connection. """
        logger.debug("Connecting...")
        self._robot_ready.clear()
        self.conn.connect()

    def disconnect(self) -> None:
        """ Disconnect from the robot. """
        logger.debug("Disconnecting...")
        self.conn.disconnect()

    def _enable_robot(self) -> None:
        # Enable
        pkt = protocol_encoder.Enable()
        self.conn.send(pkt)
        self.conn.send(pkt)  # This repetition seems to trigger BodyInfo

    def _initialize_robot(self) -> None:
        # Get camera configuration
        pkt: protocol_encoder.Packet = protocol_encoder.NvStorageOp(
            tag=protocol_encoder.NvEntryTag.NVEntry_CameraCalib, length=1, op=protocol_encoder.NvOperation.NVOP_READ)
        self.conn.send(pkt)
        # Set world frame origin to (0,0,0), frame ID to 0, and origin ID to 1.
        pkt = protocol_encoder.SetOrigin()
        self.conn.send(pkt)
        # Set timestamp to 0. Also enables RobotState and ObjectAvailable events. Requires Enable (0x25).
        pkt = protocol_encoder.SyncTime()
        self.conn.send(pkt)

        # TODO: Proper waiting for motor calibration to complete.
        time.sleep(0.5)

        self.anim_controller.start()

    def _on_hardware_info(self, cli: Any, pkt: protocol_encoder.HardwareInfo) -> None:
        del cli
        self.serial_number_head = pkt.serial_number_head

    def _on_firmware_signature(self, cli: Any, pkt: protocol_encoder.FirmwareSignature) -> None:
        del cli
        fw_sig = json.loads(pkt.signature)
        self.robot_fw_sig = fw_sig
        logger.info("Firmware version %s.", fw_sig["version"])
        if fw_sig.get("build") == "FACTORY":
            logger.warning("Factory/recovery firmware detected. Functionality is degraded.")
        elif fw_sig["version"] < protocol_declaration.FIRMWARE_VERSION:
            logger.warning(
                "Old firmware detected. PyCozmo works best with v{}. Functionality may be degraded.".format(
                    protocol_declaration.FIRMWARE_VERSION))
        self._enable_robot()

    def _on_body_info(self, cli: Any, pkt: protocol_encoder.BodyInfo) -> None:
        del cli
        self.serial_number = pkt.serial_number
        self.body_hw_version = pkt.body_hw_version
        self.body_color = pkt.body_color
        logger.info("Body S/N 0x%08x, HW version %i, color %i.",
                    pkt.serial_number, pkt.body_hw_version, pkt.body_color.value)
        if self.auto_initialize:
            self._initialize_robot()
        self._robot_ready.set()
        if self.auto_initialize:
            self.dispatch(event.EvtRobotReady, self)
        self.dispatch(event.EvtRobotFound, self)

    def wait_for_robot(self, timeout: float = 5.0) -> None:
        """ Wait for the robot and any automatic initialization. Raises ConnectionTimeout on timeout. """
        if not self._robot_ready.wait(timeout):
            if self.robot_fw_sig and self.auto_initialize:
                raise exception.ConnectionTimeout("Failed to initialize Cozmo.")
            raise exception.ConnectionTimeout("Failed to connect to Cozmo.")

    def _reset_partial_state(self) -> None:
        self._partial_image_timestamp: int | None = None
        self._partial_data = bytearray()
        self._partial_image_id: int | None = None
        self._partial_invalid = False
        self._partial_image_encoding: protocol_encoder.ImageEncoding | None = None
        self._partial_image_resolution: protocol_encoder.ImageResolution | None = None
        self._last_chunk_id = -1

    def _on_image_chunk(self, cli: Any, pkt: protocol_encoder.ImageChunk) -> None:
        del cli
        if self._partial_image_id is not None and pkt.chunk_id == 0:
            if not self._partial_invalid:
                logger.debug("Lost final chunk of image - discarding.")
            self._partial_image_id = None

        if self._partial_image_id is None:
            if pkt.chunk_id != 0:
                if not self._partial_invalid:
                    logger.debug("Received chunk of broken image.")
                self._partial_invalid = True
                return
            # Discard any previous in-progress image
            self._reset_partial_state()
            self._partial_image_id = pkt.image_id
            self._partial_image_encoding = protocol_encoder.ImageEncoding(pkt.image_encoding)
            self._partial_image_resolution = protocol_encoder.ImageResolution(pkt.image_resolution)

        if pkt.chunk_id != (self._last_chunk_id + 1) or pkt.image_id != self._partial_image_id:
            logger.debug("Image missing chunks - discarding (last_chunk_id=%d partial_image_id=%s).",
                         self._last_chunk_id, self._partial_image_id)
            self._reset_partial_state()
            self._partial_invalid = True
            return

        self._partial_data.extend(pkt.data)
        self._last_chunk_id = pkt.chunk_id
        # The first chunks of an image carry a frame timestamp of 0. Keep the one from the last chunk.
        self._partial_image_timestamp = pkt.frame_timestamp

        if pkt.chunk_id == pkt.image_chunk_count - 1:
            self._process_completed_image()
            self._reset_partial_state()

    def _process_completed_image(self) -> None:
        if not self._partial_data or self._partial_image_resolution is None:
            return
        data = bytes(self._partial_data)

        # The first byte of the image is whether or not it is in color
        is_color_image = data[0] != 0

        if self._partial_image_encoding == protocol_encoder.ImageEncoding.JPEGMinimizedGray:
            width, height = camera.RESOLUTIONS[self._partial_image_resolution]
            mini = np.frombuffer(data, dtype=np.uint8)

            if is_color_image:
                # Color images are half width
                width = width // 2
                data = camera.minicolor_to_jpeg(mini, width, height).tobytes()
            else:
                data = camera.minigray_to_jpeg(mini, width, height).tobytes()

        image = Image.open(io.BytesIO(data)).convert('RGB')

        # Color images need to be resized to the proper resolution
        if is_color_image:
            size = camera.RESOLUTIONS[self._partial_image_resolution]
            image = image.resize(size)

        self.last_image_timestamp = self._partial_image_timestamp
        self.dispatch(event.EvtNewRawCameraImage, self, image)

    @property
    def is_moving(self) -> bool:
        """ Whether the robot reported its IS_MOVING flag in the latest state. """
        return bool(self.robot_status & robot.RobotStatusFlag.IS_MOVING)

    @property
    def are_wheels_moving(self) -> bool:
        """ Whether the robot reported its ARE_WHEELS_MOVING flag in the latest state. """
        return bool(self.robot_status & robot.RobotStatusFlag.ARE_WHEELS_MOVING)

    @property
    def is_anim_buffer_full(self) -> bool:
        """ Whether the robot reported its IS_ANIM_BUFFER_FULL flag in the latest state. """
        return bool(self.robot_status & robot.RobotStatusFlag.IS_ANIM_BUFFER_FULL)

    @property
    def is_pathing(self) -> bool:
        """ Whether the robot reports that it is following a path. """
        return bool(self.robot_status & robot.RobotStatusFlag.IS_PATHING)

    @property
    def is_head_in_pos(self) -> bool:
        """ Whether the robot reports that its head is at the target position. """
        return bool(self.robot_status & robot.RobotStatusFlag.HEAD_IN_POS)

    @property
    def is_lift_in_pos(self) -> bool:
        """ Whether the robot reports that its lift is at the target position. """
        return bool(self.robot_status & robot.RobotStatusFlag.LIFT_IN_POS)

    @property
    def is_falling(self) -> bool:
        """ Whether the robot reports a fall in the latest state. """
        return bool(self.robot_status & robot.RobotStatusFlag.IS_FALLING)

    @property
    def is_cliff_detected(self) -> bool:
        """ Whether the robot reports a cliff in the latest state. """
        return bool(self.robot_status & robot.RobotStatusFlag.CLIFF_DETECTED)

    def _on_robot_state(self, cli: Any, pkt: protocol_encoder.RobotState) -> None:
        del cli
        self.pose_frame_id = pkt.pose_frame_id
        self.pose = util.Pose(pkt.pose_x, pkt.pose_y, pkt.pose_z,
                              angle_z=util.Angle(radians=pkt.pose_angle_rad), origin_id=pkt.pose_origin_id)
        self.pose_pitch = util.Angle(radians=pkt.pose_pitch_rad)
        self.head_angle = util.Angle(radians=pkt.head_angle_rad)
        self.left_wheel_speed = util.Speed(mmps=pkt.lwheel_speed_mmps)
        self.right_wheel_speed = util.Speed(mmps=pkt.rwheel_speed_mmps)
        self.lift_position = robot.LiftPosition(angle=util.Angle(radians=pkt.lift_angle_rad))
        self.battery_voltage = pkt.battery_voltage
        self.accel = util.Vector3(pkt.accel_x, pkt.accel_y, pkt.accel_z)
        self.gyro = util.Vector3(pkt.gyro_x, pkt.gyro_y, pkt.gyro_z)
        self.cliff_data_raw = tuple(pkt.cliff_data_raw)
        old_status = self.robot_status
        self.robot_status = pkt.status
        old_orientation = self.robot_orientation
        robot_orientation = robot.get_orientation(self.accel, self.head_angle, old_orientation)
        self.robot_orientation = robot_orientation
        self.dispatch(event.EvtRobotStateUpdated, self)
        # Dispatch status flag change events.
        for flag, evt in event.STATUS_EVENTS.items():
            if (old_status & flag) != (pkt.status & flag):
                state = (pkt.status & flag) != 0
                logger.debug("%s: %i", robot.RobotStatusFlagNames[flag], state)
                self.dispatch(evt, self, state)
        if old_orientation != robot_orientation:
            self.dispatch(event.EvtRobotOrientationChange, self, robot_orientation)

    def _on_robot_picked_up(self, cli: Any, state: bool) -> None:
        del cli
        if state:
            self.is_picked_up = True
        else:
            # Robot put down - reset world frame origin.
            self.is_picked_up = False
            pkt = protocol_encoder.SetOrigin(
                pose_frame_id=self.pose_frame_id + 1, pose_origin_id=self.pose.origin_id + 1)
            self.conn.send(pkt)

    def _on_robot_on_charger(self, cli: Any, state: bool) -> None:
        del cli
        self.is_on_charger = state

    def _on_robot_charging(self, cli: Any, state: bool) -> None:
        del cli
        self.is_charging = state

    def _on_motor_auto_enabled(self, cli: Any, pkt: protocol_encoder.MotorAutoEnabled) -> None:
        del cli
        if pkt.motor_id == protocol_encoder.MotorID.MOTOR_HEAD:
            self.head_motor_enabled = pkt.enabled
            self.dispatch(event.EvtHeadMotorEnabledChange, self, pkt.enabled)
        elif pkt.motor_id == protocol_encoder.MotorID.MOTOR_LIFT:
            self.lift_motor_enabled = pkt.enabled
            self.dispatch(event.EvtLiftMotorEnabledChange, self, pkt.enabled)

    def _on_animation_state(self, cli: Any, pkt: protocol_encoder.AnimationState) -> None:
        del cli
        self.num_anim_bytes_played = pkt.num_anim_bytes_played
        self.num_audio_frames_played = pkt.num_audio_frames_played
        self.enabled_anim_tracks = pkt.enabled_anim_tracks
        self.tag = pkt.tag
        self.client_drop_count = pkt.client_drop_count

    def _on_object_available(self, cli: Any, pkt: protocol_encoder.ObjectAvailable) -> None:
        del cli
        factory_id = pkt.factory_id
        object_type = protocol_encoder.ObjectType(pkt.object_type)
        obj = objects.Object(factory_id=factory_id, object_type=object_type)
        if factory_id not in self.available_objects:
            self.available_objects[factory_id] = obj
            logger.debug("Object of type %s with S/N 0x%08x available.", str(obj.object_type), obj.factory_id)

    def _on_object_connection_state(self, cli: Any, pkt: protocol_encoder.ObjectConnectionState) -> None:
        del cli
        if pkt.connected:
            obj = {"factory_id": pkt.factory_id, "object_type": pkt.object_type}
            if self.connected_objects.get(pkt.object_id) == obj:
                return
            self.connected_objects[pkt.object_id] = obj
        else:
            previous = self.connected_objects.pop(pkt.object_id, None)
            if previous is None:
                return
            # Preserve the identity of the disconnected object even if the packet omits it.
            obj = previous
        self.dispatch(event.EvtObjectConnectedChange, self, pkt.object_id, obj["factory_id"], obj["object_type"],
                      pkt.connected)

    def _on_object_tapped(self, cli: Any, pkt: protocol_encoder.ObjectTapped) -> None:
        del cli
        self.dispatch(event.EvtObjectTapped, self, pkt.object_id, pkt.timestamp, pkt.num_taps, pkt.tap_time,
                      pkt.tap_neg, pkt.tap_pos)

    def _on_debug_data(self, cli: Any, pkt: protocol_encoder.DebugData) -> None:
        del cli
        msg = robot_debug.get_debug_message(pkt.name_id, pkt.format_id, pkt.args)
        logger_robot.log(robot_debug.get_log_level(pkt.level), msg)

    def _on_nv_storage_op_result(self, cli: Any, pkt: protocol_encoder.NvStorageOpResult) -> None:
        logger.debug("NV storage operation result: {}".format(pkt))
        if pkt.op == protocol_encoder.NvOperation.NVOP_READ:
            if pkt.result == protocol_encoder.NvResult.NV_OKAY:
                if pkt.tag == protocol_encoder.NvEntryTag.NVEntry_CameraCalib and len(pkt.data) == 56:
                    self.camera_config = camera.CameraConfig.from_calibration(bytes(pkt.data))
                    # Get saved cube IDs
                    req = protocol_encoder.NvStorageOp(
                        tag=protocol_encoder.NvEntryTag.NVEntry_SavedCubeIDs, length=28,
                        op=protocol_encoder.NvOperation.NVOP_READ)
                    self.conn.send(req)
                elif pkt.tag == protocol_encoder.NvEntryTag.NVEntry_SavedCubeIDs and len(pkt.data) == 28:
                    values = protocol_utils.BinaryReader(bytes(pkt.data)).read_farray("L", 7)
                    self.saved_objects = [value for value in values[-3:] if value]
                    logger.debug("Saved cube IDs: {}".format(
                        ", ".join("0x{:08x}".format(i) for i in self.saved_objects)))
                    # Remove handler.
                    self.del_handler(protocol_encoder.NvStorageOpResult, self._on_nv_storage_op_result)

    def set_head_angle(self, angle: float, accel: float = 10.0, max_speed: float = 10.0,
                       duration: float = 0.0) -> None:
        """ Move the head to an angle in radians, with acceleration and maximum speed in rad/s^2 and rad/s. """
        pkt = protocol_encoder.SetHeadAngle(angle_rad=angle, accel_rad_per_sec2=accel,
                                            max_speed_rad_per_sec=max_speed, duration_sec=duration)
        self.conn.send(pkt)

    def move_head(self, speed: float) -> None:
        """ Move the head at a speed in rad/s. Negative values move it down. """
        pkt = protocol_encoder.MoveHead(speed_rad_per_sec=speed)
        self.conn.send(pkt)

    def set_lift_height(self, height: float, accel: float = 10.0, max_speed: float = 10.0,
                        duration: float = 0.0) -> None:
        """ Move the lift to a height in mm, with acceleration and maximum speed in rad/s^2 and rad/s. """
        pkt = protocol_encoder.SetLiftHeight(height_mm=height, accel_rad_per_sec2=accel,
                                             max_speed_rad_per_sec=max_speed, duration_sec=duration)
        self.conn.send(pkt)

    def calibrate_motors(self, head: bool = True, lift: bool = True) -> None:
        """ Calibrate the head and lift motors. """
        pkt = protocol_encoder.StartMotorCalibration(head=head, lift=lift)
        self.conn.send(pkt)

    def move_lift(self, speed: float) -> None:
        """ Move the lift at a speed in rad/s. Negative values move it down. """
        pkt = protocol_encoder.MoveLift(speed_rad_per_sec=speed)
        self.conn.send(pkt)

    def drive_wheel_motors(self, l_wheel_speed: float, r_wheel_speed: float,
                           l_wheel_acc: float | None = None, r_wheel_acc: float | None = None) -> None:
        """
        Set wheel speeds in mm/s and return immediately. Each acceleration in mm/s^2 defaults to the
        corresponding speed, as in the Cozmo SDK. Use stop_all_motors() to stop or drive_wheels() for a timed move.
        """
        self.drive_wheels(l_wheel_speed, r_wheel_speed,
                          l_wheel_speed if l_wheel_acc is None else l_wheel_acc,
                          r_wheel_speed if r_wheel_acc is None else r_wheel_acc)

    def drive_wheels(self, lwheel_speed: float, rwheel_speed: float,
                     lwheel_acc: float = 0.0, rwheel_acc: float = 0.0,
                     duration: float | None = None) -> None:
        """
        Drive the wheels at speeds in mm/s, with accelerations in mm/s^2.
        If duration is given, stop after it or when the wait is interrupted.
        """
        pkt = protocol_encoder.DriveWheels(lwheel_speed_mmps=lwheel_speed, rwheel_speed_mmps=rwheel_speed,
                                           lwheel_accel_mmps2=lwheel_acc, rwheel_accel_mmps2=rwheel_acc)
        self.conn.send(pkt)
        self._wait_and_stop_motion(duration)

    def drive_off_charger_contacts(self, stop_event: Event | None = None) -> bool:
        """
        Drive forward for up to five seconds. Return whether the charger contacts separated.
        Wait for the first robot state before calling: is_on_charger is initially False.
        Set stop_event to stop driving early.
        """
        return self._drive_to_charger_state(False, 60.0, 5.0, stop_event)

    def backup_onto_charger(self, max_drive_time: float = 3.0, stop_event: Event | None = None) -> bool:
        """
        Back straight onto a charger directly behind the robot. Return whether the contacts connected.
        Wait for the first robot state before calling: is_on_charger is initially False.
        Stop after max_drive_time seconds or when stop_event is set.
        """
        return self._drive_to_charger_state(True, -30.0, max_drive_time, stop_event)

    def _drive_to_charger_state(self, on_charger: bool, speed: float, timeout: float, stop_event: Event | None) -> bool:
        if not math.isfinite(timeout):
            raise ValueError("Drive time must be finite.")
        if self.is_on_charger == on_charger:
            return True
        if stop_event is None:
            stop_event = Event()
        if timeout <= 0.0 or stop_event.is_set():
            return False
        deadline = time.monotonic() + timeout
        try:
            self.drive_wheels(speed, speed)
            while self.is_on_charger != on_charger:
                remaining = deadline - time.monotonic()
                if remaining <= 0.0 or stop_event.wait(min(remaining, 0.05)):
                    break
        finally:
            self.stop_all_motors()
        return self.is_on_charger == on_charger

    def drive_straight(self, distance_mm: float, speed_mmps: float) -> None:
        """ Drive straight for a distance (negative to drive backwards) and stop. Blocks until done. """
        if speed_mmps <= 0.0:
            raise ValueError("Speed must be positive.")
        speed = speed_mmps if distance_mm >= 0.0 else -speed_mmps
        self.drive_wheels(speed, speed, duration=abs(distance_mm) / speed_mmps)

    def drive_arc(self, speed_mmps: float, radius_mm: int, accel_mmps2: float = 0.0,
                  duration: float | None = None) -> None:
        """
        Drive along an arc with the given turning radius (positive to turn left, negative to turn right).
        Use robot.RADIUS_STRAIGHT to drive straight. If duration is given, stop after it or when interrupted.
        """
        if radius_mm == robot.RADIUS_TURN_IN_PLACE:
            raise ValueError("Use turn_in_place_at_speed() to turn in place.")
        pkt = protocol_encoder.DriveArc(speed=speed_mmps, accel=accel_mmps2, radius_mm=radius_mm)
        self.conn.send(pkt)
        self._wait_and_stop_motion(duration)

    def turn_in_place_at_speed(self, speed_rad_per_sec: float, accel_rad_per_sec2: float = 50.0,
                               duration: float | None = None) -> None:
        """
        Turn in place at a speed (positive to turn left, negative to turn right), up to robot.MAX_TURN_SPEED.
        If duration is given, stop after it or when the wait is interrupted.
        """
        pkt = protocol_encoder.DriveArc(speed=speed_rad_per_sec, accel=accel_rad_per_sec2,
                                        radius_mm=robot.RADIUS_TURN_IN_PLACE)
        self.conn.send(pkt)
        self._wait_and_stop_motion(duration)

    def _wait_and_stop_motion(self, duration: float | None) -> None:
        if duration is not None:
            try:
                time.sleep(duration)
            finally:
                self.stop_all_motors()

    def turn_in_place(self, angle_rad: float, speed_rad_per_sec: float = math.radians(100.0),
                      accel_rad_per_sec2: float = 50.0, angle_tolerance_rad: float = math.radians(2.0),
                      is_absolute: bool = False) -> None:
        """
        Turn in place by an angle (positive to turn left), or to an absolute heading.
        The speed is limited to robot.MAX_TURN_SPEED.
        """
        pkt = protocol_encoder.TurnInPlace(angle_rad=angle_rad, speed_rad_per_sec=speed_rad_per_sec,
                                           accel_rad_per_sec2=accel_rad_per_sec2,
                                           angle_tolerance_rad=angle_tolerance_rad, is_absolute=is_absolute)
        self.conn.send(pkt)

    def enable_stop_on_cliff(self, enable: bool = True) -> None:
        """ Enable or disable stopping the wheels when a cliff is detected. """
        pkt = protocol_encoder.EnableStopOnCliff(enable=enable)
        self.conn.send(pkt)

    def stop_all_motors(self) -> None:
        """ Stop all motors. """
        pkt = protocol_encoder.StopAllMotors()
        self.conn.send(pkt)

    def go_to_pose(self, pose: util.Pose, relative_to_robot: bool = False) -> None:
        """ Move to a specific pose and wait for path completion or interruption. """

        if relative_to_robot:
            pose = util.Pose(self.pose.position.x, self.pose.position.y,
                             self.pose.position.z, angle_z=self.pose.rotation.angle_z).define_pose_relative_this(pose)

        pkt: protocol_encoder.Packet = protocol_encoder.AppendPathSegLine(
            from_x=self.pose.position.x, from_y=self.pose.position.y,
            to_x=pose.position.x, to_y=pose.position.y,
            speed_mmps=100.0, accel_mmps2=20.0, decel_mmps2=20.0)
        self.conn.send(pkt)
        pkt = protocol_encoder.AppendPathSegPointTurn(
            x=pose.position.x, y=pose.position.y,
            angle_rad=pose.rotation.angle_z.radians,
            angle_tolerance_rad=0.01,
            speed_mmps=40.0, accel_mmps2=20.0, decel_mmps2=20.0)
        self.conn.send(pkt)
        execute = protocol_encoder.ExecutePath(event_id=1)
        completion = Event()
        path_event = protocol_encoder.PathFollowingEvent
        handler = self.add_handler(path_event, partial(self._mark_path_finished, completion, execute.event_id))
        try:
            self.conn.send(execute)
            completion.wait()
        finally:
            self.del_handler(path_event, handler)

    @staticmethod
    def _mark_path_finished(completion: Event, event_id: int, _: conn.Connection,
                            pkt: protocol_encoder.PathFollowingEvent) -> None:
        if pkt.event_id == event_id and pkt.event_type != protocol_encoder.PathEventType.PATH_STARTED:
            completion.set()

    def set_backpack_lights(self,
                            left_light: protocol_encoder.LightState,
                            front_light: protocol_encoder.LightState,
                            center_light: protocol_encoder.LightState,
                            rear_light: protocol_encoder.LightState,
                            right_light: protocol_encoder.LightState) -> None:
        """ Set the five backpack lights. """
        pkt: protocol_encoder.Packet = protocol_encoder.LightStateCenter(states=(front_light, center_light, rear_light))
        self.conn.send(pkt)
        pkt = protocol_encoder.LightStateSide(states=(left_light, right_light))
        self.conn.send(pkt)

    def set_center_backpack_lights(self, light: protocol_encoder.LightState) -> None:
        """ Set the three center backpack lights to the same state and turn the side lights off. """
        self.set_backpack_lights(lights.off_light, light, light, light, lights.off_light)

    def set_all_backpack_lights(self, light: protocol_encoder.LightState) -> None:
        """ Set all backpack lights to the same state. """
        self.set_backpack_lights(light, light, light, light, light)

    def set_backpack_lights_off(self) -> None:
        """ Turn all backpack lights off. """
        self.set_backpack_lights(lights.off_light, lights.off_light, lights.off_light,
                                 lights.off_light, lights.off_light)

    def set_head_light(self, enable: bool) -> None:
        """ Turn the IR head light on or off. """
        pkt = protocol_encoder.SetHeadLight(enable=enable)
        self.conn.send(pkt)

    def enable_camera(self, enable: bool = True, color: bool = False) -> None:
        """ Enable or disable camera image streaming in color or grayscale. """
        image_send_mode = protocol_encoder.ImageSendMode.Stream if enable else protocol_encoder.ImageSendMode.Off
        pkt: protocol_encoder.Packet = protocol_encoder.EnableCamera(image_send_mode=image_send_mode)
        self.conn.send(pkt)
        pkt = protocol_encoder.EnableColorImages(enable=color)
        self.conn.send(pkt)

    def set_manual_exposure(self, exposure_ms: int, gain: float) -> None:
        """ Disable camera auto exposure and set the exposure time in milliseconds and the gain. """
        if not camera.MIN_EXPOSURE_TIME_MS <= exposure_ms <= camera.MAX_EXPOSURE_TIME_MS:
            raise ValueError(f"Exposure time must be between {camera.MIN_EXPOSURE_TIME_MS} and "
                             f"{camera.MAX_EXPOSURE_TIME_MS} ms.")
        if not camera.MIN_GAIN <= gain <= camera.MAX_GAIN:
            raise ValueError(f"Gain must be between {camera.MIN_GAIN} and {camera.MAX_GAIN}.")
        pkt = protocol_encoder.SetCameraParams(gain=gain, exposure_ms=exposure_ms, auto_exposure_enabled=False)
        self.conn.send(pkt)

    def enable_auto_exposure(self) -> None:
        """ Let the camera adjust its exposure time and gain automatically again. """
        self.conn.send(protocol_encoder.SetCameraParams(auto_exposure_enabled=True))

    def clear_screen(self) -> None:
        """ Clear the screen and resume procedural face, if enabled. """
        self.anim_controller.clear_screen()

    def display_image(self, im: Image.Image, duration: float | None = None) -> None:
        """
        Display a 128x32 binary image on the robot screen.

        Procedural face, if enabled, is paused while the image is shown. If duration is given, the image is shown
        for duration seconds and the screen is cleared. Otherwise, the image is shown until clear_screen() is called
        or another image is displayed.
        """
        encoder = image_encoder.ImageEncoder(im)
        buf = bytes(encoder.encode())
        pkt = protocol_encoder.DisplayImage(image=buf)
        self.anim_controller.display_image(pkt)
        if duration is not None:
            time.sleep(duration)
            self.clear_screen()

    def _load_clips(self, fspec: str) -> None:

        start_time = time.perf_counter()

        if fspec.endswith(".bin"):
            clips = anim_encoder.AnimClips.from_fb_file(fspec)
        elif fspec.endswith(".json"):
            clips = anim_encoder.AnimClips.from_json_file(fspec)
        else:
            raise ValueError("Unsupported animation file format.")
        for clip in clips.clips:
            self._clips[clip.name] = clip

        logger.debug("Loaded {} in {:.02f} s.".format(fspec, time.perf_counter() - start_time))

    def play_anim_ppclip(self, ppclip: anim.PreprocessedClip,
                         audio_pkts: list[protocol_encoder.OutputAudio] | None = None, *,
                         ignore_body_track: bool = False, ignore_head_track: bool = False,
                         ignore_lift_track: bool = False) -> None:
        """
        Play a preprocessed animation clip, canceling any animation that is playing.

        audio_pkts are the clip's sound, one packet per animation frame from the start of the clip. The animation
        is extended until the sound ends.

        Ignored tracks are not played, which leaves the wheels, the head or the lift to other commands, e.g. to keep
        driving or looking at something while the animation plays.
        """
        audio_pkts = audio_pkts or []
        ignored: tuple[type[protocol_encoder.Packet], ...] = ()
        if ignore_body_track:
            ignored += anim.BODY_TRACK_PACKETS
        if ignore_head_track:
            ignored += anim.HEAD_TRACK_PACKETS
        if ignore_lift_track:
            ignored += anim.LIFT_TRACK_PACKETS

        # Ensure no other animation is playing.
        self.cancel_anim()

        # Start animation.
        pkt: protocol_encoder.Packet = protocol_encoder.StartAnimation(anim_id=self._next_anim_id)
        self.anim_controller.anim_id = self._next_anim_id
        self.anim_controller.play_anim_frame(None, None, (pkt, ))
        # The animation ID is one byte. Wrap it, skipping 0.
        self._next_anim_id = self._next_anim_id % 255 + 1

        # Send frames to the animation controller.
        frames = list(sorted(ppclip.keyframes.keys()))
        # Start time of the next animation frame.
        time_ms = 0
        # Number of animation frames sent, which is also the index of the next audio packet.
        frame = 0
        for frame_ms in frames:
            # Pause until the frame that contains the keyframe.
            while time_ms + 33 <= frame_ms:
                self.anim_controller.play_anim_frame(self._get_audio_pkt(audio_pkts, frame), None, None)
                time_ms += 33
                frame += 1

            audio_pkt = self._get_audio_pkt(audio_pkts, frame)
            image_pkt = None
            pkts = []
            for action in ppclip.keyframes[frame_ms]:
                if isinstance(action, protocol_encoder.OutputAudio):
                    audio_pkt = action
                elif isinstance(action, protocol_encoder.DisplayImage):
                    image_pkt = action
                elif isinstance(action, ignored):
                    pass
                elif isinstance(action, protocol_encoder.Packet):
                    pkts.append(action)
            self.anim_controller.play_anim_frame(audio_pkt, image_pkt, pkts)
            time_ms += 33
            frame += 1

        # Let the last keyframes and the sound finish before ending the animation.
        tail_ms = ppclip.duration_ms - (frames[-1] if frames else 0)
        elapsed_ms = 33
        while elapsed_ms < tail_ms or frame < len(audio_pkts):
            self.anim_controller.play_anim_frame(self._get_audio_pkt(audio_pkts, frame), None, None)
            elapsed_ms += 33
            frame += 1

        # End animation.
        pkt = protocol_encoder.EndAnimation()
        self.anim_controller.play_anim_frame(None, None, (pkt, ))

    def play_anim(self, name: str, *, ignore_body_track: bool = False, ignore_head_track: bool = False,
                  ignore_lift_track: bool = False) -> None:
        """ Play an animation by name. Requires load_anims(). Ignored tracks are not played. """
        if not self._clip_metadata:
            raise ValueError("Animations not loaded.")
        elif name not in self._clip_metadata:
            raise ValueError("Unknown clip name.")

        ppclip = self._get_ppclip(name)
        logger_animation.info("Playing animation {}, ID {}.".format(name, self._next_anim_id))
        self.play_anim_ppclip(ppclip, self._mix_anim_audio(self._clips[name]), ignore_body_track=ignore_body_track,
                              ignore_head_track=ignore_head_track, ignore_lift_track=ignore_lift_track)

    def _get_ppclip(self, name: str) -> anim.PreprocessedClip:
        """ Return a preprocessed clip by name, loading and preprocessing it once. """
        if name not in self._ppclips:
            if name not in self._clips:
                self._load_clips(self._clip_metadata[name].fspec)
            clip = self._clips[name]
            self._ppclips[name] = anim.PreprocessedClip.from_anim_clip(clip, util.get_cozmo_face_anim_dir())
        return self._ppclips[name]

    def sing(self, notes: Iterable[midi.MidiNote], tempo: float, dance: bool = False) -> None:
        """
        Sing notes, e.g. those of a song in songs, at a tempo in beats per minute. Requires load_anims() and Cozmo's
        sound resources. Cozmo raises its head to sing. With dance, it dances to the singing animation for the closest
        tempo instead, for as long as the song lasts. EvtAnimationCompleted follows when the song ends.
        """
        if not self.singing_voice:
            raise ValueError("Singing voice not loaded.")
        head = protocol_encoder.AnimHead(duration_ms=SINGING_HEAD_DURATION_MS, angle_deg=SINGING_HEAD_ANGLE_DEG)
        ppclip = anim.PreprocessedClip({0: [head]}, SINGING_HEAD_DURATION_MS)
        if dance:
            bpm = min(SINGING_TEMPOS, key=lambda singing_tempo: abs(singing_tempo - tempo))
            group = self.animation_groups.get("Singing_{}bpm".format(bpm))
            if not group:
                raise ValueError("Singing animations not loaded.")
            ppclip = self._get_ppclip(group.choose_member().name)
        pkts = audio.encode_pcm(self.singing_voice.render(notes))
        if dance and ppclip.duration_ms:
            # The dance repeats for as long as the song lasts.
            song_ms = len(pkts) * audio.SAMPLES_PER_FRAME * 1000 / audio.SAMPLE_RATE
            ppclip = ppclip.repeat(max(1, round(song_ms / ppclip.duration_ms)))
        logger_animation.info("Singing, ID {}.".format(self._next_anim_id))
        self.play_anim_ppclip(ppclip, pkts)

    def play_song(self, song_notes: Iterable[singing.SongNote], tempo: float = 100.0, dance: bool = False) -> None:
        """
        Sing a custom song, given as notes, at a tempo in beats per minute. Requires load_anims() and Cozmo's sound
        resources. Cozmo raises its head to sing. With dance, it dances along instead. EvtAnimationCompleted follows
        when the song ends.
        """
        self.sing(singing.song_to_midi(song_notes, tempo), tempo, dance)

    @staticmethod
    def _get_audio_pkt(audio_pkts: list[protocol_encoder.OutputAudio],
                       frame: int) -> protocol_encoder.OutputAudio | None:
        return audio_pkts[frame] if frame < len(audio_pkts) else None

    def _mix_anim_audio(self, clip: anim_encoder.AnimClip) -> list[protocol_encoder.OutputAudio]:
        """ Mix the sound of an animation clip. Each play picks its sounds at random, like Cozmo does. """
        if not self.anim_audio_mixer:
            return []
        track = self.anim_audio_mixer.mix(clip)
        return audio.encode_pcm(track) if track.any() else []

    def cancel_anim(self) -> None:
        """ Cancel the animation that is playing. """
        self.anim_controller.cancel_anim()

    def play_anim_group(self, anim_group_name: str, *, ignore_body_track: bool = False,
                        ignore_head_track: bool = False, ignore_lift_track: bool = False) -> bool:
        """
        Play a random member of an animation group. Requires load_anims(). Ignored tracks are not played.

        Return whether the group was found. Nothing is played, and no EvtAnimationCompleted follows, if it was not.
        """
        logger_animation.info("Playing animation group {}".format(anim_group_name))
        animation_group = self.animation_groups.get(anim_group_name)
        if not animation_group:
            logger_animation.error("Failed to find animation group {}.".format(anim_group_name))
            return False
        member = animation_group.choose_member()
        self.play_anim(member.name, ignore_body_track=ignore_body_track, ignore_head_track=ignore_head_track,
                       ignore_lift_track=ignore_lift_track)
        return True

    def load_anims(self) -> None:
        """ Load animation metadata from Cozmo's resources and discard previously cached clips. """
        util.check_assets()
        anim_dir = str(util.get_cozmo_anim_dir())
        self._clip_metadata = anim_encoder.get_clip_metadata(anim_dir)
        self._clips = {}
        self._ppclips = {}
        resource_dir = str(util.get_cozmo_asset_dir())
        self.animation_groups = anim.load_animation_groups(resource_dir)
        self.anim_audio_mixer = None
        self.singing_voice = None
        self.songs = {}
        sound_dir = util.get_cozmo_sound_dir()
        if not sound_dir.is_dir():
            logger_animation.warning("Sound resources not found in {}. Animations play without sound.".format(
                sound_dir))
            return
        try:
            self.anim_audio_mixer = anim_audio.AnimAudioMixer(resolver.EventResolver.load(sound_dir))
        except (audiokinetic_exception.AudioKineticBaseError, OSError) as e:
            logger_animation.warning("Failed to load sound resources from {}: {} Animations play without sound.".format(
                sound_dir, e))
            return
        self._load_singing(sound_dir, self.anim_audio_mixer)

    def _load_singing(self, sound_dir: pathlib.Path, mixer: anim_audio.AnimAudioMixer) -> None:
        """ Load Cozmo's singing voice and songs. """
        info_fspec = sound_dir / "SoundbanksInfo.xml"
        if not info_fspec.exists():
            logger_animation.warning("{} not found. Cozmo can't sing.".format(info_fspec))
            return
        try:
            info = soundbanksinfo.load_soundbanksinfo(str(info_fspec))
            self.singing_voice = singing.SingingVoice.from_soundbanksinfo(info, mixer)
            self.songs = singing.load_songs(info, mixer.resolver)
        except (ValueError, audiokinetic_exception.AudioKineticBaseError, OSError) as e:
            # Animations work without singing.
            logger_animation.warning("Failed to load the singing voice: {}".format(e))

    def get_anim_names(self) -> set[str]:
        """ Return the names of the loaded animations. """
        return set(self._clip_metadata.keys())

    @property
    def anim_names(self) -> set[str]:
        """ Names of the loaded animations. """
        return self.get_anim_names()

    def set_volume(self, level: int) -> None:
        """ Set audio output volume to a level in the range 0-65535. """
        pkt = protocol_encoder.SetRobotVolume(level=level)
        self.conn.send(pkt)

    def play_audio(self, fspec: str) -> None:
        """ Play a 16-bit WAV file. """
        pkts = audio.load_wav(fspec)
        self.anim_controller.play_audio(pkts)

    def activate_behavior(self, behavior: "Behavior") -> None:
        """ Activate a behavior and dispatch events to it until deactivation or an activation error. """
        self.add_child_dispatcher(behavior)
        try:
            behavior.activate()
        except BaseException:
            self.del_child_dispatcher(behavior)
            raise

    def deactivate_behavior(self, behavior: "Behavior") -> None:
        """ Deactivate a behavior and stop dispatching events to it. """
        self.del_child_dispatcher(behavior)
        behavior.deactivate()

    def enable_animations(self, enabled: bool = True) -> None:
        """ Enable or disable sending animation frames to the robot. """
        self.anim_controller.enable_animations(enabled)

    def enable_procedural_face(self, enabled: bool = True) -> None:
        """ Enable or disable the procedural face, shown when no animation is playing. """
        self.anim_controller.enable_procedural_face(enabled)
