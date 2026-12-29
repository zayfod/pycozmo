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
    assert cli.conn.done.wait(5.0)
    assert cli.anims == ["NothingToDoBoredIntro", "NothingToDoBoredEvent", "NothingToDoBoredOutro"]


def test_without_triggers_completes() -> None:
    cli = FakeClient()
    behavior = BehaviorPlayArbitraryAnim(cli, {"behaviorID": "PlayArbitraryAnim"})  # type: ignore[arg-type]
    cli.behavior = behavior
    behavior.activate()
    assert cli.conn.done.wait(5.0)
    assert cli.anims == []


class MissingGroupClient(FakeClient):
    """ Has no NothingToDoBoredEvent animation group. """

    def play_anim_group(self, name: str) -> bool:
        if name == "NothingToDoBoredEvent":
            return False
        return super().play_anim_group(name)


def test_skips_missing_animation_groups() -> None:
    cli = MissingGroupClient()
    behavior = BehaviorPlayAnim(cli, {  # type: ignore[arg-type]
        "behaviorID": "NothingToDo_BoredAnim",
        "animTriggers": ["NothingToDoBoredIntro", "NothingToDoBoredEvent", "NothingToDoBoredOutro"],
    })
    cli.behavior = behavior
    behavior.activate()
    # Much sooner than the animation timeout.
    assert cli.conn.done.wait(2.0)
    assert cli.anims == ["NothingToDoBoredIntro", "NothingToDoBoredOutro"]
