"""

Activity representation and reading.

"""

from collections.abc import Mapping, Sequence
from typing import Any, Self
import math
import os
import random
import time

from . import behavior
from . import needs as needs_module
from .logger import logger
from .emotions import DecayGraph, Node
from .json_loader import get_json_files, load_json_file


__all__ = [
    "Activity",

    "load_activities",
]


class BehaviorChooser:
    """
    Chooses the behaviors of an activity by strict priority or scoring.

    Strict priority chooses the first runnable behavior. Scoring chooses the runnable behavior with the highest score,
    at random among equal scores. A behavior's score is its flat score, times its repetition penalty: a graph of the
    time since the behavior last ran, in seconds.

    Behaviors are given by ID, in the format of Cozmo's activity files, or added with add().
    """

    __slots__ = [
        "choice_type",
        "behaviors",
        "behavior_ids",
        "scores",
        "repetition_penalties",
        "last_run_times",
    ]

    def __init__(self,
                 choice_type: str,
                 behaviors: Sequence[dict[str, Any] | str] = ()) -> None:
        self.choice_type = str(choice_type)
        #: Behaviors added with add(), by ID.
        self.behaviors: dict[str, behavior.Behavior] = {}
        self.behavior_ids: list[str] = []
        self.scores: list[float] = []
        self.repetition_penalties: list[DecayGraph | None] = []
        for b in behaviors:
            if isinstance(b, str):
                b = {"behaviorID": b}
            scoring = b.get("scoring", {})
            self.behavior_ids.append(str(b["behaviorID"]))
            self.scores.append(float(scoring.get("flatScore", 0.0)))
            penalty = scoring.get("repetitionPenalty")
            self.repetition_penalties.append(
                DecayGraph([Node(x=n["x"], y=n["y"]) for n in penalty["nodes"]]) if penalty else None)
        self.last_run_times: dict[str, float] = {}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            choice_type=data['type'],
            behaviors=data.get('behaviors', [])
        )

    def add(self, b: behavior.Behavior, score: float = 1.0, cooldown: float = 0.0) -> None:
        """
        Add a behavior, after the ones already added. A cooldown, in seconds, keeps the behavior from being chosen
        again for that long after it runs.
        """
        behavior_id = b.get_id()
        self.behaviors[behavior_id] = b
        self.behavior_ids.append(behavior_id)
        self.scores.append(float(score))
        self.repetition_penalties.append(
            DecayGraph([Node(0.0, 0.0), Node(cooldown, 0.0), Node(cooldown + 0.001, 1.0)]) if cooldown > 0.0 else None)

    def get_score(self, index: int, now: float) -> float:
        """ Return the score of a behavior, given by index, with its repetition penalty. """
        return self.scores[index] * self._repetition_multiplier(index, now)

    def _repetition_multiplier(self, index: int, now: float) -> float:
        penalty = self.repetition_penalties[index]
        last_run_time = self.last_run_times.get(self.behavior_ids[index])
        if penalty is not None and last_run_time is not None:
            return penalty.evaluate(now - last_run_time)
        return 1.0

    def choose(self, context: behavior.BehaviorContext,
               behaviors: Mapping[str, behavior.Behavior] | None = None) -> behavior.Behavior | None:
        """
        Return the behavior to run, or None if none can run. Behaviors given by ID are looked up in behaviors.
        """
        candidates: dict[int, behavior.Behavior] = {}
        for i, behavior_id in enumerate(self.behavior_ids):
            b = self.behaviors.get(behavior_id) or (behaviors or {}).get(behavior_id)
            if b is not None and b.wants_to_run(context):
                candidates[i] = b
        if self.choice_type == 'StrictPriority':
            return next((b for i, b in candidates.items() if self._repetition_multiplier(i, context.now) > 0.0), None)
        if self.choice_type == 'Scoring':
            scores = {i: self.get_score(i, context.now) for i in candidates}
            scores = {i: score for i, score in scores.items() if score > 0.0}
            if not scores:
                return None
            best = max(scores.values())
            return candidates[random.choice([i for i, score in scores.items() if score == best])]
        return None

    def record_run(self, behavior_id: str, now: float) -> None:
        """ Record that a behavior started running, for its repetition penalty. """
        self.last_run_times[behavior_id] = now


