import math
import random
from typing import Any
from unittest.mock import Mock

import pytest

from pycozmo import activity
from pycozmo import behavior
from pycozmo import needs
from pycozmo import util

from tests.behavior.fakes import FakeClient


ACTIVITY_DIR = util.get_cozmo_asset_dir() / "cozmo_resources" / "config" / "engine" / "behaviorSystem"


class FakeBehavior(behavior.Behavior):
    """ An implemented behavior that does nothing. """

    def activate(self) -> None:
        pass


def make_behaviors(cli: FakeClient, confs: dict[str, dict[str, Any]]) -> dict[str, behavior.Behavior]:
    behaviors: dict[str, behavior.Behavior] = {}
    for behavior_id, conf in confs.items():
        cls = conf.pop("class", FakeBehavior)
        behaviors[behavior_id] = cls(cli, {"behaviorID": behavior_id, **conf})
    return behaviors


def pick_last(seq: list[int]) -> int:
    return seq[-1]


def scoring(*entries: tuple[str, float] | tuple[str, float, list[tuple[float, float]]]) -> activity.BehaviorChooser:
    behaviors = []
    for entry in entries:
        score: dict[str, Any] = {"flatScore": entry[1]}
        if len(entry) == 3:
            score["repetitionPenalty"] = {"nodes": [{"x": x, "y": y} for x, y in entry[2]]}
        behaviors.append({"behaviorID": entry[0], "scoring": score})
    return activity.BehaviorChooser("Scoring", behaviors)


def single(behavior_id: str) -> dict[str, Any]:
    return {"type": "Scoring", "behaviors": [{"behaviorID": behavior_id, "scoring": {"flatScore": 1}}]}


def behaviors_activity(activity_id: str, chooser: dict[str, Any], **strategy: Any) -> activity.Activity:
    return activity.from_dict({
        "activityID": activity_id,
        "activityType": "BehaviorsOnly",
        "activityStrategy": {"type": "Simple", **strategy},
        "behaviorChooser": chooser,
    })


def freeplay(*sub_activities: tuple[str, int]) -> activity.FreeplayActivity:
    act = activity.from_dict({
        "activityID": "Freeplay",
        "activityType": "Freeplay",
        "activityStrategy": {"type": "Simple"},
        "desiredActivityNames": {
            "faceAndCubeActivityName": "Socialize", "faceOnlyActivityName": "Socialize",
            "cubeOnlyActivityName": "PlayAlone", "noFaceNoCubeActivityName": "Hiking"},
        "subActivities": [{"activityID": a, "activityPriority": p} for a, p in sub_activities],
    })
    assert isinstance(act, activity.FreeplayActivity)
    return act


def chosen_id(b: behavior.Behavior | None) -> str | None:
    return b.get_id() if b is not None else None


def current_id(fp: activity.FreeplayActivity) -> str | None:
    return fp.current.id if fp.current is not None else None


class TestBehaviorWantsToRun:

    def test_not_implemented(self) -> None:
        cli = FakeClient()
        assert not behavior.Behavior(cli, {"behaviorID": "Test"}).wants_to_run(behavior.BehaviorContext(0.0))  # type: ignore[arg-type]
        assert FakeBehavior(cli, {"behaviorID": "Test"}).wants_to_run(behavior.BehaviorContext(0.0))  # type: ignore[arg-type]

    def test_unimplemented_strategy(self) -> None:
        conf = {"behaviorID": "Test", "wantsToRunStrategyConfig": {"strategyType": "ObstacleDetected"}}
        assert not FakeBehavior(FakeClient(), conf).wants_to_run(behavior.BehaviorContext(0.0))  # type: ignore[arg-type]

    @pytest.mark.parametrize("key,field", [
        ("requiredRecentSwitchToParent_sec", "activity_start_time"),
        ("requiredRecentDriveOffCharger_sec", "drive_off_charger_time"),
    ])
    def test_required_recent(self, key: str, field: str) -> None:
        b = FakeBehavior(FakeClient(), {"behaviorID": "Test", key: 1.0})  # type: ignore[arg-type]
        assert not b.wants_to_run(behavior.BehaviorContext(10.0))
        assert b.wants_to_run(behavior.BehaviorContext(10.0, **{field: 9.0}))
        assert not b.wants_to_run(behavior.BehaviorContext(10.0, **{field: 8.5}))

    def test_drive_off_charger(self) -> None:
        cli = FakeClient()
        b = behavior.BehaviorDriveOffCharger(cli, {"behaviorID": "DriveOffCharger"})  # type: ignore[arg-type]
        assert not b.wants_to_run(behavior.BehaviorContext(0.0))
        cli.robot_on_charger = True
        assert b.wants_to_run(behavior.BehaviorContext(0.0))


