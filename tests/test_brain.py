from queue import Queue
from threading import Thread
import time
from unittest.mock import Mock

import pytest

from pycozmo import brain as brain_module
from pycozmo.behavior import BehaviorReactToOnCharger, ReactionTrigger
from pycozmo.brain import Brain

from tests.behavior.fakes import FakeClient


@pytest.mark.parametrize("trigger,activated", [("Hiccup", []), ("RobotPickedUp", ["ReactToPickup"])])
def test_brain_skips_disabled_reaction_triggers(
        trigger: str, activated: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    brain = Brain.__new__(Brain)
    brain.behavior = BehaviorReactToOnCharger(FakeClient(), {"behaviorID": "ReactToOnCharger"})  # type: ignore[arg-type]
    brain.reaction_trigger_beahvior_map = {
        "Hiccup": ReactionTrigger("Hiccup", "Hiccup"),
        "RobotPickedUp": ReactionTrigger("RobotPickedUp", "ReactToPickup"),
    }
    calls: list[str] = []
    monkeypatch.setattr(brain, "activate_behavior", calls.append)
    brain.process_reaction(trigger)
    assert calls == activated


def test_brain_thread_runs_heartbeat_and_reactions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(brain_module, "HEARTBEAT_INTERVAL", 0.01)
    monkeypatch.setattr(brain_module, "HICCUP_INTERVAL", 0.05)
    brain = Brain.__new__(Brain)
    brain.cli = Mock()
    brain.stop_flag = False
    brain.reaction_queue = Queue()
    emotion_type = Mock()
    # A failure must not end the thread.
    emotion_type.update.side_effect = [RuntimeError("Test error.")] + [None] * 100000
    brain.emotion_types = {"Happy": emotion_type}
    brain.emotion_events = {}
    reactions: list[str] = []
    monkeypatch.setattr(brain, "process_reaction", reactions.append)
    brain.reaction_thread = Thread(daemon=True, target=brain.reaction_thread_run)
    brain.reaction_thread.start()
    brain.post_reaction("RobotPickedUp")
    deadline = time.monotonic() + 10.0
    while "Hiccup" not in reactions and time.monotonic() < deadline:
        time.sleep(0.01)
    # Stopping does not wait for the next heartbeat.
    monkeypatch.setattr(brain_module, "HEARTBEAT_INTERVAL", 60.0)
    time.sleep(0.05)
    start = time.monotonic()
    brain.stop()
    assert time.monotonic() - start < 10.0
    assert reactions[0] == "RobotPickedUp"
    assert "Hiccup" in reactions
    assert emotion_type.update.call_count > 1
