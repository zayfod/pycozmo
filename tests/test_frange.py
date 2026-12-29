import pytest

from pycozmo.util import frange


def test_frange_positive_and_negative_steps() -> None:
    assert list(frange(0, 1, 0.25)) == [0, 0.25, 0.5, 0.75]
    assert list(frange(1, 0, -0.25)) == [1, 0.75, 0.5, 0.25]
    assert list(frange(0, 1, -1)) == []
    assert list(frange(1, 0, 1)) == []
    assert list(frange(1, 1, -1)) == []


def test_frange_rejects_zero_step() -> None:
    with pytest.raises(ValueError, match="step"):
        next(frange(0, 1, 0))
