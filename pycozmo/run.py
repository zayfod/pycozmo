"""

Helper functions for running PyCozmo applications.

"""

import sys
import os
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TextIO
from threading import Lock

from .logger import logger, logger_protocol, logger_robot, logger_reaction, logger_behavior, logger_animation
from . import client
from . import exception


__all__ = [
    'setup_basic_logging',
    'connect',
]


_basic_logging_handler: logging.Handler | None = None
_basic_logging_lock = Lock()


def setup_basic_logging(
        log_level: int | str | None = None,
        protocol_log_level: int | str | None = None,
        robot_log_level: int | str | None = None,
        target: TextIO = sys.stderr) -> None:
    """ Set up logging to a stream, with levels for the general, protocol and robot loggers.

    Replaces the handler installed by previous calls, leaving other handlers in place.
    """
    global _basic_logging_handler

    if log_level is None:
        log_level = os.environ.get('PYCOZMO_LOG_LEVEL') or logging.INFO
    if protocol_log_level is None:
        protocol_log_level = os.environ.get('PYCOZMO_PROTOCOL_LOG_LEVEL') or logging.INFO
    if robot_log_level is None:
        # Keeping the default to WARNING due to "AnimationController.IsReadyToPlay.BufferStarved" messages.
        robot_log_level = os.environ.get('PYCOZMO_ROBOT_LOG_LEVEL') or logging.WARNING

    # Resolve all levels on a detached logger before changing any live logger.
    validator = logging.Logger(__name__)
    validator.setLevel(log_level)
    log_level = validator.level
    validator.setLevel(protocol_log_level)
    protocol_log_level = validator.level
    validator.setLevel(robot_log_level)
    robot_log_level = validator.level

    handler = logging.StreamHandler(stream=target)
    formatter = logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d %(name)-20s %(levelname)-8s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S")
    handler.setFormatter(formatter)
    with _basic_logging_lock:
        if _basic_logging_handler is not None:
            for log in (logger, logger_protocol, logger_robot, logger_reaction, logger_behavior, logger_animation):
                log.removeHandler(_basic_logging_handler)
            _basic_logging_handler.close()
        _basic_logging_handler = handler
        logger.addHandler(handler)
        logger.setLevel(log_level)
        logger_protocol.addHandler(handler)
        logger_protocol.setLevel(protocol_log_level)
        logger_robot.addHandler(handler)
        logger_robot.setLevel(robot_log_level)
        logger_reaction.addHandler(handler)
        logger_reaction.setLevel(robot_log_level)
        logger_behavior.addHandler(handler)
        logger_behavior.setLevel(robot_log_level)
        logger_animation.addHandler(handler)
        logger_animation.setLevel(robot_log_level)


@contextmanager
def connect(
        log_level: int | str | None = None,
        protocol_log_level: int | str | None = None,
        protocol_log_messages: list[str] | None = None,
        robot_log_level: int | str | None = None,
        auto_initialize: bool = True,
        enable_animations: bool = True,
        enable_procedural_face: bool = True) -> Iterator[client.Client]:
    """ Context manager that connects to the robot, yields a Client and disconnects at the end. """

    setup_basic_logging(log_level=log_level, protocol_log_level=protocol_log_level, robot_log_level=robot_log_level)

    try:
        cli = client.Client(
            protocol_log_messages=protocol_log_messages,
            auto_initialize=auto_initialize,
            enable_animations=enable_animations,
            enable_procedural_face=enable_procedural_face)
        cli.start()
        cli.connect()
        cli.wait_for_robot()
    except exception.PyCozmoException as e:
        logger.error(e)
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Interrupted...")
        sys.exit(0)

    try:
        # Exceptions, generated from the application are intentionally not handled.
        yield cli
    except KeyboardInterrupt:
        logger.info("Interrupted...")
    finally:
        cli.disconnect()
        cli.stop()

    logger.info("Done.")
