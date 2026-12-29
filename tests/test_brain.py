from queue import Queue
from threading import Lock, Thread
import time
from unittest.mock import Mock

import pytest

from pycozmo import activity
from pycozmo import brain as brain_module
from pycozmo import Client
from pycozmo import event
from pycozmo import handling
from pycozmo import motion_detector
from pycozmo import needs
from pycozmo import robot
from pycozmo import util
from pycozmo.behavior import Behavior, BehaviorDriveOffCharger, BehaviorReactToOnCharger
from pycozmo.brain import Brain

from tests.behavior.fakes import FakeClient


@pytest.mark.parametrize("trigger,activated", [("Hiccup", []), ("RobotPickedUp", ["ReactToPickup"])])
def test_brain_skips_disabled_reaction_triggers(
        trigger: str, activated: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    brain = Brain.__new__(Brain)
    brain.behavior = BehaviorReactToOnCharger(FakeClient(), {"behaviorID": "ReactToOnCharger"})  # type: ignore[arg-type]
    brain.reactions = {
        "Hiccup": Behavior(FakeClient(), {"behaviorID": "Hiccup"}),  # type: ignore[arg-type]
        "RobotPickedUp": Behavior(FakeClient(), {"behaviorID": "ReactToPickup"}),  # type: ignore[arg-type]
    }
    calls: list[Behavior] = []
    monkeypatch.setattr(brain, "activate_behavior", calls.append)
    brain.process_reaction(trigger)
    assert [b.get_id() for b in calls] == activated


@pytest.mark.parametrize("start", [True, False])
def test_stopping_brain_deactivates_active_behavior(cli: Client, monkeypatch: pytest.MonkeyPatch, start: bool) -> None:
    monkeypatch.setattr(cli.conn, "send", Mock())
    brain = Brain(cli, activity=activity.Activity("Idle"))
    active = Mock(spec=Behavior)
    brain.activate_behavior(active)

    if start:
        brain.start()
    brain.stop()

    active.deactivate.assert_called_once_with()
    assert active not in cli.dispatch_children
    assert brain.behavior is None


def test_stopped_brain_ignores_peripheral_motion(cli: Client, monkeypatch: pytest.MonkeyPatch) -> None:
    send = Mock()
    monkeypatch.setattr(cli.conn, "send", send)
    brain = Brain(cli, activity=activity.Activity("Idle"))
    brain.last_turn_time = float("-inf")
    observer = Mock()
    handler = cli.add_handler(event.EvtPeripheralMotion, observer)

    brain.start()
    brain.stop()

    send.reset_mock()
    motion = motion_detector.PeripheralMotion("left", (30.0, 120.0))
    cli.dispatch(event.EvtPeripheralMotion, cli, motion)
    brain.on_peripheral_motion(cli, motion)
    send.assert_not_called()
    observer.assert_called_once_with(cli, motion)
    assert cli.dispatch_handlers[event.EvtPeripheralMotion] == [handler]


def test_brain_thread_runs_heartbeat_and_reactions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(brain_module, "HEARTBEAT_INTERVAL", 0.01)
    monkeypatch.setattr(brain_module, "HICCUP_INTERVAL", 0.05)
    brain = Brain.__new__(Brain)
    brain.cli = Mock()
    brain.stop_flag = False
    brain._peripheral_turn_lock = Lock()
    brain.behavior = None
    brain._event_handlers = {}
    brain.reaction_queue = Queue()
    emotion_type = Mock()
    # A failure must not end the thread.
    emotion_type.update.side_effect = [RuntimeError("Test error.")] + [None] * 100000
    brain.emotion_types = {"Happy": emotion_type}
    brain.emotion_events = {}
    brain.needs = needs.Needs()
    brain.activity = Mock()
    reactions: list[str] = []
    monkeypatch.setattr(brain, "process_reaction", reactions.append)
    freeplay_updates = Mock()
    monkeypatch.setattr(brain, "update_activity", freeplay_updates)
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
    assert freeplay_updates.call_count > 1


def make_freeplay_brain(behavior_id: str | None) -> tuple[Brain, Mock, list[str]]:
    brain = Brain.__new__(Brain)
    brain.cli = FakeClient()  # type: ignore[assignment]
    brain.behavior = None
    brain.activities = {}
    brain.behaviors = {}
    brain.drive_off_charger_time = 5.0
    brain.placed_on_charger = False
    brain.robot_states = 2
    freeplay = Mock(start_time=1.0)
    freeplay.choose_behavior.return_value = Mock(get_id=Mock(return_value=behavior_id))
    brain.activity = freeplay
    activated: list[str] = []
    setattr(brain, "activate_behavior", lambda b: activated.append(b.get_id()))
    return brain, freeplay, activated


def test_freeplay_starts_the_chosen_behavior() -> None:
    brain, freeplay, activated = make_freeplay_brain("NothingToDo_Idle")
    brain.update_activity()
    assert activated == ["NothingToDo_Idle"]
    context = freeplay.choose_behavior.call_args.args[0]
    assert (context.activity_start_time, context.drive_off_charger_time) == (1.0, 5.0)


@pytest.mark.parametrize("states,busy,picked_up,on_charger,placed,runs", [
    (2, False, False, False, False, True),
    # Freeplay waits for the first robot state, to know e.g. whether the robot is on its charger.
    (0, False, False, False, False, False),
    (2, True, False, False, False, False),
    (2, False, True, False, False, False),
    # Starting on the charger drives off it; being put on it pauses freeplay.
    (2, False, False, True, False, True),
    (2, False, False, True, True, False),
])
def test_freeplay_pauses(states: int, busy: bool, picked_up: bool, on_charger: bool, placed: bool, runs: bool) -> None:
    brain, freeplay, activated = make_freeplay_brain("DriveOffCharger")
    brain.robot_states = states
    if busy:
        brain.behavior = BehaviorReactToOnCharger(FakeClient(), {"behaviorID": "ReactToOnCharger"})  # type: ignore[arg-type]
    brain.cli.robot_picked_up = picked_up
    brain.cli.robot_on_charger = on_charger
    brain.placed_on_charger = placed
    brain.update_activity()
    assert freeplay.choose_behavior.called is runs
    assert activated == (["DriveOffCharger"] if runs else [])


def test_behavior_done_wakes_freeplay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "monotonic", Mock(return_value=42.0))
    cli = Mock()
    brain = Brain.__new__(Brain)
    brain.cli = cli
    brain.reaction_queue = Queue()
    brain.drive_off_charger_time = 0.0
    brain.behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "DriveOffCharger"})
    brain.on_behavior_done(cli, brain.behavior)
    # The reaction thread deactivates the behavior.
    assert brain.behavior is not None
    complete = brain.reaction_queue.get_nowait()
    assert callable(complete)
    complete()
    assert brain.drive_off_charger_time == 42.0
    assert brain.behavior is None


