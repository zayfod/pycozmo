"""

Detection of how the robot is handled: shaking and lying on its back, side or face, from robot state readings.

"""

from collections import deque
import math

from . import robot
from . import util


__all__ = [
    "ShakeDetector",
    "OrientationFilter",
]


class ShakeDetector:
    """
    Detect shaking from how far the accelerometer magnitude strays from gravity.

    The shake level is the RMS deviation from gravity over the last WINDOW seconds, in mm/s^2. On a robot, picking up,
    rotating and laying it down stays below 3000, a gentle shake reaches about 10000 and a hard one about 22000.
    """

    #: Seconds of readings that the shake level is computed from.
    WINDOW = 0.5
    #: Shake level in mm/s^2 at which shaking starts.
    START_LEVEL = 5000.0
    #: Shake level in mm/s^2 below which shaking stops.
    STOP_LEVEL = 3000.0

    def __init__(self) -> None:
        self.samples: deque[tuple[float, float]] = deque()
        self.sum = 0.0
        #: Shake level of the latest readings, in mm/s^2.
        self.level = 0.0
        #: Whether the robot is shaken.
        self.shaken = False
        #: Highest shake level of the current or last shake, in mm/s^2.
        self.peak = 0.0

    def update(self, now: float, accel: util.Vector3) -> bool:
        """ Add an accelerometer reading, taken at time now in seconds. Return whether shaken changed. """
        deviation = math.sqrt(accel.x ** 2 + accel.y ** 2 + accel.z ** 2) - robot.GRAVITY
        self.samples.append((now, deviation ** 2))
        self.sum += deviation ** 2
        while self.samples[0][0] <= now - self.WINDOW:
            self.sum -= self.samples.popleft()[1]
        self.level = math.sqrt(max(0.0, self.sum) / len(self.samples))
        if not self.shaken and self.level >= self.START_LEVEL:
            self.shaken = True
            self.peak = self.level
            return True
        if self.shaken:
            self.peak = max(self.peak, self.level)
            if self.level < self.STOP_LEVEL:
                self.shaken = False
                return True
        return False


class OrientationFilter:
    """
    Report an orientation once it has held for HOLD_TIME seconds.

    Orientation readings flicker while the robot is laid down, turned over or shaken.
    """

    #: Seconds that an orientation has to hold.
    HOLD_TIME = 0.5

    def __init__(self, orientation: robot.RobotOrientation = robot.RobotOrientation.ON_THREADS) -> None:
        #: The orientation that has held.
        self.orientation = orientation
        self.candidate = orientation
        self.candidate_time = -math.inf

    def update(self, now: float, orientation: robot.RobotOrientation, steady: bool = True) -> bool:
        """
        Add an orientation reading, taken at time now in seconds. A reading that is not steady, e.g. while the robot is
        shaken, restarts the hold time. Return whether the orientation changed.
        """
        if orientation != self.candidate or not steady:
            self.candidate = orientation
            self.candidate_time = now
        if self.candidate != self.orientation and now - self.candidate_time >= self.HOLD_TIME:
            self.orientation = self.candidate
            return True
        return False
