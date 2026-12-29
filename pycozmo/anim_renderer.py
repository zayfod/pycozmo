"""

Off-line animation renderer.

Turns an animation clip into a sequence of robot states, one per display frame (30 fps), without a robot.
Each state holds the OLED display image, head angle, lift height, backpack light colors and body motion,
so that animations can be previewed, e.g. as a video.

Procedural face keyframes are interpolated linearly between keyframes, face animation keyframes (PNG sprite
sequences) are played back frame by frame, and head and lift keyframes move linearly over their duration.

"""

from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import lru_cache
import pathlib

from PIL import Image
import numpy as np

from . import anim_encoder
from . import procedural_face
from . import robot


__all__ = [
    "RenderState",
    "ClipRenderer",

    "clip_duration_ms",
    "load_face_sprites",
    "render_face_params",
    "to_display",
]


FRAME_MS = 1000.0 / robot.FRAME_RATE

# Typical resting values, used before a clip sets them.
DEFAULT_HEAD_ANGLE_DEG = 0.0
DEFAULT_LIFT_HEIGHT_MM = robot.MIN_LIFT_HEIGHT.mm

BACKPACK_LIGHTS = ("left", "front", "middle", "back", "right")


@dataclass
class RenderState:
    """ Robot state at one display frame. """
    time_ms: float
    # 128x64 mode "1" image, as composed before display interlacing.
    face: Image.Image
    head_angle_deg: float = DEFAULT_HEAD_ANGLE_DEG
    lift_height_mm: float = DEFAULT_LIFT_HEIGHT_MM
    # RGB colors for left, front, middle, back, right.
    backpack: tuple[tuple[int, int, int], ...] = field(default_factory=lambda: ((0, 0, 0),) * 5)
    # Body motion: (speed in mm/s, radius in mm or "STRAIGHT"/"TURN_IN_PLACE"), or None when not moving.
    body_motion: tuple[int, float | str] | None = None
    # True while an audio keyframe has just triggered (sound itself is not rendered).
    audio: bool = False


@lru_cache(maxsize=4096)
def render_face_params(params: tuple[float, ...]) -> Image.Image:
    """ Render 43 procedural face parameters to a 128x64 mode "1" image (cached; do not modify the result). """
    return procedural_face.ProceduralFace(list(params)).render()


def _render_face(params: np.ndarray) -> Image.Image:
    # Rounding lets nearly equal interpolated faces share a cache entry.
    return render_face_params(tuple(float(p) for p in np.round(params, 4)))


def to_display(face: Image.Image) -> Image.Image:
    """
    Convert a 128x64 face image to what the OLED shows: Cozmo receives only the even lines (128x32) and
    draws them on every other display row, which gives the face its scan line look.
    """
    np_face = np.array(face.convert("L"))
    out = np.zeros_like(np_face)
    out[::2] = np_face[::2]
    return Image.fromarray(out, mode="L")


def _sprite_paths(face_anim_dir: pathlib.Path | None, name: str) -> list[pathlib.Path]:
    if face_anim_dir is None:
        return []
    directory = face_anim_dir / name
    if not directory.is_dir():
        return []
    return sorted((path for path in directory.iterdir() if path.name.lower().endswith(".png")),
                  key=lambda path: path.name)


def load_face_sprites(face_anim_dir: str | pathlib.Path | None, name: str) -> list[Image.Image]:
    """ Load the images of a face animation (a PNG sprite sequence), as 128x64 mode "1" images. """
    sprites = []
    for path in _sprite_paths(pathlib.Path(face_anim_dir) if face_anim_dir else None, name):
        im = Image.open(path).convert("L").resize((procedural_face.DEFAULT_WIDTH, procedural_face.DEFAULT_HEIGHT))
        sprites.append(im.point(lambda p: 255 if p > 127 else 0).convert("1"))
    return sprites


def clip_duration_ms(clip: anim_encoder.AnimClip, face_anim_dir: str | pathlib.Path | None = None) -> int:
    """ Clip duration, including face sprite sequences if their directory is provided. """
    face_dir = pathlib.Path(face_anim_dir) if face_anim_dir else None
    end = 0
    for kf in clip.keyframes:
        duration = getattr(kf, "duration_ms", 0)
        if isinstance(kf, anim_encoder.AnimFaceAnimation):
            count = len(_sprite_paths(face_dir, kf.anim_name))
            duration = (count * 1000 + robot.FRAME_RATE - 1) // robot.FRAME_RATE
        end = max(end, getattr(kf, "trigger_time_ms", 0) + duration)
    return end


class _Track:
    """ Linear movement of a scalar towards keyframe targets over their duration. """

    def __init__(self, keyframes: list[tuple[int, int, float]], initial: float) -> None:
        self.keyframes = sorted(keyframes)
        self.initial = initial

    def value(self, t: float) -> float:
        value = self.initial
        for i, (start, duration, target) in enumerate(self.keyframes):
            if t < start:
                break
            # The next keyframe interrupts this movement when it starts.
            end = min(t, self.keyframes[i + 1][0]) if i + 1 < len(self.keyframes) else t
            if duration <= 0 or end >= start + duration:
                value = target
            else:
                value = value + (target - value) * (end - start) / duration
        return value