class Objective:
    """ Activity objective. """

    __slots__ = [
        "objective",
        "behavior_id",
        "ignore_if_locked",
        "probability_to_require_objective",
        "random_completions_needed_min",
        "random_completions_needed_max",
    ]

    def __init__(self,
                 objective: str,
                 behavior_id: str,
                 ignore_if_locked: str,
                 probability_to_require_objective: float,
                 random_completions_needed_min: int | None = 0,
                 random_completions_needed_max: int | None = 0) -> None:
        self.objective = str(objective)
        self.behavior_id = str(behavior_id)
        self.ignore_if_locked = str(ignore_if_locked)
        self.probability_to_require_objective = float(probability_to_require_objective)
        self.random_completions_needed_min = \
            int(random_completions_needed_min) if random_completions_needed_min is not None else 0
        self.random_completions_needed_max = \
            int(random_completions_needed_max) if random_completions_needed_max is not None else 0

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(objective=data['objective'],
                   behavior_id=data['behaviorID'],
                   ignore_if_locked=data['ignoreIfLocked'],
                   probability_to_require_objective=data['probabilityToRequireObjective'],
                   random_completions_needed_min=data.get('randomCompletionsNeededMin', 0),
                   random_completions_needed_max=data.get('randomCompletionsNeededMax', 0))


class Activity:
    """
    Activity representation class.

    An activity runs for up to its "should end" duration, then cools down. Activities that are not implemented never
    want to run.
    """

    __slots__ = [
        "id",
        "type",
        "strategy",
        "should_end_duration",
        "cooldown",
        "start_time",
        "cooldown_end_time",
    ]

    def __init__(self,
                 activity_id: str,
                 activity_type: str = "BehaviorsOnly",
                 strategy: str = "Simple",
                 strategy_config: dict[str, Any] | None = None) -> None:

        self.id = str(activity_id)
        self.type = str(activity_type)
        self.strategy = str(strategy)
        strategy_config = strategy_config or {}
        #: Seconds to run before ending. Negative values never end.
        self.should_end_duration = float(strategy_config.get("activityShouldEndDurationSecs", -1.0))
        #: Seconds after ending before running again.
        self.cooldown = float(strategy_config.get("cooldownBaseSecs", 0.0))
        self.start_time = -math.inf
        self.cooldown_end_time = -math.inf

    def is_ready(self, now: float) -> bool:
        """ Return whether the activity is implemented and not cooling down. """
        return False

    def choose_behavior(self, context: behavior.BehaviorContext,
                        behaviors: Mapping[str, behavior.Behavior] | None = None) -> behavior.Behavior | None:
        """ Return the next behavior to run, or None if none can run. Behaviors given by ID are found in behaviors. """
        return None

    def start(self, now: float) -> None:
        """ Start running the activity. """
        self.start_time = now

    def should_end(self, now: float) -> bool:
        """ Return whether the activity has run for its "should end" duration. """
        return 0.0 <= self.should_end_duration <= now - self.start_time

    def end(self, now: float) -> None:
        """ Stop running the activity and start its cooldown. """
        self.cooldown_end_time = now + self.cooldown


