from unittest.mock import Mock

import pytest

from pycozmo import emotions
from pycozmo.brain import Brain


@pytest.mark.parametrize("initial,delta,expected", [
    (0.8, 0.1, 0.5), (-0.8, -0.1, -0.5), (0.8, 0.8, 1.0), (-0.8, -0.8, -1.0),
])
def test_emotion_event_adds_to_decayed_value(
        initial: float, delta: float, expected: float, monkeypatch: pytest.MonkeyPatch) -> None:
    clock = Mock()
    clock.perf_counter.return_value = 0.0
    monkeypatch.setattr(emotions, "time", clock)
    graph = emotions.DecayGraph([emotions.Node(0, 1), emotions.Node(10, 0)])
    emotion = emotions.EmotionType("Happy", graph, graph, default_value=initial)
    brain = Brain.__new__(Brain)
    brain.emotion_types = {"Happy": emotion}
    brain.emotion_events = {"Greeting": emotions.EmotionEvent("Greeting", {"Happy": delta})}

    clock.perf_counter.return_value = 2.5
    brain.update_emotion_types()
    clock.perf_counter.return_value = 5.0
    brain.process_emotion_event("Greeting")
    assert emotion.value == pytest.approx(expected)

    clock.perf_counter.return_value = 10.0
    brain.update_emotion_types()
    assert emotion.value == pytest.approx(expected / 2)