def test_completion_of_replaced_behavior_is_ignored() -> None:
    cli = Mock()
    brain = Brain.__new__(Brain)
    brain.cli = cli
    replaced = Behavior(cli, {"behaviorID": "Replaced"})
    active = Behavior(cli, {"behaviorID": "Active"})
    brain.behavior = active
    brain.complete_behavior(replaced)
    assert brain.behavior is active
    cli.deactivate_behavior.assert_not_called()


def test_client_detaches_behavior_after_failed_activation(monkeypatch: pytest.MonkeyPatch, cli: Client) -> None:
    behavior = Behavior(cli, {"behaviorID": "TestBehavior"})
    observer = event.Dispatcher()
    cli.add_child_dispatcher(observer)
    handler = Mock()
    behavior.add_handler(event.EvtRobotStateUpdated, handler)
    monkeypatch.setattr(behavior, "activate", Mock(side_effect=ValueError("Missing animation")))

    with pytest.raises(ValueError, match="Missing animation"):
        cli.activate_behavior(behavior)
    cli.dispatch(event.EvtRobotStateUpdated, cli)

    handler.assert_not_called()
    assert cli.dispatch_children == [observer]


def test_brain_can_retry_after_failed_activation(monkeypatch: pytest.MonkeyPatch, cli: Client) -> None:
    brain = Brain.__new__(Brain)
    brain.cli = cli
    brain.behavior = None
    behavior = Behavior(cli, {"behaviorID": "TestBehavior"})
    monkeypatch.setattr(behavior, "activate", Mock(side_effect=[ValueError("Missing animation"), None]))

    with pytest.raises(ValueError, match="Missing animation"):
        brain.activate_behavior(behavior)
    assert brain.can_move()
    brain.activate_behavior(behavior)
    assert not brain.can_move()
    assert cli.dispatch_children == [behavior]


@pytest.mark.parametrize("states,placed,reactions", [(1, False, []), (2, True, ["PlacedOnCharger"])])
def test_starting_on_charger_is_not_placing_on_it(states: int, placed: bool, reactions: list[str]) -> None:
    brain = Brain.__new__(Brain)
    brain.placed_on_charger = False
    brain.robot_states = states
    posted: list[str] = []
    setattr(brain, "post_reaction", posted.append)
    brain.on_robot_on_charger_change(Mock(), True)
    assert brain.placed_on_charger is placed
    assert posted == reactions


class FakeTime:

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now