class BehaviorsActivity(Activity):
    """ Activity that only runs behaviors. Only the "Simple" strategy, with no start conditions, is implemented. """

    __slots__ = [
        "behavior_chooser",
        "implemented",
    ]

    #: Strategy settings that are not implemented, e.g. starting only after the robot is put down.
    UNIMPLEMENTED_SETTINGS = frozenset({
        "requiredRecentOnTreadsEventSecs", "featureGate", "requiredMinStartMoodScore", "startInCooldown"})

    def __init__(self,
                 activity_id: str,
                 behavior_chooser: BehaviorChooser | None,
                 activity_type: str = "BehaviorsOnly",
                 strategy: str = "Simple",
                 strategy_config: dict[str, Any] | None = None) -> None:
        self.behavior_chooser = behavior_chooser
        super().__init__(activity_id, activity_type, strategy, strategy_config)
        strategy_config = strategy_config or {}
        self.implemented = self.strategy == "Simple" and not self.UNIMPLEMENTED_SETTINGS & strategy_config.keys()

    def is_ready(self, now: float) -> bool:
        """ Return whether the activity is implemented and not cooling down. """
        return self.implemented and self.behavior_chooser is not None and now >= self.cooldown_end_time

    def choose_behavior(self, context: behavior.BehaviorContext,
                        behaviors: Mapping[str, behavior.Behavior] | None = None) -> behavior.Behavior | None:
        """ Return the next behavior to run, or None if none can run. Behaviors given by ID are found in behaviors. """
        if self.behavior_chooser is None:
            return None
        b = self.behavior_chooser.choose(context, behaviors)
        if b is not None:
            self.behavior_chooser.record_run(b.get_id(), context.now)
        return b

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            activity_id=data['activityID'],
            behavior_chooser=BehaviorChooser.from_json(data['behaviorChooser'])
            if 'behaviorChooser' in data else None,
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


class NeedBasedCooldownActivity(BehaviorsActivity):
    """
    Activity that only runs behaviors, with a cooldown that depends on a need, e.g. Singing on the Play need.

    The cooldown is a value from a graph of the need's level plus a random value of up to a value from another graph.
    Without needs, the level is taken to be full.
    """

    __slots__ = [
        "need_id",
        "need_cooldown_graph",
        "need_cooldown_randomness_graph",
        "start_in_cooldown",
        "needs",
        "rng",
    ]

    #: Settings that are not implemented. Feature gates, such as Singing, are taken to be unlocked.
    UNIMPLEMENTED_SETTINGS = frozenset({"requiredRecentOnTreadsEventSecs", "requiredMinStartMoodScore"})

    def __init__(self,
                 activity_id: str,
                 behavior_chooser: BehaviorChooser | None,
                 activity_type: str = "BehaviorsOnly",
                 strategy: str = "NeedBasedCooldown",
                 strategy_config: dict[str, Any] | None = None) -> None:
        super().__init__(activity_id, behavior_chooser, activity_type, strategy, strategy_config)
        strategy_config = strategy_config or {}
        self.implemented = not self.UNIMPLEMENTED_SETTINGS & strategy_config.keys()
        self.need_id = str(strategy_config.get("needId", "Play"))
        self.need_cooldown_graph = self._graph(strategy_config.get("needCooldownGraph"), self.cooldown)
        randomness = float(strategy_config.get("cooldownRandomnessSecs", 0.0))
        self.need_cooldown_randomness_graph = self._graph(
            strategy_config.get("needCooldownRandomnessGraph"), randomness)
        self.start_in_cooldown = bool(strategy_config.get("startInCooldown", False))
        #: Needs that set the cooldown. The brain sets them.
        self.needs: needs_module.Needs | None = None
        self.rng = random.Random()

    @staticmethod
    def _graph(data: dict[str, Any] | None, default: float) -> DecayGraph:
        """ A graph from JSON data, or a flat one. """
        if not data:
            return DecayGraph([Node(0.0, default), Node(1.0, default)])
        return DecayGraph([Node(x=n["x"], y=n["y"]) for n in data["nodes"]])

    def get_cooldown(self) -> float:
        """ Return a cooldown, in seconds, for the need's current level. """
        level = 1.0
        if self.needs is not None:
            config = self.needs.config
            level = (self.needs.get_level(self.need_id) - config.min_level) / (config.max_level - config.min_level)
        cooldown = self.need_cooldown_graph.evaluate(level)
        return cooldown + self.rng.uniform(0.0, self.need_cooldown_randomness_graph.evaluate(level))

    def is_ready(self, now: float) -> bool:
        """ Return whether the activity is implemented and not cooling down. Starts in cooldown if configured. """
        if self.start_in_cooldown and self.cooldown_end_time == -math.inf:
            self.cooldown_end_time = now + self.get_cooldown()
            logger.debug("Activity {} cools down for {:.0f} s.".format(self.id, self.cooldown_end_time - now))
        return super().is_ready(now)

    def end(self, now: float) -> None:
        """ Stop running the activity and start its cooldown. """
        self.cooldown_end_time = now + self.get_cooldown()
        logger.debug("Activity {} cools down for {:.0f} s.".format(self.id, self.cooldown_end_time - now))


