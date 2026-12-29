"""Tests for connection setup and cleanup."""

from unittest import mock

import pytest

from pycozmo import client
from pycozmo import exception
from pycozmo import run


@pytest.mark.parametrize("error, exit_code", [(exception.ConnectionTimeout("No robot"), 1), (KeyboardInterrupt(), 0)])
def test_connect_cleans_up_when_startup_is_interrupted(error: BaseException, exit_code: int) -> None:
    with (
        mock.patch.object(client, "Client", autospec=True) as make_client,
        mock.patch.object(run, "setup_basic_logging"),
    ):
        cli = make_client.return_value
        cli.wait_for_robot.side_effect = error
        with pytest.raises(SystemExit) as exit_info, run.connect():
            pytest.fail("The application ran after connection setup failed")
    assert exit_info.value.code == exit_code
    assert cli.method_calls == [
        mock.call.start(), mock.call.connect(), mock.call.wait_for_robot(), mock.call.disconnect(), mock.call.stop(),
    ]


def test_connect_stops_client_when_disconnect_fails() -> None:
    with (
        mock.patch.object(client, "Client", autospec=True) as make_client,
        mock.patch.object(run, "setup_basic_logging"),
    ):
        cli = make_client.return_value
        cli.disconnect.side_effect = OSError("Disconnect failed")
        with pytest.raises(OSError, match="Disconnect failed"), run.connect() as connected:
            assert connected is cli
    cli.stop.assert_called_once_with()
