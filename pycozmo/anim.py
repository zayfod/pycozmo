"""

Animation clip representation, reading, and preprocessing.

"""

import bisect
import math
import os
import pathlib
import time
from collections import defaultdict
from collections.abc import Iterable, Iterator
from typing import Any, Self

from PIL import Image
import numpy as np

from .logger import logger
from . import anim_encoder
from . import anim_renderer
from . import image_encoder
from . import lights
from . import procedural_face
from . import protocol_encoder
from . import robot
from .json_loader import index_files, load_json_file


__all__ = [
    "BODY_TRACK_PACKETS",
    "HEAD_TRACK_PACKETS",
    "LIFT_TRACK_PACKETS",

    "PreprocessedClip",
    "AnimationGroupMember",
    "AnimationGroup",

    "load_animation_groups",
    "load_cube_animation_groups",
    "load_backpack_light_patterns"
]


#: Packet types of the body track: driving and turning.
BODY_TRACK_PACKETS: tuple[type[protocol_encoder.Packet], ...] = (
    protocol_encoder.AnimBody,
    protocol_encoder.DriveWheels,
    protocol_encoder.RecordHeading,
    protocol_encoder.TurnToRecordedHeading,
)
#: Packet types of the head track.
HEAD_TRACK_PACKETS: tuple[type[protocol_encoder.Packet], ...] = (protocol_encoder.AnimHead, )
#: Packet types of the lift track.
LIFT_TRACK_PACKETS: tuple[type[protocol_encoder.Packet], ...] = (protocol_encoder.AnimLift, )
#: Duration of an animation frame, in milliseconds.
FRAME_MS = 33


