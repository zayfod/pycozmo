"""

Animation clip representation, reading, and preprocessing.

"""

import math
import os
import time
from collections import defaultdict
from collections.abc import Iterable, Iterator
from typing import Any, Self

from PIL import Image
import numpy as np

from .logger import logger
from . import anim_encoder
from . import image_encoder
from . import lights
from . import procedural_face
from . import protocol_encoder
from . import robot
from .json_loader import find_file, load_json_file


__all__ = [
    "PreprocessedClip",
    "AnimationGroupMember",
    "AnimationGroup",

    "load_animation_groups",
    "load_cube_animation_groups",
    "load_backpack_light_patterns"
]


class PreprocessedClip(object):
    """ Preprocessed animation clip that can be played back. """

    def __init__(self, keyframes: dict[int, list[protocol_encoder.Packet]] | None = None,
                 duration_ms: int = 0) -> None:
        # Packets by trigger time in ms.
        self.keyframes = keyframes or defaultdict(list)
        # Clip duration, including the duration of the last keyframes.
        self.duration_ms = duration_ms

    @staticmethod
    def frame_index(time_ms: float) -> int:
        """ Display frame (30 fps) at which a keyframe plays: the first frame at or after its trigger time. """
        return math.ceil(time_ms * robot.FRAME_RATE / 1000.0)

    def frames(self) -> list[list[protocol_encoder.Packet]]:
        """
        Packets per display frame (30 fps), up to the end of the clip duration.

        A frame carries at most one display image and one audio packet. When keyframes less than a frame apart
        fall into the same frame, the later image or audio packet moves to the next free frame.
        """
        frames: dict[int, list[protocol_encoder.Packet]] = defaultdict(list)
        taken: dict[type, set[int]] = defaultdict(set)
        for time_ms in sorted(self.keyframes):
            for pkt in self.keyframes[time_ms]:
                index = self.frame_index(time_ms)
                if isinstance(pkt, (protocol_encoder.DisplayImage, protocol_encoder.OutputAudio)):
                    while index in taken[type(pkt)]:
                        index += 1
                    taken[type(pkt)].add(index)
                frames[index].append(pkt)
        num_frames = max(max(frames, default=-1) + 1, self.frame_index(self.duration_ms))
        return [frames[i] for i in range(num_frames)]

    @classmethod
    def keyframe_to_im(cls, keyframe: anim_encoder.AnimProceduralFace) -> Image.Image:
        params = [keyframe.center_x, keyframe.center_y, keyframe.scale_x, keyframe.scale_y, keyframe.angle] + \
                 keyframe.left_eye + keyframe.right_eye
        face = procedural_face.ProceduralFace(params)
        im = face.render()
        # The Cozmo protocol expects a 128x32 image, so take only the even lines.
        np_im = np.array(im)
        np_im2 = np_im[::2]
        im = Image.fromarray(np_im2)
        return im

    @classmethod
    def from_anim_clip(cls, clip: anim_encoder.AnimClip) -> "PreprocessedClip":
        keyframes: dict[int, list[protocol_encoder.Packet]] = defaultdict(list)
        pkt: protocol_encoder.Packet
        for keyframe in clip.keyframes:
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
                pkt = protocol_encoder.DriveWheels()
                keyframes[keyframe.trigger_time_ms + keyframe.duration_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimBackpackLights):
                left = lights.Color(rgb=(keyframe.left.red, keyframe.left.green, keyframe.left.blue))
                front = lights.Color(rgb=(keyframe.front.red, keyframe.front.green, keyframe.front.blue))
                middle = lights.Color(rgb=(keyframe.middle.red, keyframe.middle.green, keyframe.middle.blue))
                back = lights.Color(rgb=(keyframe.back.red, keyframe.back.green, keyframe.back.blue))
                right = lights.Color(rgb=(keyframe.right.red, keyframe.right.green, keyframe.right.blue))
                pkt = protocol_encoder.AnimBackpackLights(colors=(left.to_int16(),
                                                                  front.to_int16(), middle.to_int16(), back.to_int16(),
                                                                  right.to_int16()))
                keyframes[keyframe.trigger_time_ms].append(pkt)
                off_light = lights.off.to_int16()
                pkt = protocol_encoder.AnimBackpackLights(colors=(off_light,
                                                                  off_light, off_light, off_light,
                                                                  off_light))
                keyframes[keyframe.trigger_time_ms + keyframe.duration_ms].append(pkt)
            elif isinstance(keyframe, anim_encoder.AnimFaceAnimation):
                # TODO
                pass
            elif isinstance(keyframe, anim_encoder.AnimProceduralFace):
                im = cls.keyframe_to_im(keyframe)
                encoder = image_encoder.ImageEncoder(im)
                buf = bytes(encoder.encode())
                pkt = protocol_encoder.DisplayImage(image=buf)
                keyframes[keyframe.trigger_time_ms].append(pkt)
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
        ppclip = cls(keyframes=keyframes, duration_ms=duration_ms)
        return ppclip


class LightAnimation:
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
                 on_colors: list[list],
                 off_colors: list[list],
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
    __slots__: list[str] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        return cls(on_colors=data['onColors'],
                   off_colors=data['offColors'],
                   on_period=data['onPeriod_ms'],
                   off_period=data['offPeriod_ms'],
                   transition_on_period=data['transitionOnPeriod_ms'],
                   transition_off_period=data['transitionOffPeriod_ms'],
                   offset=data['offset'])


class AnimationGroupMember:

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
        return cls(name=data['Name'],
                   weight=data['Weight'],
                   cooldown_time=data['CooldownTime_Sec'],
                   mood=data['Mood'],
                   use_head_angle=data.get('UseHeadAngle', False),
                   head_angle_min=data.get('HeadAngleMin_Deg', 0.0),
                   head_angle_max=data.get('HeadAngleMax_Deg', 0.0))


class AnimationGroup:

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
        animations = [AnimationGroupMember.from_json(a) for a in data['Animations']]
        return cls(animations)

    def choose_member(self) -> AnimationGroupMember:
        """ Choose member by weight. """
        i = np.random.choice(len(self.members), p=self.member_probabilities)
        member = self.members[i]
        return member


def load_trigger_map(resource_dir: str, map_relative_path: str) -> Iterator[tuple[str, str, Any]]:
    json_data = load_json_file(os.path.join(resource_dir, map_relative_path))
    for pair in json_data['Pairs']:
        anim_file = find_file(resource_dir, pair['AnimName'] + '.json')
        if anim_file:
            yield pair['CladEvent'], pair['AnimName'], load_json_file(anim_file)


def load_animation_groups(resource_dir: str) -> dict[str, AnimationGroup]:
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
    backpack_light_patterns: dict[str, BackpackAnimation] = {}
    json_data = load_json_file(os.path.join(resource_dir, 'cozmo_resources', 'config',
                               'engine', 'lights', 'backpackLights', 'backpackLightPatterns.json'))

    for key in json_data:
        backpack_light_patterns[key] = BackpackAnimation.from_json(json_data[key])
    return backpack_light_patterns
