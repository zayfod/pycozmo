from pycozmo.behavior import BehaviorPlayAnim, BehaviorPlayArbitraryAnim

from tests.behavior.fakes import FakeClient


def test_plays_triggers_in_sequence() -> None:
    cli = FakeClient()
    behavior = BehaviorPlayAnim(cli, {  # type: ignore[arg-type]
        "behaviorID": "NothingToDo_BoredAnim",
        "animTriggers": ["NothingToDoBoredIntro", "NothingToDoBoredEvent", "NothingToDoBoredOutro"],
    })
    cli.behavior = behavior
    behavior.activate()
    assert cli.anims == ["NothingToDoBoredIntro", "NothingToDoBoredEvent", "NothingToDoBoredOutro"]
    assert cli.conn.done.is_set()


def test_without_triggers_completes() -> None:
    cli = FakeClient()
    behavior = BehaviorPlayArbitraryAnim(cli, {"behaviorID": "PlayArbitraryAnim"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    assert cli.anims == []
    assert cli.conn.done.is_set()
