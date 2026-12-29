import pytest

from pycozmo import anim
from pycozmo import anim_encoder
from pycozmo import util
from pycozmo.behavior import BehaviorPlayAnim, BehaviorPlayArbitraryAnim, ThreadedBehavior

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


ANIM_DIR = util.get_cozmo_anim_dir()


@pytest.mark.skipif(not ANIM_DIR.exists(), reason="Cozmo resources not available")
def test_anim_timeout_covers_cozmo_animations() -> None:
    # E.g. NothingToDoBoredEvent plays anim_bored_event_04, which is 12 s long.
    groups = anim.load_animation_groups(str(util.get_cozmo_asset_dir()))
    names = {member.name for group in groups.values() for member in group.members}
    metadata = anim_encoder.get_clip_metadata(str(ANIM_DIR))
    longest_ms = 0
    for fspec in {metadata[name].fspec for name in names if name in metadata}:
        for clip in anim_encoder.AnimClips.from_fb_file(fspec).clips:
            if clip.name in names:
                longest_ms = max([longest_ms] + [getattr(kf, "trigger_time_ms", 0) + getattr(kf, "duration_ms", 0)
                                                 for kf in clip.keyframes])
    assert longest_ms > 10000
    # Starting an animation on the robot takes up to about 1 s more.
    assert longest_ms / 1000.0 + 1.0 < ThreadedBehavior.ANIM_TIMEOUT
