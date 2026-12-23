import math

import pytest

from pycozmo import robot
from pycozmo import util


G = robot.GRAVITY
LEVEL = util.Angle(radians=0.0)


def head_reading(body_x: float, body_y: float, body_z: float, head_angle: util.Angle) -> util.Vector3:
    """ Accelerometer reading in the head frame, for a reading in the body frame. """
    cos_h = math.cos(head_angle.radians)
    sin_h = math.sin(head_angle.radians)
    return util.Vector3(body_x * cos_h + body_z * sin_h, body_y, -body_x * sin_h + body_z * cos_h)


def test_body_accel_corrects_head_angle() -> None:
    # Measured on a robot on its treads, with the head down.
    body = robot.get_body_accel(util.Vector3(-4194.3, -177.1, 9765.2), util.Angle(degrees=-24.7))
    assert abs(body.x) < 0.15 * G
    assert body.z == pytest.approx(10629, rel=0.01)


@pytest.mark.parametrize("body, expected", [
    ((0.0, 0.0, G), robot.RobotOrientation.ON_THREADS),
    ((G, 0.0, 0.0), robot.RobotOrientation.ON_BACK),
    ((-G, 0.0, 0.0), robot.RobotOrientation.ON_FACE),
    ((0.0, -G, 0.0), robot.RobotOrientation.ON_LEFT_SIDE),
    ((0.0, G, 0.0), robot.RobotOrientation.ON_RIGHT_SIDE),
])
@pytest.mark.parametrize("head_angle", [robot.MIN_HEAD_ANGLE, LEVEL, robot.MAX_HEAD_ANGLE])
def test_orientation(body: tuple[float, float, float], expected: robot.RobotOrientation,
                     head_angle: util.Angle) -> None:
    accel = head_reading(*body, head_angle)
    previous = robot.RobotOrientation.ON_FACE if expected != robot.RobotOrientation.ON_FACE else \
        robot.RobotOrientation.ON_BACK
    assert robot.get_orientation(accel, head_angle, previous) == expected


@pytest.mark.parametrize("accel", [
    # Tilted by 45 degrees.
    util.Vector3(0.0, G * math.sin(math.radians(45)), G * math.cos(math.radians(45))),
    # Falling.
    util.Vector3(0.0, 0.0, 0.1 * G),
    # Shaken.
    util.Vector3(0.0, 3 * G, 0.0),
    # Upside down.
    util.Vector3(0.0, 0.0, -G),
])
def test_orientation_keeps_previous(accel: util.Vector3) -> None:
    previous = robot.RobotOrientation.ON_BACK
    assert robot.get_orientation(accel, LEVEL, previous) == previous