class FeedingActivity(Activity):
    """ Feeding activity. """

    __slots__ = [
        "universal_chooser",
    ]

    def __init__(self,
                 universal_chooser: list[str] | None,
                 *args: Any, **kwargs: Any) -> None:
        self.universal_chooser = universal_chooser
        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            universal_chooser=data['universalChooser']['behaviors']
            if 'universalChooser' in data else None,
            activity_id=data['activityID'],
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


class FreeplayActivity(Activity):
    """
    Freeplay activity.

    Runs one sub-activity at a time: the current one, until it should end or has no behavior to run, and then the
    first sub-activity, in priority order, that is ready and has a behavior to run.
    """

    __slots__ = [
        "cube_only_activity",
        "face_only_activity",
        "face_and_cube_activity",
        "no_face_no_cube_activity",
        "sub_activities",
        "activities",
        "current",
    ]

    def __init__(self,
                 cube_only_activity: str,
                 face_only_activity: str,
                 face_and_cube_activity: str,
                 no_face_no_cube_activity: str,
                 sub_activities: list[Any] | None,
                 *args: Any, **kwargs: Any) -> None:
        self.cube_only_activity = str(cube_only_activity)
        self.face_only_activity = str(face_only_activity)
        self.face_and_cube_activity = str(face_and_cube_activity)
        self.no_face_no_cube_activity = str(no_face_no_cube_activity)
        self.sub_activities = sub_activities
        #: Activities by ID, to find the sub-activities in. load_activities() sets them.
        self.activities: Mapping[str, Activity] = {}
        #: Running sub-activity.
        self.current: Activity | None = None

        super().__init__(*args, **kwargs)

    def choose_behavior(self, context: behavior.BehaviorContext,
                        behaviors: Mapping[str, behavior.Behavior] | None = None) -> behavior.Behavior | None:
        """ Return the next behavior to run, from the current or the next sub-activity. """
        return self.choose_sub_behavior(self.activities, behaviors or {}, context.now, context.drive_off_charger_time)

    def choose_sub_behavior(self, activities: Mapping[str, Activity], behaviors: Mapping[str, behavior.Behavior],
                            now: float, drive_off_charger_time: float = -math.inf) -> behavior.Behavior | None:
        """ Return the next behavior to run, from the current or the next sub-activity. """
        current = previous = self.current
        if current is not None:
            if not current.should_end(now):
                context = behavior.BehaviorContext(now, current.start_time, drive_off_charger_time)
                b = current.choose_behavior(context, behaviors)
                if b is not None:
                    return b
            logger.debug("Ending activity {}.".format(current.id))
            current.end(now)
            self.current = None
        sub_activities = sorted(self.sub_activities or [], key=get_priority)
        for sub in sub_activities:
            activity = activities.get(sub["activityID"])
            if activity is None or not activity.is_ready(now):
                continue
            context = behavior.BehaviorContext(now, now, drive_off_charger_time)
            b = activity.choose_behavior(context, behaviors)
            if b is not None:
                if activity is previous:
                    # Activities such as NothingToDo end after a second and start again.
                    logger.debug("Restarting activity {}.".format(activity.id))
                else:
                    logger.info("Starting activity {}.".format(activity.id))
                activity.start(now)
                self.current = activity
                return b
        return None

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            cube_only_activity=data['desiredActivityNames']['cubeOnlyActivityName'],
            face_only_activity=data['desiredActivityNames']['faceOnlyActivityName'],
            face_and_cube_activity=data['desiredActivityNames']['faceAndCubeActivityName'],
            no_face_no_cube_activity=data['desiredActivityNames']['noFaceNoCubeActivityName'],
            sub_activities=data.get('subActivities'),
            activity_id=data['activityID'],
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