class TestBehaviorChooser:

    def test_scoring_chooses_highest_runnable(self) -> None:
        behaviors = make_behaviors(FakeClient(), {"High": {"class": behavior.Behavior}, "Mid": {}, "Low": {}})
        chooser = scoring(("High", 10.0), ("Mid", 5.0), ("Low", 1.0), ("Missing", 20.0))
        assert chosen_id(chooser.choose(behavior.BehaviorContext(0.0), behaviors)) == "Mid"

    def test_scoring_ties(self, monkeypatch: pytest.MonkeyPatch) -> None:
        behaviors = make_behaviors(FakeClient(), {"A": {}, "B": {}, "C": {}})
        chooser = scoring(("A", 1.0), ("B", 1.0), ("C", 0.5))
        choice = Mock(side_effect=pick_last)
        monkeypatch.setattr(random, "choice", choice)
        assert chosen_id(chooser.choose(behavior.BehaviorContext(0.0), behaviors)) == "B"
        choice.assert_called_once_with([0, 1])

    def test_repetition_penalty_depends_on_time_since_last_run(self) -> None:
        behaviors = make_behaviors(FakeClient(), {"Bored": {}, "Idle": {}})
        # Cozmo's NothingToDo_BoredAnim: half the score right after running, the full score after 9 s.
        chooser = scoring(("Bored", 1.0, [(0.0, 0.5), (9.0, 1.0)]), ("Idle", 0.8))
        assert chosen_id(chooser.choose(behavior.BehaviorContext(0.0), behaviors)) == "Bored"
        chooser.record_run("Bored", 0.0)
        assert chooser.get_score(0, 0.0) == pytest.approx(0.5)
        assert chosen_id(chooser.choose(behavior.BehaviorContext(4.5), behaviors)) == "Idle"
        assert chooser.get_score(0, 4.5) == pytest.approx(0.75)
        assert chosen_id(chooser.choose(behavior.BehaviorContext(9.0), behaviors)) == "Bored"

    def test_zero_score_is_not_chosen(self) -> None:
        behaviors = make_behaviors(FakeClient(), {"Pounce": {}})
        chooser = scoring(("Pounce", 3.1, [(0.0, 0.0), (10.0, 0.0), (60.0, 1.0)]))
        chooser.record_run("Pounce", 0.0)
        assert chosen_id(chooser.choose(behavior.BehaviorContext(5.0), behaviors)) is None
        assert chosen_id(chooser.choose(behavior.BehaviorContext(35.0), behaviors)) == "Pounce"

    def test_strict_priority(self) -> None:
        behaviors = make_behaviors(FakeClient(), {"First": {"class": behavior.Behavior}, "Second": {}, "Third": {}})
        chooser = activity.BehaviorChooser("StrictPriority", ["First", "Second", "Third"])
        assert chosen_id(chooser.choose(behavior.BehaviorContext(0.0), behaviors)) == "Second"


