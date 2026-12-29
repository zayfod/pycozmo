"""

Shared pytest fixtures.

"""

from collections.abc import Iterator

import pytest

import pycozmo


@pytest.fixture
def cli() -> Iterator[pycozmo.Client]:
    """ A client that is not connected to a robot. Its socket is closed after the test, also if it replaced conn. """
    client = pycozmo.Client()
    sock = client.conn.sock
    try:
        yield client
    finally:
        sock.close()
