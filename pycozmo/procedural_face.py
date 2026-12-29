"""

Cozmo procedural face rendering.

"""

from functools import lru_cache
from collections.abc import Generator, Iterator
import random

from PIL import Image, ImageDraw
import numpy as np

from . import robot


__all__ = [
    "DEFAULT_WIDTH",
    "DEFAULT_HEIGHT",

    "ProceduralLid",
    "ProceduralEye",
    "ProceduralFace",

    "interpolate",
]


DEFAULT_WIDTH = 128
DEFAULT_HEIGHT = 64

DEFAULT_EYE_WIDTH = 28
DEFAULT_EYE_HEIGHT = 40

X_FACTOR = 0.55
Y_FACTOR = 0.25

RESAMPLE = Image.Resampling.NEAREST


class ProceduralBase:
    """ Base class for procedural face parts. Parameters are stored in a list shared by the face, eyes and lids. """

    __slots__ = (
        "params",
        "offset",
        "width",
        "height",
        "eye_width",
        "eye_height",
        "half_eye_width",
        "half_eye_height",
        "scale_factor_lid_height",
        "scale_factor_lid_bend",
    )

    def __init__(self,
                 params: list[float],
                 offset: int,
                 width: int,
                 height: int):
        self.params = params
        self.offset = offset
        self.width = width
        self.height = height
        self.eye_width = width * (DEFAULT_EYE_WIDTH / DEFAULT_WIDTH)
        self.eye_height = height * (DEFAULT_EYE_HEIGHT / DEFAULT_HEIGHT)
        self.half_eye_width = self.eye_width / 2
        self.half_eye_height = self.eye_height / 2
        self.scale_factor_lid_height = 1.2 * self.eye_width
        self.scale_factor_lid_bend = 1.2 * self.half_eye_width


class ProceduralLid(ProceduralBase):
    """ Procedural eye lid. """

    __slots__ = (
        "y_offset",
        "angle_offset",
    )

    def __init__(self,
                 params: list[float],
                 offset: int,
                 y_offset: float,
                 angle_offset: float,
                 width: int,
                 height: int
                 ):
        super().__init__(params, offset, width, height)
        self.y_offset = float(y_offset)
        self.angle_offset = float(angle_offset)

    @property
    def y(self) -> float:
        """ Vertical position, 0.0-1.0. """
        return self.params[self.offset + 0]

    @y.setter
    def y(self, value: float) -> None:
        self.params[self.offset + 0] = value

    @property
    def angle(self) -> float:
        """ Angle in degrees. """
        return self.params[self.offset + 1]

    @angle.setter
    def angle(self, value: float) -> None:
        self.params[self.offset + 1] = value

    @property
    def bend(self) -> float:
        """ Bend, 0.0-1.0. """
        return self.params[self.offset + 2]

    @bend.setter
    def bend(self, value: float) -> None:
        self.params[self.offset + 2] = value

    @classmethod
    @lru_cache(maxsize=3)
    def get_black(cls, width: int, height: int) -> Image.Image:
        """ Return a black image of the given size. """
        return Image.new("1", (width, height), color=0)

    def render(self, im: Image.Image) -> None:
        """ Draw the lid onto an eye image. """
        # Lid image
        lid = Image.new("1", (self.width * 2, self.height * 2), color=0)

        draw = ImageDraw.Draw(lid)

        # Draw lid
        lid_height = int(self.eye_height * self.y)
        x1 = self.width - self.scale_factor_lid_height
        y1 = self.height - 1 - self.half_eye_height
        x2 = self.width + self.scale_factor_lid_height
        y2 = self.height - 1 + lid_height
        draw.rectangle(((x1, y1), (x2, y2)), fill=1)

        bend_height = int(self.eye_height * (1.0 - self.y) * self.bend)
        x3 = self.width - self.scale_factor_lid_bend
        y3 = self.height - 1 + lid_height - bend_height
        x4 = self.width + self.scale_factor_lid_bend
        y4 = self.height - 1 + lid_height + bend_height
        if bend_height >= 0:
            # Lid edge bulges down into the eye.
            draw.chord(((x3, y3), (x4, y4)), 0, 180, fill=1)
        else:
            # Negative bend: lid edge curves up, so cut the upper half-ellipse out of the lid.
            draw.chord(((x3, y4), (x4, y3)), 180, 360, fill=0)

        # Rotate
        lid = lid.rotate(self.angle + self.angle_offset, resample=RESAMPLE, expand=0)

        # Translate and compose
        location = (int((im.size[0] - lid.size[0]) / 2),
                    int((im.size[1] - lid.size[1]) / 2 + self.y_offset))
        black = self.get_black(self.width * 2, self.height * 2)
        im.paste(black, location, lid)


