import pytest

from pycozmo import handling
from pycozmo import robot
from pycozmo import util


STILL = util.Vector3(0.0, 0.0, robot.GRAVITY)


def shaken_accel(deviation: float) -> util.Vector3:
    return util.Vector3(0.0, 0.0, robot.GRAVITY + deviation)


class TestShakeDetector:

    def test_handling_is_not_shaking(self) -> None:
        detector = handling.ShakeDetector()
        # Laying the robot down: deviations up to 3000 mm/s^2.
        changes = [detector.update(i / 30.0, shaken_accel(2500.0 if i % 2 else -2500.0)) for i in range(60)]
        assert not any(changes)
        assert not detector.shaken
        assert detector.level == pytest.approx(2500.0)

    def test_shake_starts(self) -> None:
        detector = handling.ShakeDetector()
        changes = [detector.update(i / 30.0, shaken_accel(20000.0)) for i in range(30)]
        assert changes == [True] + [False] * 29
        assert detector.shaken
        assert detector.peak == pytest.approx(20000.0)

    def test_shake_stops(self) -> None:
        detector = handling.ShakeDetector()
        for i in range(30):
            detector.update(i / 30.0, shaken_accel(20000.0))
        # Still again: shaking stops once the window has mostly small deviations.
        changes = [detector.update(1.0 + i / 30.0, STILL) for i in range(30)]
        assert changes.index(True) <= (handling.ShakeDetector.WINDOW + 0.1) * 30
        assert changes.count(True) == 1
        assert not detector.shaken
        assert detector.peak == pytest.approx(20000.0)

    def test_window(self) -> None:
        detector = handling.ShakeDetector()
        detector.update(0.0, shaken_accel(10000.0))
        detector.update(1.0, STILL)
        assert detector.level == 0.0


class TestOrientationFilter:

    def test_holds(self) -> None:
        orientation_filter = handling.OrientationFilter()
        assert not orientation_filter.update(0.0, robot.RobotOrientation.ON_BACK)
        assert not orientation_filter.update(0.4, robot.RobotOrientation.ON_BACK)
        assert orientation_filter.update(0.5, robot.RobotOrientation.ON_BACK)
        assert orientation_filter.orientation == robot.RobotOrientation.ON_BACK
        assert not orientation_filter.update(0.6, robot.RobotOrientation.ON_BACK)

    def test_flicker(self) -> None:
        orientation_filter = handling.OrientationFilter()
        sides = [robot.RobotOrientation.ON_RIGHT_SIDE, robot.RobotOrientation.ON_THREADS]
        assert not any(orientation_filter.update(i * 0.2, sides[i % 2]) for i in range(20))
        assert orientation_filter.orientation == robot.RobotOrientation.ON_THREADS

    def test_not_steady(self) -> None:
        orientation_filter = handling.OrientationFilter()
        assert not any(
            orientation_filter.update(i * 0.1, robot.RobotOrientation.ON_FACE, steady=False) for i in range(20))
        assert not orientation_filter.update(2.1, robot.RobotOrientation.ON_FACE)
        assert orientation_filter.update(2.6, robot.RobotOrientation.ON_FACE)