class PreprocessedClip:
    """ Preprocessed animation clip that can be played back. """

    def __init__(self, keyframes: dict[int, list[protocol_encoder.Packet]] | None = None,
                 duration_ms: int = 0) -> None:
        self.keyframes = keyframes or defaultdict(list)
        # Clip duration, including the duration of the last keyframes.
        self.duration_ms = duration_ms

    @classmethod
    def keyframe_to_im(cls, keyframe: anim_encoder.AnimProceduralFace) -> Image.Image:
        """ Render a procedural face keyframe to a 128x32 image. """
        return cls.face_params_to_im(keyframe.face_params())

    @staticmethod
    def face_params_to_im(params: Iterable[float]) -> Image.Image:
        """ Render procedural face parameters to a 128x32 image. """
        face = procedural_face.ProceduralFace(list(params))
        im = face.render()
        # The Cozmo protocol expects a 128x32 image, so take only the even lines.
        np_im = np.array(im)
        np_im2 = np_im[::2]
        im = Image.fromarray(np_im2)
        return im

    def repeat(self, count: int) -> "PreprocessedClip":
        """ Return a clip that plays this clip count times in a row. """
        keyframes: dict[int, list[protocol_encoder.Packet]] = defaultdict(list)
        for i in range(count):
            for time_ms, pkts in self.keyframes.items():
                keyframes[time_ms + i * self.duration_ms].extend(pkts)
        return PreprocessedClip(keyframes, count * self.duration_ms)

    @classmethod
    def from_anim_clip(cls, clip: anim_encoder.AnimClip,
                       face_anim_dir: str | pathlib.Path | None = None) -> "PreprocessedClip":
        """
        Convert an animation clip to packets, grouped by time. Face animations, PNG sprite sequences, are loaded
        from face_anim_dir, and skipped without it.
        """
        keyframes: dict[int, list[protocol_encoder.Packet]] = defaultdict(list)
        pkt: protocol_encoder.Packet
        light_starts = sorted(kf.trigger_time_ms for kf in clip.keyframes
                              if isinstance(kf, anim_encoder.AnimBackpackLights))
        motion_starts = sorted((kf.trigger_time_ms, index) for index, kf in enumerate(clip.keyframes)
                               if isinstance(kf, anim_encoder.AnimBodyMotion))
        faces: list[anim_encoder.AnimProceduralFace] = []
        sprite_anims: list[anim_encoder.AnimFaceAnimation] = []
        for index, keyframe in enumerate(clip.keyframes):
            if isinstance(keyframe, anim_encoder.AnimHeadAngle):
                # Variability is not sent to the robot. The nominal angle is used.
                pkt = protocol_encoder.AnimHead(duration_ms=keyframe.duration_ms, angle_deg=keyframe.angle_deg)
                keyframes[keyframe.trigger_time_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimLiftHeight):
                # Variability is not sent to the robot. The nominal height is used.
                pkt = protocol_encoder.AnimLift(duration_ms=keyframe.duration_ms, height_mm=keyframe.height_mm)
                keyframes[keyframe.trigger_time_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimRecordHeading):
                pkt = protocol_encoder.RecordHeading()
                keyframes[keyframe.trigger_time_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimTurnToRecordedHeading):
                pkt = protocol_encoder.TurnToRecordedHeading(
                    offset_deg=keyframe.offset_deg,
                    speed_deg_per_sec=keyframe.speed_deg_per_sec,
                    accel_deg_per_sec_2=keyframe.accel_deg_per_sec_2,
                    decel_deg_per_sec_2=keyframe.decel_deg_per_sec_2,
                    tolerance_deg=keyframe.tolerance_deg,
                    num_half_revs=keyframe.num_half_revs,
                    use_shortest_dir=keyframe.use_shortest_dir)
                keyframes[keyframe.trigger_time_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimBodyMotion):
                # Speed is in mm/s, or in deg/s when turning in place.
                if keyframe.radius_mm == "STRAIGHT":
                    radius_mm = robot.RADIUS_STRAIGHT
                elif keyframe.radius_mm == "TURN_IN_PLACE":
                    radius_mm = robot.RADIUS_TURN_IN_PLACE
                else:
                    assert isinstance(keyframe.radius_mm, float)
                    # Values outside the int16 range would be taken as straight anyway.
                    radius_mm = int(min(max(keyframe.radius_mm, -32767), 32766))
                    if radius_mm == 0:
                        radius_mm = 1 if keyframe.radius_mm > 0 else -1
                pkt = protocol_encoder.AnimBody(speed=keyframe.speed, radius_mm=radius_mm)
                keyframes[keyframe.trigger_time_ms].append(pkt)
                # A replacement started by this motion's end takes over the wheels. Otherwise the wheels are stopped
                # with an animation message: the robot ignores DriveWheels during animations.
                end_ms = keyframe.trigger_time_ms + keyframe.duration_ms
                i = bisect.bisect_right(motion_starts, (keyframe.trigger_time_ms, index))
                if i == len(motion_starts) or motion_starts[i][0] > end_ms:
                    keyframes[end_ms].append(protocol_encoder.AnimBody(speed=0, radius_mm=robot.RADIUS_STRAIGHT))
            elif isinstance(keyframe, anim_encoder.AnimBackpackLights):
                left = lights.Color(rgb=keyframe.left.rgb())
                front = lights.Color(rgb=keyframe.front.rgb())
                middle = lights.Color(rgb=keyframe.middle.rgb())
                back = lights.Color(rgb=keyframe.back.rgb())
                right = lights.Color(rgb=keyframe.right.rgb())
                pkt = protocol_encoder.AnimBackpackLights(colors=(left.to_int16(),
                                                                  front.to_int16(), middle.to_int16(), back.to_int16(),
                                                                  right.to_int16()))
                keyframes[keyframe.trigger_time_ms].append(pkt)
                # Turn the lights off at the end, unless the next light keyframe starts by then. Turning them off
                # just before the next colors makes them flicker.
                end_ms = keyframe.trigger_time_ms + keyframe.duration_ms
                i = bisect.bisect_right(light_starts, keyframe.trigger_time_ms)
                if i == len(light_starts) or light_starts[i] > end_ms:
                    off_light = lights.off.to_int16()
                    pkt = protocol_encoder.AnimBackpackLights(colors=(off_light,
                                                                      off_light, off_light, off_light,
                                                                      off_light))
                    keyframes[end_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimFaceAnimation):
                sprite_anims.append(keyframe)
            elif isinstance(keyframe, anim_encoder.AnimProceduralFace):
                faces.append(keyframe)
            elif isinstance(keyframe, anim_encoder.AnimRobotAudio):
                # TODO
                pass
            elif isinstance(keyframe, anim_encoder.AnimEvent):
                # TODO
                pass
            else:
                raise RuntimeError("Unexpected keyframe type '{}'".format(type(keyframe)))
        duration_ms = max((getattr(keyframe, "trigger_time_ms", 0) + getattr(keyframe, "duration_ms", 0)
                           for keyframe in clip.keyframes), default=0)
        sprite_ranges = []
        for sprite_anim in sprite_anims:
            sprites = anim_renderer.load_face_sprites(face_anim_dir, sprite_anim.anim_name)
            if face_anim_dir is not None and not sprites:
                logger.warning("Failed to find face animation {}.".format(sprite_anim.anim_name))
            start = sprite_anim.trigger_time_ms
            sprite_ranges.append(range(start, start + len(sprites) * FRAME_MS))
            for i, sprite in enumerate(sprites):
                t = start + i * FRAME_MS
                keyframes[t].append(cls._image_pkt(Image.fromarray(np.array(sprite)[::2])))
                duration_ms = max(duration_ms, t + FRAME_MS)
        cls._add_faces(keyframes, faces, sprite_ranges)
        ppclip = cls(keyframes=keyframes, duration_ms=duration_ms)
        return ppclip


    @classmethod
    def _add_faces(cls, keyframes: dict[int, list[protocol_encoder.Packet]],
                   faces: list[anim_encoder.AnimProceduralFace], sprite_ranges: list[range]) -> None:
        """
        Add images of procedural face keyframes, and of the faces in between, interpolated linearly, one per
        animation frame, as the Cozmo app does.
        """
        faces = sorted(faces, key=lambda kf: kf.trigger_time_ms)
        for i, face in enumerate(faces):
            params = np.array(face.face_params(), dtype=np.float64)
            if not any(face.trigger_time_ms in interval for interval in sprite_ranges):
                keyframes[face.trigger_time_ms].append(cls._face_image_pkt(params))
            if i + 1 == len(faces):
                break
            t0, t1 = face.trigger_time_ms, faces[i + 1].trigger_time_ms
            next_params = np.array(faces[i + 1].face_params(), dtype=np.float64)
            # Only whole frames before the next keyframe, so that the clip keeps its timing.
            for t in range(t0 + FRAME_MS, t1 - FRAME_MS + 1, FRAME_MS):
                if any(t in interval for interval in sprite_ranges):
                    continue
                x = (t - t0) / (t1 - t0)
                keyframes[t].append(cls._face_image_pkt(params + x * (next_params - params)))

    @classmethod
    def _face_image_pkt(cls, params: Iterable[float]) -> protocol_encoder.DisplayImage:
        return cls._image_pkt(cls.face_params_to_im(params))

    @staticmethod
    def _image_pkt(im: Image.Image) -> protocol_encoder.DisplayImage:
        encoder = image_encoder.ImageEncoder(im)
        return protocol_encoder.DisplayImage(image=bytes(encoder.encode()))


