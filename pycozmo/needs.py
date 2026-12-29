"""

Needs: Cozmo's repair, energy and play levels.

In the Cozmo app, needs drop over time and are restored by repairing, feeding and playing with Cozmo. Activities and
behaviors use them, e.g. Cozmo sings less often when it wants to play, and acts tired when its energy is low.

PyCozmo keeps the needs full by default: the app's ways of restoring them are not available. Programs can set them,
apply needs actions, e.g. "Feed", and turn decay on.

"""

import os
import random
from typing import Any, Self

from .json_loader import load_json_file


__all__ = [
    "NEEDS",
    "BRACKETS",

    "NeedsConfig",
    "Needs",

    "load_needs_config",
]


#: Need names.
NEEDS = ("Repair", "Energy", "Play")
#: Need brackets, from the highest to the lowest.
BRACKETS = ("Full", "Normal", "Warning", "Critical")


class NeedsConfig:
    """ Needs configuration: level range, brackets, decay rates and needs actions. """

    def __init__(self,
                 min_level: float = 0.0,
                 max_level: float = 1.0,
                 initial_levels: dict[str, float] | None = None,
                 brackets: dict[str, list[tuple[str, float]]] | None = None,
                 decay_rates: dict[str, list[tuple[float, float]]] | None = None,
                 full_decay_cooldowns: dict[str, float] | None = None,
                 actions: dict[str, dict[str, tuple[float, float]]] | None = None) -> None:
        self.min_level = float(min_level)
        self.max_level = float(max_level)
        #: Initial level by need.
        self.initial_levels = initial_levels or {need: self.max_level for need in NEEDS}
        #: Brackets by need: bracket names and their lowest levels, from the highest bracket to the lowest.
        self.brackets = brackets or {need: [("Full", 0.99), ("Normal", 0.6), ("Warning", 0.25), ("Critical", 0.0)]
                                     for need in NEEDS}
        #: Decay rates by need: lowest levels and decay per minute at or above them, from the highest level down.
        self.decay_rates = decay_rates or {}
        #: Seconds without decay after a need was filled, by need.
        self.full_decay_cooldowns = full_decay_cooldowns or {}
        #: Needs actions by ID: level changes and their random range, by need.
        self.actions = actions or {}

    @classmethod
    def from_json(cls, main: dict[str, Any], decay: dict[str, Any] | None = None,
                  actions: dict[str, Any] | None = None) -> Self:
        """ Create from Cozmo's needs configuration files: the main, decay and action configurations. """
        rates = (decay or {}).get("DecayRates", {})
        return cls(
            min_level=main["MinimumNeedLevel"],
            max_level=main["MaximumNeedLevel"],
            initial_levels={need: float(main["InitialNeedLevel" + need]) for need in NEEDS},
            brackets={need: [(bracket, float(main["BracketLevel" + need + bracket])) for bracket in BRACKETS]
                      for need in NEEDS},
            decay_rates={need: [(float(rate["Threshold"]), float(rate["DecayPerMinute"]))
                                for rate in rates.get("ConnectedDecayRates" + need, [])]
                         for need in NEEDS},
            full_decay_cooldowns={need: float(main.get("FullnessDecayCooldown" + need, 0.0)) for need in NEEDS},
            actions={action["actionId"]: {need: (float(action[need.lower() + "Delta"]),
                                                 float(action[need.lower() + "Range"])) for need in NEEDS}
                     for action in (actions or {}).get("actionDeltas", [])})


class Needs:
    """
    Need levels. Decay is off by default. With decay on, update() lowers the levels over time, at the rates of the
    configuration, except for a while after a need was filled.
    """

    def __init__(self, config: NeedsConfig | None = None) -> None:
        self.config = config or NeedsConfig()
        self.levels = dict(self.config.initial_levels)
        #: Whether the needs drop over time.
        self.decay = False
        self.last_update_time: float | None = None
        # Time each need was last filled.
        self.full_times: dict[str, float] = {}

    def get_level(self, need: str) -> float:
        """ Return the level of a need. """
        return self.levels[need]

    def set_level(self, need: str, level: float, now: float | None = None) -> None:
        """ Set the level of a need, within the configured range. """
        if need not in self.levels:
            raise ValueError("Unknown need '{}'.".format(need))
        self.levels[need] = min(max(float(level), self.config.min_level), self.config.max_level)
        if self.levels[need] >= self.config.max_level and now is not None:
            self.full_times[need] = now

    def get_bracket(self, need: str) -> str:
        """ Return the bracket of a need, e.g. "Full" or "Critical". """
        level = self.levels[need]
        brackets = self.config.brackets[need]
        for bracket, lowest in brackets:
            if level >= lowest:
                return bracket
        return brackets[-1][0]

    def apply_action(self, action_id: str, now: float | None = None) -> None:
        """ Change the levels by a needs action from the configuration, e.g. "Feed". """
        action = self.config.actions.get(action_id)
        if action is None:
            raise ValueError("Unknown needs action '{}'.".format(action_id))
        for need, (delta, spread) in action.items():
            if delta or spread:
                self.set_level(need, self.levels[need] + delta + random.uniform(-spread, spread), now)

    def update(self, now: float) -> None:
        """ Lower the levels by the time since the last update, if decay is on. """
        last_update_time, self.last_update_time = self.last_update_time, now
        if last_update_time is None:
            # Needs that start full do not decay for a while either.
            for need, level in self.levels.items():
                if level >= self.config.max_level:
                    self.full_times.setdefault(need, now)
            return
        if not self.decay:
            return
        for need, rates in self.config.decay_rates.items():
            decay_start = last_update_time
            full_time = self.full_times.get(need)
            if full_time is not None:
                decay_start = max(decay_start, full_time + self.config.full_decay_cooldowns.get(need, 0.0))
            if now <= decay_start:
                continue
            minutes = (now - decay_start) / 60.0
            level = self.levels[need]
            for lowest, per_minute in rates:
                if level >= lowest:
                    self.levels[need] = max(level - per_minute * minutes, self.config.min_level)
                    break


def load_needs_config(resource_dir: str) -> NeedsConfig:
    """ Load the needs configuration from Cozmo's resources. """
    config_dir = os.path.join(resource_dir, "cozmo_resources", "config", "engine")
    return NeedsConfig.from_json(
        load_json_file(os.path.join(config_dir, "needs_config.json")),
        load_json_file(os.path.join(config_dir, "needs_decay_config.json")),
        load_json_file(os.path.join(config_dir, "needs_action_config.json")))