class ProceduralEye(ProceduralBase):
    """ Procedural eye with upper and lower lids. """

    __slots__ = (
        "corner_radius",
        "x_offset",
        "lids",
    )

    def __init__(self,
                 params: list[float],
                 offset: int,
                 x_offset: float = 0.0,
                 width: int = DEFAULT_WIDTH,
                 height: int = DEFAULT_HEIGHT):
        super().__init__(params, offset, width, height)
        self.x_offset = float(x_offset)
        self.corner_radius = (self.width / 20 + self.height / 10)
        self.lids = (
            ProceduralLid(params, offset + 13, -self.half_eye_height, 0.0, self.width, self.height),
            ProceduralLid(params, offset + 13 + 3, self.half_eye_height + 1, 180.0, self.width, self.height)
        )

    @property
    def center_x(self) -> float:
        """ Horizontal offset. """
        return self.params[self.offset + 0]

    @center_x.setter
    def center_x(self, value: float) -> None:
        self.params[self.offset + 0] = value

    @property
    def center_y(self) -> float:
        """ Vertical offset. """
        return self.params[self.offset + 1]

    @center_y.setter
    def center_y(self, value: float) -> None:
        self.params[self.offset + 1] = value

    @property
    def scale_x(self) -> float:
        """ Horizontal scale. """
        return self.params[self.offset + 2]

    @scale_x.setter
    def scale_x(self, value: float) -> None:
        self.params[self.offset + 2] = value

    @property
    def scale_y(self) -> float:
        """ Vertical scale. """
        return self.params[self.offset + 3]

    @scale_y.setter
    def scale_y(self, value: float) -> None:
        self.params[self.offset + 3] = value

    @property
    def angle(self) -> float:
        """ Angle in degrees. """
        return self.params[self.offset + 4]

    @angle.setter
    def angle(self, value: float) -> None:
        self.params[self.offset + 4] = value

    @property
    def lower_inner_radius_x(self) -> float:
        """ Horizontal radius of the lower inner corner, 0.0-1.0. """
        return self.params[self.offset + 5]

    @lower_inner_radius_x.setter
    def lower_inner_radius_x(self, value: float) -> None:
        self.params[self.offset + 5] = value

    @property
    def lower_inner_radius_y(self) -> float:
        """ Vertical radius of the lower inner corner, 0.0-1.0. """
        return self.params[self.offset + 6]

    @lower_inner_radius_y.setter
    def lower_inner_radius_y(self, value: float) -> None:
        self.params[self.offset + 6] = value

    @property
    def lower_outer_radius_x(self) -> float:
        """ Horizontal radius of the lower outer corner, 0.0-1.0. """
        return self.params[self.offset + 7]

    @lower_outer_radius_x.setter
    def lower_outer_radius_x(self, value: float) -> None:
        self.params[self.offset + 7] = value

    @property
    def lower_outer_radius_y(self) -> float:
        """ Vertical radius of the lower outer corner, 0.0-1.0. """
        return self.params[self.offset + 8]

    @lower_outer_radius_y.setter
    def lower_outer_radius_y(self, value: float) -> None:
        self.params[self.offset + 8] = value

    @property
    def upper_inner_radius_x(self) -> float:
        """ Horizontal radius of the upper inner corner, 0.0-1.0. """
        return self.params[self.offset + 9]

    @upper_inner_radius_x.setter
    def upper_inner_radius_x(self, value: float) -> None:
        self.params[self.offset + 9] = value

    @property
    def upper_inner_radius_y(self) -> float:
        """ Vertical radius of the upper inner corner, 0.0-1.0. """
        return self.params[self.offset + 10]

    @upper_inner_radius_y.setter
    def upper_inner_radius_y(self, value: float) -> None:
        self.params[self.offset + 10] = value

    @property
    def upper_outer_radius_x(self) -> float:
        """ Horizontal radius of the upper outer corner, 0.0-1.0. """
        return self.params[self.offset + 11]

    @upper_outer_radius_x.setter
    def upper_outer_radius_x(self, value: float) -> None:
        self.params[self.offset + 11] = value

    @property
    def upper_outer_radius_y(self) -> float:
        """ Vertical radius of the upper outer corner, 0.0-1.0. """
        return self.params[self.offset + 12]

    @upper_outer_radius_y.setter
    def upper_outer_radius_y(self, value: float) -> None:
        self.params[self.offset + 12] = value

    @staticmethod
    def _draw_rect(draw: ImageDraw.ImageDraw, x3: float, y3: float, x4: float, y4: float) -> None:
        # Large corner radii make the corners overlap and invert the box of the rectangle between them, which
        # Pillow rejects. There is nothing to fill between the corners then.
        if x4 >= x3 and y4 >= y3:
            draw.rectangle(((x3, y3), (x4, y4)), fill=1)

    def _render_inner_rect(self, draw: ImageDraw.ImageDraw, y1: float, x2: float, y2: float) -> None:
        x3 = x2 - int(self.corner_radius * max(self.upper_inner_radius_x, self.lower_inner_radius_x))
        y3 = y1 + int(self.corner_radius * self.upper_inner_radius_y)
        x4 = x2
        y4 = y2 - int(self.corner_radius * self.lower_inner_radius_y)
        self._draw_rect(draw, x3, y3, x4, y4)

    def _render_upper_rect(self, draw: ImageDraw.ImageDraw, x1: float, y1: float, x2: float) -> None:
        x3 = x1 + int(self.corner_radius * self.upper_outer_radius_x)
        y3 = y1
        x4 = x2 - int(self.corner_radius * self.upper_inner_radius_x)
        y4 = y1 + int(self.corner_radius * max(self.upper_outer_radius_y, self.upper_inner_radius_y))
        self._draw_rect(draw, x3, y3, x4, y4)

    def _render_outer_rect(self, draw: ImageDraw.ImageDraw, x1: float, y1: float, y2: float) -> None:
        x3 = x1
        y3 = y1 + int(self.corner_radius * self.upper_outer_radius_y)
        x4 = x1 + int(self.corner_radius * max(self.upper_outer_radius_x, self.lower_outer_radius_x))
        y4 = y2 - int(self.corner_radius * self.lower_outer_radius_y)
        self._draw_rect(draw, x3, y3, x4, y4)

    def _render_lower_rect(self, draw: ImageDraw.ImageDraw, x1: float, x2: float, y2: float) -> None:
        x3 = x1 + int(self.corner_radius * self.lower_outer_radius_x)
        y3 = y2 - int(self.corner_radius * max(self.lower_outer_radius_y, self.lower_inner_radius_y))
        x4 = x2 - int(self.corner_radius * self.lower_inner_radius_x)
        y4 = y2
        self._draw_rect(draw, x3, y3, x4, y4)

    def _render_center_rect(self, draw: ImageDraw.ImageDraw, x1: float, y1: float, x2: float, y2: float) -> None:
        x3 = x1 + int(self.corner_radius * max(self.upper_outer_radius_x, self.lower_outer_radius_x)) - 2
        y3 = y1 + int(self.corner_radius * max(self.upper_outer_radius_y, self.upper_inner_radius_y)) - 1
        x4 = x2 - int(self.corner_radius * max(self.upper_inner_radius_x, self.lower_inner_radius_x)) + 2
        y4 = y2 - int(self.corner_radius * max(self.lower_outer_radius_y, self.lower_inner_radius_y)) + 1
        self._draw_rect(draw, x3, y3, x4, y4)

    def _render_lower_inner_pie(self, draw: ImageDraw.ImageDraw, x2: float, y2: float) -> None:
        x3 = x2 - 2 * int(self.corner_radius * self.lower_inner_radius_x)
        y3 = y2 - 2 * int(self.corner_radius * self.lower_inner_radius_y)
        x4 = x2
        y4 = y2
        draw.pieslice(((x3, y3), (x4, y4)), 0, 90, fill=1)

    def _render_upper_inner_pie(self, draw: ImageDraw.ImageDraw, y1: float, x2: float) -> None:
        x3 = x2 - 2 * int(self.corner_radius * self.upper_inner_radius_x)
        y3 = y1
        x4 = x2
        y4 = y1 + 2 * int(self.corner_radius * self.upper_inner_radius_y)
        draw.pieslice(((x3, y3), (x4, y4)), 270, 360, fill=1)

    def _render_upper_outer_pie(self, draw: ImageDraw.ImageDraw, x1: float, y1: float) -> None:
        x3 = x1
        y3 = y1
        x4 = x1 + 2 * int(self.corner_radius * self.upper_outer_radius_x)
        y4 = y1 + 2 * int(self.corner_radius * self.upper_outer_radius_y)
        draw.pieslice(((x3, y3), (x4, y4)), 180, 270, fill=1)

    def _render_lower_outer_pie(self, draw: ImageDraw.ImageDraw, x1: float, y2: float) -> None:
        x3 = x1
        y3 = y2 - 2 * int(self.corner_radius * self.lower_outer_radius_y)
        x4 = x1 + 2 * int(self.corner_radius * self.lower_outer_radius_x)
        y4 = y2
        draw.pieslice(((x3, y3), (x4, y4)), 90, 180, fill=1)

    def render(self, im: Image.Image) -> None:
        """ Draw the eye onto a face image. """
        # Eye image
        eye = Image.new("1", (self.width, self.height), color=0)

        draw = ImageDraw.Draw(eye)
        x1 = eye.size[0] // 2 - self.half_eye_width
        y1 = eye.size[1] // 2 - self.half_eye_height
        x2 = eye.size[0] // 2 + self.half_eye_width
        y2 = eye.size[1] // 2 + self.half_eye_height
        self._render_inner_rect(draw, y1, x2, y2)
        self._render_upper_rect(draw, x1, y1, x2)
        self._render_outer_rect(draw, x1, y1, y2)
        self._render_lower_rect(draw, x1, x2, y2)
        self._render_center_rect(draw, x1, y1, x2, y2)
        self._render_lower_inner_pie(draw, x2, y2)
        self._render_upper_inner_pie(draw, y1, x2)
        self._render_upper_outer_pie(draw, x1, y1)
        self._render_lower_outer_pie(draw, x1, y2)

        # Draw lids
        for lid in self.lids:
            lid.render(eye)

        # Rotate
        eye = eye.rotate(self.angle, resample=RESAMPLE, expand=1)

        # Scale
        scale = (int(float(eye.size[0]) * self.scale_x),
                 int(float(eye.size[1]) * self.scale_y))
        try:
            eye = eye.resize(scale, resample=RESAMPLE)
        except ValueError:
            # Scale factors can be extremely small and Pillow cannot handle resize() with both scale factors of 0.
            return

        # Translate and compose
        location = (int((im.size[0] - eye.size[0]) / 2 + self.center_x * X_FACTOR + self.x_offset),
                    int((im.size[1] - eye.size[1]) / 2 + self.center_y * Y_FACTOR))
        im.paste(eye, location, eye)