class SparkedActivity(Activity):
    """ Sparked activity. """

    __slots__ = [
        "require_spark",
        "min_time",
        "max_time",
        "reps",
        "behavior_objective",
        "soft_spark_trigger",
        "behavior_chooser",
        "sub_activity_delegate",
        "spark_success_trigger",
        "spark_fail_trigger",
        "drive_start_trigger",
        "drive_loop_trigger",
        "drive_stop_trigger",
    ]

    def __init__(self,
                 require_spark: str,
                 min_time_secs: float,
                 max_time_secs: float,
                 reps: int,
                 behavior_objective: str,
                 soft_spark_trigger: str,
                 behavior_chooser: BehaviorChooser | None = None,
                 sub_activity_delegate: Activity | None = None,
                 spark_success_trigger: str | None = None,
                 spark_fail_trigger: str | None = None,
                 drive_start_trigger: str | None = None,
                 drive_loop_trigger: str | None = None,
                 drive_stop_trigger: str | None = None,
                 *args: Any, **kwargs: Any) -> None:
        self.require_spark = str(require_spark)
        self.min_time = float(min_time_secs)
        self.max_time = float(max_time_secs)
        self.reps = int(reps)
        self.behavior_objective = str(behavior_objective)
        self.soft_spark_trigger = str(soft_spark_trigger)

        self.behavior_chooser = behavior_chooser
        self.sub_activity_delegate = sub_activity_delegate
        self.spark_success_trigger = spark_success_trigger
        self.spark_fail_trigger = spark_fail_trigger

        self.drive_start_trigger = drive_start_trigger
        self.drive_loop_trigger = drive_loop_trigger
        self.drive_stop_trigger = drive_stop_trigger

        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        if 'subActivityDelegate' in data:
            sub_act_delegate = from_dict(data['subActivityDelegate'])
        else:
            sub_act_delegate = None
        return cls(
            require_spark=data['requireSpark'],
            min_time_secs=data['minTimeSecs'],
            max_time_secs=data['maxTimeSecs'],
            reps=data['numberOfRepetitions'],
            behavior_objective=data['behaviorObjective'],
            soft_spark_trigger=data['softSparkTrigger'],
            behavior_chooser=BehaviorChooser.from_json(data['behaviorChooser'])
            if 'behaviorChooser' in data else None,
            sub_activity_delegate=sub_act_delegate,
            spark_success_trigger=data.get('sparksSuccessTrigger'),
            spark_fail_trigger=data.get('sparksFailTrigger'),
            drive_start_trigger=data.get('driveStartAnimTrigger'),
            drive_loop_trigger=data.get('driveLoopAnimTrigger'),
            drive_stop_trigger=data.get('driveStopAnimTrigger'),
            activity_id=data['activityID'],
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


class PyramidActivity(Activity):
    """ Pyramid building activity. """

    __slots__ = [
        "setup_chooser",
        "build_chooser",
        "interlude_chooser",
        "needs_action_id",
    ]

    def __init__(self,
                 setup_chooser: BehaviorChooser,
                 build_chooser: BehaviorChooser,
                 interlude_chooser: BehaviorChooser | None = None,
                 needs_action_id: str | None = None,
                 *args: Any, **kwargs: Any) -> None:
        self.setup_chooser = setup_chooser
        self.build_chooser = build_chooser
        self.interlude_chooser = interlude_chooser
        self.needs_action_id = needs_action_id

        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            setup_chooser=BehaviorChooser.from_json(data['setupChooser']),
            build_chooser=BehaviorChooser.from_json(data['buildChooser']),
            interlude_chooser=BehaviorChooser.from_json(data['interludeBehaviorChooser'])
            if 'interludeBehaviorChooser' in data else None,
            needs_action_id=data.get('needsActionID'),
            activity_id=data['activityID'],
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


class SocializeActivity(Activity):
    """ Socializing activity. """

    __slots__ = [
        "behavior_chooser",
        "interlude_chooser",
        "max_face_iterations",
        "required_objectives",
    ]

    def __init__(self,
                 behavior_chooser: BehaviorChooser,
                 interlude_chooser: BehaviorChooser,
                 max_face_iterations: int,
                 required_objectives: list[Objective],
                 *args: Any, **kwargs: Any) -> None:
        self.behavior_chooser = behavior_chooser
        self.interlude_chooser = interlude_chooser
        self.max_face_iterations = int(max_face_iterations)
        self.required_objectives = required_objectives

        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            behavior_chooser=BehaviorChooser.from_json(data['behaviorChooser']),
            interlude_chooser=BehaviorChooser.from_json(data['interludeBehaviorChooser']),
            max_face_iterations=data['maxNumFindFacesSearchIterations'],
            required_objectives=[Objective.from_json(d) for d in data['requiredObjectives']],
            activity_id=data['activityID'],
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


class NeedsActivity(Activity):
    """ Needs activity. """

    __slots__ = [
        "behavior_chooser"
    ]

    def __init__(self,
                 behavior_chooser: BehaviorChooser,
                 *args: Any, **kwargs: Any) -> None:
        self.behavior_chooser = behavior_chooser
        super().__init__(*args, **kwargs)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """ Create from JSON data. """
        return cls(
            behavior_chooser=BehaviorChooser.from_json(data['behaviorChooser']),
            activity_id=data['activityID'],
            activity_type=data['activityType'],
            strategy=data['activityStrategy']['type'],
            strategy_config=data['activityStrategy'])


def get_priority(sub_activity: dict[str, Any]) -> float:
    """ Return the priority of a sub-activity entry. Lower values come first. """
    return float(sub_activity.get("activityPriority", 0))


def from_dict(info: dict[str, Any]) -> Activity:
    """ Create an activity of the right type from its JSON data. """
    if info['activityType'] == 'BehaviorsOnly':
        if info['activityStrategy']['type'] == 'NeedBasedCooldown':
            return NeedBasedCooldownActivity.from_json(info)
        return BehaviorsActivity.from_json(info)

    elif info['activityType'] == 'Feeding':
        return FeedingActivity.from_json(info)

    elif info['activityType'] == 'Freeplay':
        return FreeplayActivity.from_json(info)

    elif info['activityType'] == 'Sparked':
        return SparkedActivity.from_json(info)

    elif info['activityType'] == 'BuildPyramid':
        return PyramidActivity.from_json(info)

    elif info['activityType'] == 'Socialize':
        return SocializeActivity.from_json(info)

    elif info['activityType'] == 'NeedsExpression':
        return NeedsActivity.from_json(info)

    else:
        return Activity(
            activity_id=info['activityID'],
            activity_type=info['activityType'],
            strategy=info['activityStrategy']['type'],
            strategy_config=info['activityStrategy']
        )


def load_activities(resource_dir: str) -> dict[str, Activity]:
    """ Load activity map from cozmo resources. """

    # TODO: cozmo_resources/config/engine/needs_action_config.json
    # TODO: cozmo_resources/config/engine/do_a_trick_weights.json

    start_time = time.perf_counter()

    activity_folders = [
        os.path.join('cozmo_resources', 'config', 'engine', 'behaviorSystem', 'activities_config.json'),
        os.path.join('cozmo_resources', 'config', 'engine', 'behaviorSystem', 'behavior_system_config.json'),
        os.path.join('cozmo_resources', 'config', 'engine', 'behaviorSystem', 'activities')
    ]
    activity_files = get_json_files(resource_dir, activity_folders)

    activities = {}

    for filename in activity_files:
        json_data = load_json_file(filename)
        if isinstance(json_data, list):
            for activity in json_data:
                activities[activity['activityID']] = from_dict(activity)
        else:
            activities[json_data['activityID']] = from_dict(json_data)

    for act in activities.values():
        if isinstance(act, FreeplayActivity):
            act.activities = activities

    logger.debug("Loaded {} activities in {:.02f} s.".format(len(activities), time.perf_counter() - start_time))

    return activities