class TestAddedBehaviors:

    def test_behavior_id_defaults_to_class_name(self) -> None:
        assert FakeBehavior(FakeClient()).get_id() == "FakeBehavior"  # type: ignore[arg-type]

    @pytest.mark.parametrize("choice_type", ["Scoring", "StrictPriority"])
    def test_added_behavior_cooldown(self, choice_type: str) -> None:
        cli = FakeClient()
        high = FakeBehavior(cli, {"behaviorID": "High"})  # type: ignore[arg-type]
        low = FakeBehavior(cli, {"behaviorID": "Low"})  # type: ignore[arg-type]
        chooser = activity.BehaviorChooser(choice_type)
        chooser.add(high, score=2.0, cooldown=10.0)
        chooser.add(low)
        act = activity.BehaviorsActivity("Test", chooser)
        assert act.is_ready(0.0)
        assert act.choose_behavior(behavior.BehaviorContext(0.0)) is high
        assert act.choose_behavior(behavior.BehaviorContext(9.9)) is low
        assert act.choose_behavior(behavior.BehaviorContext(10.1)) is high

    def test_strict_priority(self) -> None:
        cli = FakeClient()
        first = behavior.Behavior(cli, {"behaviorID": "First"})  # type: ignore[arg-type]
        second = FakeBehavior(cli, {"behaviorID": "Second"})  # type: ignore[arg-type]
        chooser = activity.BehaviorChooser("StrictPriority")
        chooser.add(first)
        chooser.add(second)
        assert chooser.choose(behavior.BehaviorContext(0.0)) is second

    def test_added_behaviors_come_before_given_ones(self) -> None:
        cli = FakeClient()
        added = FakeBehavior(cli, {"behaviorID": "Same"})  # type: ignore[arg-type]
        given = make_behaviors(cli, {"Same": {}})
        chooser = activity.BehaviorChooser("StrictPriority")
        chooser.add(added)
        assert chooser.choose(behavior.BehaviorContext(0.0), given) is added


class TestFreeplay:

    def setup_method(self) -> None:
        self.behaviors = make_behaviors(FakeClient(), {"HikeAnim": {}, "IdleAnim": {}})
        self.activities: dict[str, activity.Activity] = {
            "Hiking": behaviors_activity(
                "Hiking", single("HikeAnim"),
                activityShouldEndDurationSecs=60.0, cooldownBaseSecs=15.0),
            "NothingToDo": behaviors_activity(
                "NothingToDo", single("IdleAnim"),
                activityShouldEndDurationSecs=1.0),
            "PutDownDispatch": behaviors_activity(
                "PutDownDispatch", single("IdleAnim"),
                requiredRecentOnTreadsEventSecs=5.0),
            "Socialize": activity.Activity("Socialize", "Socialize", "Simple"),
        }
        self.freeplay = freeplay(("Socialize", 11), ("NothingToDo", 17), ("Hiking", 16), ("PutDownDispatch", 10),
                                 ("Missing", 1))

    def choose(self, now: float) -> tuple[str | None, str | None]:
        behavior_id = chosen_id(self.freeplay.choose_sub_behavior(self.activities, self.behaviors, now))
        current = self.freeplay.current
        return (current.id if current else None), behavior_id

    def test_priority_duration_and_cooldown(self) -> None:
        # Unimplemented activities and strategies are skipped, and priorities are in order.
        assert self.choose(0.0) == ("Hiking", "HikeAnim")
        assert self.choose(59.0) == ("Hiking", "HikeAnim")
        # Hiking should end after 60 s and cools down for 15 s.
        assert self.choose(60.0) == ("NothingToDo", "IdleAnim")
        assert self.choose(60.5) == ("NothingToDo", "IdleAnim")
        assert self.choose(70.0) == ("NothingToDo", "IdleAnim")
        assert self.choose(75.0) == ("Hiking", "HikeAnim")

    def test_activity_without_runnable_behaviors_ends(self) -> None:
        assert self.choose(0.0) == ("Hiking", "HikeAnim")
        self.behaviors["HikeAnim"] = behavior.Behavior(FakeClient(), {"behaviorID": "HikeAnim"})  # type: ignore[arg-type]
        assert self.choose(1.0) == ("NothingToDo", "IdleAnim")
        assert self.activities["Hiking"].cooldown_end_time == 16.0

    def test_nothing_to_run(self) -> None:
        self.behaviors.clear()
        assert self.choose(0.0) == (None, None)

    def test_activities_never_end_by_default(self) -> None:
        act = activity.Activity("Test", "BehaviorsOnly", "Simple")
        act.start(0.0)
        assert not act.should_end(1e9)
        assert act.cooldown_end_time == -math.inf


