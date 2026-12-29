import threading
import time

import pytest

from pycozmo.behavior import BehaviorReactToPickup

from tests.behavior.fakes import FakeClient


@pytest.fixture
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(BehaviorReactToPickup, "START_DELAY", 0.0)
    monkeypatch.setattr(BehaviorReactToPickup, "REPEAT_DELAY", (0.1, 0.2))
    monkeypatch.setattr(BehaviorReactToPickup, "CALIBRATION_TIME", 0.05)
    monkeypatch.setattr(BehaviorReactToPickup, "POLL_INTERVAL", 0.01)


class TestReactToPickup:

    def setup_method(self) -> None:
        self.cli = FakeClient()
        self.cli.robot_picked_up = True
        self.behavior = BehaviorReactToPickup(self.cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        self.cli.behavior = self.behavior

    def teardown_method(self) -> None:
        self.behavior.deactivate()

    def put_down_after(self, delay: float) -> None:
        threading.Timer(delay, setattr, (self.cli, "robot_picked_up", False)).start()

    @pytest.mark.usefixtures("fast")
    def test_reacts_until_put_down(self) -> None:
        self.put_down_after(0.5)
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        # Reactions repeat less and less often: at 0 s, after 0.1-0.2 s and after 0.13-0.27 s more.
        assert 2 <= len(self.cli.anims) <= 4
        assert set(self.cli.anims) == {"ReactToPickup"}
        assert self.behavior.repeat_factor == pytest.approx(1.0 + 0.33 * len(self.cli.anims))
        assert self.cli.calibrations == []

    @pytest.mark.usefixtures("fast")
    def test_put_down(self) -> None:
        self.cli.robot_picked_up = False
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == []

    @pytest.mark.usefixtures("fast")
    def test_on_charger(self) -> None:
        self.cli.robot_on_charger = True
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == []

    @pytest.mark.usefixtures("fast")
    def test_surface_calibrates_head(self) -> None:
        self.cli.cliff_data_raw = (400, 0, 0, 0)
        self.put_down_after(0.2)
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == []
        assert self.cli.calibrations
        assert set(self.cli.calibrations) == {(True, False)}

    @pytest.mark.usefixtures("fast")
    def test_next_reaction_time_kept(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Long enough for the next reaction not to be due on slow test machines.
        monkeypatch.setattr(BehaviorReactToPickup, "REPEAT_DELAY", (10.0, 20.0))
        self.put_down_after(0.05)
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == ["ReactToPickup"]
        self.behavior.deactivate()
        # Picked up again right away: the next reaction is not due yet.
        self.cli.conn.done.clear()
        self.cli.robot_picked_up = True
        self.put_down_after(0.03)
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == ["ReactToPickup"]

    def test_deactivate(self) -> None:
        self.behavior.activate()
        time.sleep(0.1)
        self.behavior.deactivate()
        assert not self.cli.conn.done.is_set()

    def test_deactivate_before_playing(self) -> None:
        # deactivate() runs while _play() waits to check whether the behavior stopped.
        with self.behavior.lock:
            thread = threading.Thread(target=self.behavior._play, args=("ReactToPickup", ))
            thread.start()
            self.behavior.deactivate()
        thread.join(5.0)
        assert self.cli.anims == []
