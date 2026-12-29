import pytest

from pycozmo import anim
from pycozmo import behavior
from pycozmo import util
from pycozmo.behavior import BehaviorReactToRobotOnBack, BehaviorReactToRobotOnFace, BehaviorReactToRobotOnSide, \
    BehaviorReactToReturnedToTreads, BehaviorReactToRobotShaken

from tests.behavior.fakes import FakeClient
from tests.behavior.orientation import run, speed_up


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    speed_up(monkeypatch)


def test_already_on_treads() -> None:
    for behavior_class in (BehaviorReactToRobotOnBack, BehaviorReactToRobotOnFace, BehaviorReactToRobotOnSide,
                           BehaviorReactToReturnedToTreads):
        assert run(behavior_class, FakeClient()) == []


ASSET_DIR = util.get_cozmo_asset_dir() / "cozmo_resources"


@pytest.mark.skipif(not ASSET_DIR.exists(), reason="Cozmo resources not available")
def test_cozmo_resources() -> None:
    resource_dir = str(util.get_cozmo_asset_dir())
    behaviors = behavior.load_behaviors(resource_dir, FakeClient())  # type: ignore[arg-type]
    for behavior_id, behavior_class in [
            ("ReactToRobotOnBack", BehaviorReactToRobotOnBack),
            ("ReactToRobotOnFace", BehaviorReactToRobotOnFace),
            ("ReactToRobotOnSide", BehaviorReactToRobotOnSide),
            ("ReactToReturnedToTreads", BehaviorReactToReturnedToTreads),
            ("ReactToRobotShaken", BehaviorReactToRobotShaken)]:
        assert isinstance(behaviors[behavior_id], behavior_class)
    reactions = behavior.load_reaction_trigger_behavior_map(resource_dir)
    for trigger in ("RobotOnBack", "RobotOnFace", "RobotOnSide", "ReturnedToTreads", "RobotShaken"):
        assert reactions[trigger].behavior_id in behaviors
    groups = anim.load_animation_groups(resource_dir)
    for trigger in ("FlipDownFromBack", "FacePlantRoll", "FacePlantRollArmUp", "FailedToRightFromFace",
                    "ReactToOnLeftSide", "ReactToOnRightSide", "WaitOnSideLoop", "DizzyShakeLoop", "DizzyShakeStop",
                    "DizzyReactionSoft", "DizzyReactionMedium", "DizzyReactionHard", "DizzyStillPickedUp"):
        assert trigger in groups
