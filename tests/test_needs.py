import pytest

from pycozmo import needs
from pycozmo import util


def make_config() -> needs.NeedsConfig:
    return needs.NeedsConfig(
        min_level=0.03,
        decay_rates={"Energy": [(0.6, 0.06), (0.3, 0.03)]},
        full_decay_cooldowns={"Energy": 60.0},
        actions={"Feed": {"Repair": (0.0, 0.0), "Energy": (0.3, 0.0), "Play": (0.0, 0.0)}})


def test_needs_start_full_without_decay() -> None:
    n = needs.Needs(make_config())
    n.update(0.0)
    n.update(3600.0)
    assert all(n.get_level(need) == 1.0 for need in needs.NEEDS)
    assert n.get_bracket("Energy") == "Full"


def test_set_level_is_limited_to_the_range() -> None:
    n = needs.Needs(make_config())
    n.set_level("Play", -1.0)
    assert n.get_level("Play") == 0.03
    assert n.get_bracket("Play") == "Critical"
    n.set_level("Play", 0.5)
    assert n.get_bracket("Play") == "Warning"
    with pytest.raises(ValueError):
        n.set_level("Hunger", 0.5)


def test_decay_rate_depends_on_the_level() -> None:
    n = needs.Needs(make_config())
    n.decay = True
    n.set_level("Energy", 0.9)
    n.update(0.0)
    n.update(60.0)
    assert n.get_level("Energy") == pytest.approx(0.84)
    n.set_level("Energy", 0.5)
    n.update(120.0)
    assert n.get_level("Energy") == pytest.approx(0.47)
    # Below the lowest decay level, the need stays.
    n.set_level("Energy", 0.2)
    n.update(180.0)
    assert n.get_level("Energy") == pytest.approx(0.2)


@pytest.mark.parametrize(("now", "expected"), [(60.0, 1.0), (120.0, 0.94)])
def test_filled_need_does_not_decay_during_cooldown(now: float, expected: float) -> None:
    n = needs.Needs(make_config())
    n.decay = True
    n.update(0.0)
    n.update(59.0)
    assert n.get_level("Energy") == 1.0
    n.update(now)
    assert n.get_level("Energy") == pytest.approx(expected)


def test_apply_action() -> None:
    n = needs.Needs(make_config())
    n.set_level("Energy", 0.5)
    n.apply_action("Feed")
    assert n.get_level("Energy") == pytest.approx(0.8)
    with pytest.raises(ValueError):
        n.apply_action("Dance")


@pytest.mark.skipif(not (util.get_cozmo_asset_dir() / "resources.txt").exists(), reason="Cozmo resources not available")
def test_cozmo_needs_config() -> None:
    config = needs.load_needs_config(str(util.get_cozmo_asset_dir()))
    assert set(config.initial_levels) == set(needs.NEEDS)
    for need in needs.NEEDS:
        lowest = [level for _, level in config.brackets[need]]
        assert lowest == sorted(lowest, reverse=True)
        thresholds = [level for level, _ in config.decay_rates[need]]
        assert thresholds == sorted(thresholds, reverse=True)
        assert all(0.0 < rate < 0.1 for _, rate in config.decay_rates[need])
    assert config.actions["Feed"]["Energy"][0] > 0.0
