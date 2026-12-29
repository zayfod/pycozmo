"""Test repeated basic logging configuration without connecting to a robot."""

import io
import logging

import pytest

import pycozmo
from pycozmo import run


LOGGER_NAMES = (
    "logger", "logger_protocol", "logger_robot", "logger_reaction", "logger_behavior", "logger_animation",
)


@pytest.fixture
def isolated_loggers(monkeypatch: pytest.MonkeyPatch) -> tuple[logging.Logger, ...]:
    """Use detached loggers and keep application logging settings untouched."""
    monkeypatch.setattr(run, "_basic_logging_handler", None, raising=False)
    loggers = tuple(logging.Logger(getattr(run, name).name) for name in LOGGER_NAMES)
    for name, logger in zip(LOGGER_NAMES, loggers):
        monkeypatch.setattr(run, name, logger)
    return loggers


def test_reconfigure_basic_logging(isolated_loggers: tuple[logging.Logger, ...]) -> None:
    first = io.StringIO()
    second = io.StringIO()

    pycozmo.setup_basic_logging(target=first)
    pycozmo.setup_basic_logging(target=second)

    for index, logger in enumerate(isolated_loggers):
        assert len(logger.handlers) == 1
        message = f"event {index}"
        logger.error(message)
        assert second.getvalue().count(message) == 1
    assert first.getvalue() == ""


def test_reconfiguration_preserves_custom_handler(isolated_loggers: tuple[logging.Logger, ...]) -> None:
    custom_stream = io.StringIO()
    custom_handler = logging.StreamHandler(custom_stream)
    general = isolated_loggers[0]
    general.addHandler(custom_handler)

    pycozmo.setup_basic_logging(target=io.StringIO())
    pycozmo.setup_basic_logging(target=io.StringIO())

    assert len(general.handlers) == 2
    assert custom_handler in general.handlers
    general.error("custom event")
    assert custom_stream.getvalue().count("custom event") == 1