class ProceduralFace(ProceduralBase):
    """ Procedural face with two eyes, described by 43 parameters: 5 for the face and 19 for each eye. """

    __slots__ = (
        "eyes",
    )

    def __init__(self,
                 params: list[float] | None = None,
                 width: int = DEFAULT_WIDTH,
                 height: int = DEFAULT_HEIGHT
                 ):
        if params is None:
            params = [
                # face parameters
                0.0, 0.0,
                1.0, 1.0,
                0.0,
                # left eye parameters
                0.0, 0.0,
                1.0, 1.0,
                0.0,
                0.5, 0.5, 0.5, 0.5,
                0.5, 0.5, 0.5, 0.5,
                0.0, 0.0, 0.0,
                0.0, 0.0, 0.0,
                # right eye parameters
                0.0, 0.0,
                1.0, 1.0,
                0.0,
                0.5, 0.5, 0.5, 0.5,
                0.5, 0.5, 0.5, 0.5,
                0.0, 0.0, 0.0,
                0.0, 0.0, 0.0,
            ]
        if len(params) < 5 + 19 + 19:
            raise ValueError("Procedural face parameters must be a list of 43 floating point values.")
        super().__init__(params, 0, width, height)
        eye_offset = int(self.width / 5)
        self.eyes = (
            ProceduralEye(params, 5, -eye_offset, self.width, self.height),
            ProceduralEye(params, 5 + 19, eye_offset, self.width, self.height),
        )

    @property
    def center_x(self) -> float:
        """ Horizontal offset. """
        return self.params[self.offset + 0]

    @center_x.setter
    def center_x(self, value: float) -> None:
        self.params[self.offset + 0] = value

    @property
    def center_y(self) -> float:
        """ Vertical offset. """
        return self.params[self.offset + 1]

    @center_y.setter
    def center_y(self, value: float) -> None:
        self.params[self.offset + 1] = value

    @property
    def scale_x(self) -> float:
        """ Horizontal scale. """
        return self.params[self.offset + 2]

    @scale_x.setter
    def scale_x(self, value: float) -> None:
        self.params[self.offset + 2] = value

    @property
    def scale_y(self) -> float:
        """ Vertical scale. """
        return self.params[self.offset + 3]

    @scale_y.setter
    def scale_y(self, value: float) -> None:
        self.params[self.offset + 3] = value

    @property
    def angle(self) -> float:
        """ Angle in degrees. """
        return self.params[self.offset + 4]

    @angle.setter
    def angle(self, value: float) -> None:
        self.params[self.offset + 4] = value

    def render(self) -> Image.Image:
        """ Render the face to a black and white image. """
        # Background image
        im = Image.new("1", (self.width, self.height), color=0)

        # Face image
        face = Image.new("1", (self.width, self.height), color=0)

        # Draw eyes
        for eye in self.eyes:
            eye.render(face)

        # Rotate
        face = face.rotate(self.angle, resample=RESAMPLE, expand=1)

        # Scale
        scale = (int(float(face.size[0]) * self.scale_x),
                 int(float(face.size[1]) * self.scale_y))
        try:
            face = face.resize(scale, resample=RESAMPLE)
        except ValueError:
            # Scale factors can be extremely small and Pillow cannot handle resize() with both scale factors of 0.
            return im

        # Translate and compose
        location = (int((im.size[0] - face.size[0]) / 2 + self.center_x * X_FACTOR),
                    int((im.size[1] - face.size[1]) / 2 + self.center_y * Y_FACTOR))
        im.paste(face, location)

        return im


