import pytest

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
