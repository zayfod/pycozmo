import pytest

from pycozmo.emotions import DecayGraph, Node


class TestDecayGraph:

    def setup_method(self) -> None:
        self.graph = DecayGraph([
            Node(x=0, y=1),
            Node(x=10, y=1),
            Node(x=60, y=0.6),
            Node(x=100, y=0),
        ])

    def test_increment_calculation(self) -> None:
        # negative values
        assert self.graph.evaluate(-1) == pytest.approx(1.0)
        # value between nodes
        assert self.graph.evaluate(40) == pytest.approx(0.76)
        # value matches node
        assert self.graph.evaluate(60) == pytest.approx(0.6)
        # value is higher than last node
        assert self.graph.evaluate(200) == pytest.approx(0.0)