class LightAnimation:
    """ Light animation with per-LED colors and timing. """

    # TODO: create play method for light animations
    __slots__ = [
        "on_colors",
        "off_colors",
        "on_period",
        "off_period",
        "transition_on_period",
        "transition_off_period",
        "offset",
    ]

    def __init__(self,
                 on_colors: list[list[float]],
                 off_colors: list[list[float]],
                 on_period: list[int],
                 off_period: list[int],
                 transition_on_period: list[int],
                 transition_off_period: list[int],
                 offset: list[int]) -> None:
        self.on_colors = on_colors
        self.off_colors = off_colors
        self.on_period = on_period
        self.off_period = off_period
        self.transition_on_period = transition_on_period
        self.transition_off_period = transition_off_period
        self.offset = offset


class CubeAnimation(LightAnimation):
    """ Cube light animation. """

    __slots__ = [
        "duration",
        "rotation_period"
    ]

    def __init__(self, duration: int, rotation_period: int, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.duration = int(duration)
        self.rotation_period = int(rotation_period)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(on_colors=data['pattern']['onColors'],
                   off_colors=data['pattern']['offColors'],
                   on_period=data['pattern']['onPeriod_ms'],
                   off_period=data['pattern']['offPeriod_ms'],
                   transition_on_period=data['pattern']['transitionOnPeriod_ms'],
                   transition_off_period=data['pattern']['transitionOffPeriod_ms'],
                   offset=data['pattern']['offset'],
                   rotation_period=data['pattern']['rotationPeriod_ms'],
                   duration=data['duration_ms'])


class BackpackAnimation(LightAnimation):
    """ Backpack light animation. """

    __slots__: list[str] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(on_colors=data['onColors'],
                   off_colors=data['offColors'],
                   on_period=data['onPeriod_ms'],
                   off_period=data['offPeriod_ms'],
                   transition_on_period=data['transitionOnPeriod_ms'],
                   transition_off_period=data['transitionOffPeriod_ms'],
                   offset=data['offset'])


class AnimationGroupMember:
    """ Animation group member: an animation, its weight and the conditions for choosing it. """

    __slots__ = [
        "name",
        "weight",
        "cooldown_time",
        "mood",
        "use_head_angle",
        "head_angle_max",
        "head_angle_min",
    ]

    def __init__(self,
                 name: str,
                 weight: float,
                 cooldown_time: float,
                 mood: str,
                 use_head_angle: bool | None = False,
                 head_angle_min: float | None = 0.0,
                 head_angle_max: float | None = 0.0) -> None:
        self.name = str(name)
        self.weight = float(weight)
        self.mood = str(mood)
        self.use_head_angle = bool(use_head_angle)
        # seconds
        self.cooldown_time = float(cooldown_time)
        # Degrees
        self.head_angle_min = float(head_angle_min) if head_angle_min is not None else 0.0
        self.head_angle_max = float(head_angle_max) if head_angle_max is not None else 0.0

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(name=data['Name'],
                   weight=data['Weight'],
                   cooldown_time=data['CooldownTime_Sec'],
                   mood=data['Mood'],
                   use_head_angle=data.get('UseHeadAngle', False),
                   head_angle_min=data.get('HeadAngleMin_Deg', 0.0),
                   head_angle_max=data.get('HeadAngleMax_Deg', 0.0))


class AnimationGroup:
    """ Group of animations to choose from. """

    __slots__ = [
        "members",
        "member_probabilities",
    ]

    def __init__(self, members: Iterable[AnimationGroupMember]) -> None:
        self.members = list(members)
        self.member_probabilities: list[float] = []

        # Calculate normalized probabilities for members.
        weight_sum = 0.0
        for member in self.members:
            self.member_probabilities.append(member.weight)
            weight_sum += member.weight
        if not weight_sum and len(self.members) == 1:
            # Fix special case of a single member with weight 0.
            weight_sum = 1.0
            self.member_probabilities[0] = 1.0
        for i in range(len(self.member_probabilities)):
            self.member_probabilities[i] /= weight_sum
        assert math.isclose(sum(self.member_probabilities), 1.0)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        animations = [AnimationGroupMember.from_json(a) for a in data['Animations']]
        return cls(animations)

    def choose_member(self) -> AnimationGroupMember:
        """ Choose member by weight. """
        i = np.random.choice(len(self.members), p=self.member_probabilities)
        member = self.members[i]
        return member


def load_trigger_map(resource_dir: str, map_relative_path: str) -> Iterator[tuple[str, str, Any]]:
    """ Load a trigger map, yielding event names, animation names and animation JSON data. """
    json_data = load_json_file(os.path.join(resource_dir, map_relative_path))
    # Searching the directory for each animation is slow.
    files = index_files(resource_dir)
    for pair in json_data['Pairs']:
        anim_file = files.get(pair['AnimName'] + '.json')
        if anim_file:
            yield pair['CladEvent'], pair['AnimName'], load_json_file(anim_file)


def load_animation_groups(resource_dir: str) -> dict[str, AnimationGroup]:
    """ Load animation groups from Cozmo's resources, by trigger name. """
    start_time = time.perf_counter()
    animation_groups: dict[str, AnimationGroup] = {}
    trigger_map_loader = load_trigger_map(resource_dir, os.path.join('cozmo_resources', 'assets',
                                                                     'animationGroupMaps', 'AnimationTriggerMap.json'))
    for evt, name, json_data in trigger_map_loader:
        animation_groups[evt] = AnimationGroup.from_json(json_data)
    logger.debug("Loaded {} animation groups in {:.02f} s.".format(
        len(animation_groups), time.perf_counter() - start_time))
    return animation_groups


def load_cube_animation_groups(resource_dir: str) -> dict[str, list[CubeAnimation]]:
    """ Load cube light animation groups from Cozmo's resources, by trigger name. """
    start_time = time.perf_counter()
    cube_animation_groups: dict[str, list[CubeAnimation]] = {}
    trigger_map_loader = load_trigger_map(resource_dir,
                                          os.path.join('cozmo_resources', 'assets',
                                                       'cubeAnimationGroupMaps', 'CubeAnimationTriggerMap.json'))
    for evt, name, json_data in trigger_map_loader:
        cube_animation_groups[evt] = []
        for cube_anim in json_data[name]:
            cube_animation_groups[evt].append(CubeAnimation.from_json(cube_anim))
    logger.debug("Loaded {} cube animation groups in {:.02f} s.".format(
        len(cube_animation_groups), time.perf_counter() - start_time))
    return cube_animation_groups


def load_backpack_light_patterns(resource_dir: str) -> dict[str, BackpackAnimation]:
    """ Load backpack light patterns from Cozmo's resources, by name. """
    backpack_light_patterns: dict[str, BackpackAnimation] = {}
    json_data = load_json_file(os.path.join(resource_dir, 'cozmo_resources', 'config',
                               'engine', 'lights', 'backpackLights', 'backpackLightPatterns.json'))

    for key in json_data:
        backpack_light_patterns[key] = BackpackAnimation.from_json(json_data[key])
    return backpack_light_patterns