def interpolate(
        from_face: ProceduralFace,
        to_face: ProceduralFace,
        steps: int) -> Generator[ProceduralFace, None, None]:
    """ Given two ProceduralFace objects, generate interpolated ProceduralFace objects in a number of steps. """
    if steps < 2:
        raise ValueError("At least 2 steps needed for interpolation.")
    for step in range(steps):
        x = step / (steps - 1)
        params = []
        for i in range(len(from_face.params)):
            # https://en.wikipedia.org/wiki/Interpolation
            y = from_face.params[i] + x * (to_face.params[i] - from_face.params[i])
            params.append(y)
        face = ProceduralFace(params)
        yield face


class ProceduralFaceGenerator:
    """ A generator class to produce eye animation. """

    MAX_X_OFFSET = 10.0
    MAX_Y_OFFSET = 50.0
    MAX_EYE_SCALE = 0.25
    SACCADE_STEPS = robot.FRAME_RATE // 5

    MAX_PAUSE_DURATION = robot.FRAME_RATE * 2

    BLINK_FREQUENCY = 4
    BLINK_SCALE_X = 15.0
    BLINK_SCALE_Y = 0.01
    BLINK_STEPS = robot.FRAME_RATE // 6

    def __init__(self) -> None:
        self.current_face = ProceduralFace()

    @staticmethod
    def _render(face: ProceduralFace) -> Image.Image:
        """ Render a face at the resolution of the robot's display. """
        return Image.fromarray(np.array(face.render())[::2])

    def render_current(self) -> Image.Image:
        """ Render the current face, e.g. to show it again while the generator pauses. """
        return self._render(self.current_face)

    def _blink(self) -> Iterator[Image.Image]:
        """ Generate blink animation. """

        # Create blink face at the position of the current face.
        target_face = ProceduralFace(list(self.current_face.params))
        target_face.scale_y = self.BLINK_SCALE_Y
        target_face.eyes[0].scale_x = self.BLINK_SCALE_X
        target_face.eyes[1].scale_x = self.BLINK_SCALE_X
        target_face.eyes[0].scale_y = self.BLINK_SCALE_Y
        target_face.eyes[1].scale_y = self.BLINK_SCALE_Y

        # Transition form current face to blink face.
        face_generator = interpolate(self.current_face, target_face, self.BLINK_STEPS)
        for face in face_generator:
            yield self._render(face)

        # Transition form blink face back to the current face.
        face_generator = interpolate(target_face, self.current_face, self.BLINK_STEPS)
        for face in face_generator:
            yield self._render(face)

    def __iter__(self) -> Iterator[Image.Image | None]:
        """ Generate eye animation. """

        while True:

            target_face = ProceduralFace()

            # Place the face randomly to simulate - eye saccades.
            target_face.center_x = random.uniform(-self.MAX_X_OFFSET, self.MAX_X_OFFSET)
            target_face.center_y = random.uniform(-self.MAX_Y_OFFSET, self.MAX_Y_OFFSET)

            # Bring eyes closer.
            target_face.eyes[0].center_x += 12
            target_face.eyes[1].center_x -= 12

            # Scale the eyes proportional to the offset from the center.
            scale_1 = 1.0 + abs(self.current_face.center_x) * self.MAX_EYE_SCALE / self.MAX_X_OFFSET
            scale_2 = 1.0 - abs(self.current_face.center_x) * self.MAX_EYE_SCALE / self.MAX_Y_OFFSET
            i = 0 if target_face.center_x < 0 else 1
            target_face.eyes[i].scale_x = scale_1
            target_face.eyes[i].scale_y = scale_1 - 0.2
            target_face.eyes[1 - i].scale_x = scale_2
            target_face.eyes[1 - i].scale_y = scale_2 - 0.2

            face_generator = interpolate(self.current_face, target_face, self.SACCADE_STEPS)
            for face in face_generator:
                yield self._render(face)

            self.current_face = target_face

            # Random pause.
            for i in range(random.randint(0, self.MAX_PAUSE_DURATION)):
                yield None

            # Random blink
            if random.randint(0, self.BLINK_FREQUENCY) == 0:
                yield from self._blink()