class ClipRenderer:
    """ Renders an animation clip to per-frame robot states. """

    def __init__(self,
                 clip: anim_encoder.AnimClip,
                 face_anim_dir: str | pathlib.Path | None = None,
                 interpolate: bool = True) -> None:
        self.clip = clip
        self.face_anim_dir = pathlib.Path(face_anim_dir) if face_anim_dir else None
        self.interpolate = interpolate
        self.duration_ms = clip_duration_ms(clip, self.face_anim_dir)

        kfs = clip.keyframes
        faces = sorted((kf for kf in kfs if isinstance(kf, anim_encoder.AnimProceduralFace)),
                       key=lambda kf: kf.trigger_time_ms)
        self.face_times = [kf.trigger_time_ms for kf in faces]
        self.face_params = [np.array(kf.face_params(), dtype=np.float64) for kf in faces]
        self.sprites = sorted(((kf.trigger_time_ms, self._load_sprites(kf.anim_name))
                               for kf in kfs if isinstance(kf, anim_encoder.AnimFaceAnimation)),
                              key=lambda item: item[0])
        self.head = _Track([(kf.trigger_time_ms, kf.duration_ms, kf.angle_deg)
                            for kf in kfs if isinstance(kf, anim_encoder.AnimHeadAngle)], DEFAULT_HEAD_ANGLE_DEG)
        self.lift = _Track([(kf.trigger_time_ms, kf.duration_ms, kf.height_mm)
                            for kf in kfs if isinstance(kf, anim_encoder.AnimLiftHeight)], DEFAULT_LIFT_HEIGHT_MM)
        self.lights = [kf for kf in kfs if isinstance(kf, anim_encoder.AnimBackpackLights)]
        self.motions = [kf for kf in kfs if isinstance(kf, anim_encoder.AnimBodyMotion)]
        self.audio_times = [kf.trigger_time_ms for kf in kfs if isinstance(kf, anim_encoder.AnimRobotAudio)]

    def _load_sprites(self, name: str) -> list[Image.Image]:
        return load_face_sprites(self.face_anim_dir, name)

    @property
    def num_frames(self) -> int:
        return self.duration_ms * robot.FRAME_RATE // 1000 + 1

    def face_at(self, t: float) -> Image.Image:
        """
        Face image at time t (ms). A playing sprite sequence takes precedence over procedural faces. After a
        sprite sequence, its last image stays until the next procedural face keyframe.
        """
        # Index of the last procedural face keyframe at or before t.
        i = int(np.searchsorted(self.face_times, t, side="right")) - 1
        for start, sprites in reversed(self.sprites):
            if not sprites or t < start:
                continue
            # Multiply by the integer frame rate before dividing to avoid rounding exact frame boundaries down.
            idx = int((t - start) * robot.FRAME_RATE / 1000)
            if idx < len(sprites) or i < 0 or self.face_times[i] < start + (len(sprites) - 1) * FRAME_MS:
                return sprites[min(idx, len(sprites) - 1)]
            break

        if not self.face_times:
            return _render_face(np.array(procedural_face.ProceduralFace().params))
        if i < 0:
            params = self.face_params[0]
        elif i >= len(self.face_times) - 1 or not self.interpolate:
            params = self.face_params[i]
        else:
            t0, t1 = self.face_times[i], self.face_times[i + 1]
            x = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            params = self.face_params[i] + x * (self.face_params[i + 1] - self.face_params[i])
        return _render_face(params)

    def state_at(self, t: float) -> RenderState:
        backpack = [(0, 0, 0)] * 5
        for lkf in self.lights:
            if lkf.trigger_time_ms <= t < lkf.trigger_time_ms + max(lkf.duration_ms, FRAME_MS):
                backpack = [getattr(lkf, n).rgb() for n in BACKPACK_LIGHTS]
        motion = None
        for mkf in self.motions:
            if mkf.trigger_time_ms <= t < mkf.trigger_time_ms + mkf.duration_ms:
                motion = (mkf.speed, mkf.radius_mm)
        audio = any(start <= t < start + 4 * FRAME_MS for start in self.audio_times)
        return RenderState(
            time_ms=t,
            face=self.face_at(t),
            head_angle_deg=self.head.value(t),
            # Animations use 0 for "fully down"; clamp to the physical range.
            lift_height_mm=min(max(self.lift.value(t), robot.MIN_LIFT_HEIGHT.mm), robot.MAX_LIFT_HEIGHT.mm),
            backpack=tuple(backpack),
            body_motion=motion,
            audio=audio)

    def __iter__(self) -> Iterator[RenderState]:
        for frame in range(self.num_frames):
            yield self.state_at(frame * FRAME_MS)
