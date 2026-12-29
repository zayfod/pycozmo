"""Test repeated basic logging configuration without connecting to a robot."""

import io
import logging
import threading
from unittest.mock import patch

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
    custom_stream = io.StringIO()
    custom_handler = logging.StreamHandler(custom_stream)
    general = isolated_loggers[0]
    general.addHandler(custom_handler)

    pycozmo.setup_basic_logging(log_level="DEBUG", target=first)
    general.debug("first event")
    pycozmo.setup_basic_logging(log_level="ERROR", protocol_log_level="DEBUG", robot_log_level="INFO", target=second)
    # A third setup must still result in just one basic handler per logger.
    pycozmo.setup_basic_logging(log_level="ERROR", protocol_log_level="DEBUG", robot_log_level="INFO", target=second)

    for index, logger in enumerate(isolated_loggers):
        logger.error(f"event {index}")

    assert first.getvalue().count("first event") == 1
    for index in range(len(isolated_loggers)):
        assert f"event {index}" not in first.getvalue()
        assert second.getvalue().count(f"event {index}") == 1
    assert custom_stream.getvalue().count("event 0") == 1
    assert general.handlers.count(custom_handler) == 1
    assert [logger.level for logger in isolated_loggers] == [logging.ERROR, logging.DEBUG] + [logging.INFO] * 4
    assert not first.closed
    assert not second.closed


def test_successive_connections_keep_one_basic_handler(isolated_loggers: tuple[logging.Logger, ...]) -> None:
    with patch("pycozmo.run.client.Client") as client_cls:
        for _ in range(2):
            with pycozmo.connect() as cli:
                assert cli is client_cls.return_value
        assert client_cls.return_value.disconnect.call_count == 2
        assert client_cls.return_value.stop.call_count == 2
    assert [len(logger.handlers) for logger in isolated_loggers] == [1] * len(isolated_loggers)


class LoggingRace:
    """Coordinate the two setup calls at a known handler-install boundary."""

    def __init__(self, general: logging.Logger) -> None:
        self.first_at_install = threading.Event()
        self.release_first = threading.Event()
        self.second_done_or_blocked = threading.Event()
        self.errors: list[BaseException] = []
        self.add_handler = general.addHandler
        self.lock = threading.Lock()

    def pause_first_install(self, handler: logging.Handler) -> None:
        if threading.current_thread().name == "logging-first":
            self.first_at_install.set()
            if not self.release_first.wait(timeout=5):
                raise RuntimeError("Timed out waiting to finish first logging setup.")
        self.add_handler(handler)

    def configure(self, target: io.StringIO) -> None:
        try:
            pycozmo.setup_basic_logging(target=target)
        except BaseException as exc:
            self.errors.append(exc)
        finally:
            if threading.current_thread().name == "logging-second":
                self.second_done_or_blocked.set()

    def __enter__(self) -> None:
        # Observing a contended acquisition lets the test release the first
        # call without sleeps. If the lock isn't held, the second call proceeds
        # to completion instead, exposing the stale-handler race.
        if not self.lock.acquire(blocking=False):
            if threading.current_thread().name == "logging-second":
                self.second_done_or_blocked.set()
            self.lock.acquire()

    def __exit__(self, *args: object) -> None:
        self.lock.release()


def test_concurrent_basic_logging_keeps_one_handler(
        isolated_loggers: tuple[logging.Logger, ...], monkeypatch: pytest.MonkeyPatch) -> None:
    first_target = io.StringIO()
    second_target = io.StringIO()
    general = isolated_loggers[0]
    race = LoggingRace(general)
    monkeypatch.setattr(general, "addHandler", race.pause_first_install)
    monkeypatch.setattr(run, "_basic_logging_lock", race, raising=False)
    first = threading.Thread(name="logging-first", target=race.configure, args=(first_target,))
    second = threading.Thread(name="logging-second", target=race.configure, args=(second_target,))

    first.start()
    try:
        assert race.first_at_install.wait(timeout=5)
        second.start()
        assert race.second_done_or_blocked.wait(timeout=5)
    finally:
        race.release_first.set()
        first.join(timeout=5)
        if second.ident is not None:
            second.join(timeout=5)

    assert not first.is_alive()
    assert not second.is_alive()
    assert race.errors == []
    assert [len(logger.handlers) for logger in isolated_loggers] == [1] * len(isolated_loggers)
    general.error("after reconfiguration")
    assert "after reconfiguration" not in first_target.getvalue()
    assert second_target.getvalue().count("after reconfiguration") == 1


@pytest.mark.parametrize(("argument", "env_var"), [
    ("log_level", "PYCOZMO_LOG_LEVEL"),
    ("protocol_log_level", "PYCOZMO_PROTOCOL_LOG_LEVEL"),
    ("robot_log_level", "PYCOZMO_ROBOT_LOG_LEVEL"),
])
@pytest.mark.parametrize("via_environment", [False, True])
def test_invalid_level_preserves_previous_configuration(
        isolated_loggers: tuple[logging.Logger, ...], monkeypatch: pytest.MonkeyPatch,
        argument: str, env_var: str, via_environment: bool) -> None:
    previous = io.StringIO()
    rejected = io.StringIO()
    custom = logging.StreamHandler(io.StringIO())
    isolated_loggers[0].addHandler(custom)
    pycozmo.setup_basic_logging(log_level="DEBUG", protocol_log_level="INFO", robot_log_level="WARNING",
                                target=previous)
    handlers = [log.handlers.copy() for log in isolated_loggers]
    levels = [log.level for log in isolated_loggers]

    kwargs = {} if via_environment else {argument: "invalid-level"}
    if via_environment:
        monkeypatch.setenv(env_var, "invalid-level")
    with pytest.raises(ValueError):
        pycozmo.setup_basic_logging(target=rejected, **kwargs)

    assert [log.handlers for log in isolated_loggers] == handlers
    assert [log.level for log in isolated_loggers] == levels
    for log in isolated_loggers:
        log.error("previous configuration still works")
    assert previous.getvalue().count("previous configuration still works") == len(isolated_loggers)
    assert rejected.getvalue() == ""
    assert not previous.closed
    assert not rejected.closed