def make_handling_brain(monkeypatch: pytest.MonkeyPatch) -> tuple[Brain, FakeClient, FakeTime, list[str]]:
    clock = FakeTime()
    monkeypatch.setattr(brain_module, "time", clock)
    brain = Brain.__new__(Brain)
    cli = FakeClient()
    brain.cli = cli  # type: ignore[assignment]
    brain.robot_states = 0
    brain.shake_detector = handling.ShakeDetector()
    brain.orientation_filter = handling.OrientationFilter()
    posted: list[str] = []
    setattr(brain, "post_reaction", posted.append)
    return brain, cli, clock, posted


def send_states(brain: Brain, cli: FakeClient, clock: FakeTime, seconds: float) -> None:
    for _ in range(int(seconds * 30)):
        clock.now += 1.0 / 30.0
        brain.on_robot_state_updated(cli)  # type: ignore[arg-type]


@pytest.mark.parametrize("orientation,trigger", [
    (robot.RobotOrientation.ON_BACK, "RobotOnBack"),
    (robot.RobotOrientation.ON_FACE, "RobotOnFace"),
    (robot.RobotOrientation.ON_LEFT_SIDE, "RobotOnSide"),
    (robot.RobotOrientation.ON_RIGHT_SIDE, "RobotOnSide"),
])
def test_brain_posts_orientation_reactions(
        orientation: robot.RobotOrientation, trigger: str, monkeypatch: pytest.MonkeyPatch) -> None:
    brain, cli, clock, posted = make_handling_brain(monkeypatch)
    send_states(brain, cli, clock, 1.0)
    cli.robot_orientation = orientation
    send_states(brain, cli, clock, 0.3)
    assert posted == []
    send_states(brain, cli, clock, 1.0)
    cli.robot_orientation = robot.RobotOrientation.ON_THREADS
    send_states(brain, cli, clock, 1.0)
    assert posted == [trigger, "ReturnedToTreads"]


@pytest.mark.parametrize("picked_up,posted_triggers", [(True, ["RobotShaken"]), (False, [])])
def test_brain_posts_robot_shaken(picked_up: bool, posted_triggers: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    brain, cli, clock, posted = make_handling_brain(monkeypatch)
    cli.robot_picked_up = picked_up
    cli.accel = util.Vector3(0.0, 0.0, robot.GRAVITY + 10000.0)
    # Orientation readings while shaken are ignored.
    cli.robot_orientation = robot.RobotOrientation.ON_RIGHT_SIDE
    send_states(brain, cli, clock, 2.0)
    assert posted == posted_triggers
    assert brain.shake_detector.shaken


def test_brain_posts_robot_shaken_once_picked_up(monkeypatch: pytest.MonkeyPatch) -> None:
    brain, cli, clock, posted = make_handling_brain(monkeypatch)
    cli.accel = util.Vector3(0.0, 0.0, robot.GRAVITY + 10000.0)
    send_states(brain, cli, clock, 0.5)
    assert posted == []
    # The robot reports that it is picked up after shaking starts.
    cli.robot_picked_up = True
    send_states(brain, cli, clock, 1.0)
    assert posted == ["RobotShaken"]


class Wave(Behavior):

    def activate(self) -> None:
        pass


def test_brain_with_own_activity_and_reactions(monkeypatch: pytest.MonkeyPatch) -> None:
    # Cozmo's resources are not needed.
    monkeypatch.setattr(util, "check_assets", Mock(side_effect=AssertionError("Resources loaded.")))
    cli = Mock(robot_picked_up=False, robot_on_charger=False)
    wave = Wave(cli)
    surprise = Wave(cli, {"behaviorID": "Surprise"})
    chooser = activity.BehaviorChooser("Scoring")
    chooser.add(wave)
    act = activity.BehaviorsActivity("Waving", chooser)
    brain = Brain(cli, activity=act, reactions={"RobotPickedUp": surprise})
    brain.robot_states = 1
    brain.update_activity()
    assert brain.behavior is wave
    brain.process_reaction("RobotPickedUp")
    assert brain.behavior is surprise
    # Triggers without a reaction are ignored.
    brain.process_reaction("RobotFalling")
    assert brain.behavior is surprise


def test_brain_updates_needs(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = Mock(return_value=0.0)
    monkeypatch.setattr(time, "monotonic", clock)
    brain = Brain(Mock(), activity=activity.BehaviorsActivity("Idle", None))
    brain.needs.decay = True
    brain.needs.config.decay_rates = {"Play": [(0.0, 0.5)]}
    brain.needs.set_level("Play", 0.9)
    brain.heartbeat()
    clock.return_value = 60.0
    brain.heartbeat()
    assert brain.needs.get_level("Play") == pytest.approx(0.4)