@pytest.mark.skipif(not ACTIVITY_DIR.exists(), reason="Cozmo resources not available")
def test_freeplay_with_cozmo_resources() -> None:
    """ Without vision, Cozmo drives off its charger, hikes and plays idle animations. """
    resource_dir = str(util.get_cozmo_asset_dir())
    activities = activity.load_activities(resource_dir)
    cli = FakeClient()
    behaviors = behavior.load_behaviors(resource_dir, cli)  # type: ignore[arg-type]
    fp = activities["Freeplay"]
    assert isinstance(fp, activity.FreeplayActivity)
    cli.robot_on_charger = True
    assert chosen_id(fp.choose_sub_behavior(activities, behaviors, 0.0)) == "DriveOffCharger"
    cli.robot_on_charger = False
    # Right after driving off the charger, hiking starts with a first look animation.
    assert chosen_id(fp.choose_sub_behavior(activities, behaviors, 10.0, drive_off_charger_time=9.5)) in (
        "Hiking_FirstLookIntro", "Hiking_FirstLookWakeUp")
    assert current_id(fp) == "Hiking"
    assert chosen_id(fp.choose_sub_behavior(
        activities, behaviors, 15.0, drive_off_charger_time=9.5)) == "Hiking_PounceOnMotion"
    # Pouncing again waits at least 10 s, so hiking ends and Cozmo plays idle animations.
    assert chosen_id(fp.choose_sub_behavior(activities, behaviors, 20.0, drive_off_charger_time=9.5)) in (
        "NothingToDo_Idle", "NothingToDo_BoredAnim")
    assert current_id(fp) == "NothingToDo"
    # The brain chooses through the same interface as for any activity.
    assert chosen_id(fp.choose_behavior(behavior.BehaviorContext(30.0), behaviors)) in (
        "NothingToDo_Idle", "NothingToDo_BoredAnim")


SINGING = {
    "activityID": "Singing",
    "activityType": "BehaviorsOnly",
    "behaviorChooser": {"type": "Scoring", "behaviors": [{"behaviorID": "Singing_YellowRose"}]},
    "activityStrategy": {
        "type": "NeedBasedCooldown",
        "featureGate": "Singing",
        "activityShouldEndDurationSecs": 5.0,
        "cooldownBaseSecs": 600.0,
        "cooldownRandomnessSecs": 600.0,
        "startInCooldown": True,
        "needId": "Play",
        "needCooldownGraph": {"nodes": [{"x": 0.0, "y": 1500.0}, {"x": 1.0, "y": 600.0}]},
        "needCooldownRandomnessGraph": {"nodes": [{"x": 0.0, "y": 900.0}, {"x": 1.0, "y": 900.0}]},
    },
}


def test_need_based_cooldown_starts_in_cooldown() -> None:
    act = activity.from_dict(SINGING)
    assert isinstance(act, activity.NeedBasedCooldownActivity)
    act.rng = Mock(uniform=Mock(return_value=100.0))
    # Without needs, the Play need is taken to be full.
    assert not act.is_ready(1000.0)
    assert act.cooldown_end_time == 1000.0 + 600.0 + 100.0
    assert act.rng.uniform.call_args.args == (0.0, 900.0)
    assert act.is_ready(1700.0)


def test_need_based_cooldown_follows_the_need() -> None:
    act = activity.from_dict(SINGING)
    assert isinstance(act, activity.NeedBasedCooldownActivity)
    act.rng = Mock(uniform=Mock(return_value=0.0))
    act.needs = needs.Needs()
    act.needs.set_level("Play", 0.5)
    act.end(0.0)
    # Halfway between 1500 s at an empty need and 600 s at a full one.
    assert act.cooldown_end_time == pytest.approx(1050.0)
    act.needs.set_level("Play", 0.0)
    act.end(0.0)
    assert act.cooldown_end_time == pytest.approx(1500.0)
