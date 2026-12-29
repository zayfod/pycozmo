import pytest

from pycozmo import util
from pycozmo.behavior import BehaviorReactToReturnedToTreads

from tests.behavior.fakes import FakeClient
from tests.behavior.orientation import run, speed_up


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    speed_up(monkeypatch)


@pytest.mark.parametrize("pitch,calibrations", [(0.0, []), (-20.0, [(True, False)])])
def test_returned_to_treads(pitch: float, calibrations: list[tuple[bool, bool]],
                            monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(BehaviorReactToReturnedToTreads, "CALIBRATION_TIME", 0.01)
    cli = FakeClient()
    cli.pose_pitch = util.Angle(degrees=pitch)
    assert run(BehaviorReactToReturnedToTreads, cli) == []
    assert cli.calibrations == calibrations
