from functools import partial
from unittest.mock import Mock

from pycozmo import Client
from pycozmo import event
from pycozmo import protocol_encoder
from pycozmo import robot


def record_state(result: list[tuple[bool, ...]], cli: Client) -> None:
    result.append((cli.is_on_charger, cli.is_charging, cli.is_picked_up,
                   cli.robot_on_charger, cli.robot_charging, cli.robot_picked_up))


def test_state_update_reports_charger_and_pickup_flags(cli: Client) -> None:
    states: list[tuple[bool, ...]] = []
    cli.add_handler(event.EvtRobotStateUpdated, partial(record_state, states))
    flags = robot.RobotStatusFlag.IS_ON_CHARGER | robot.RobotStatusFlag.IS_CHARGING | robot.RobotStatusFlag.IS_PICKED_UP
    for status in (flags, 0):
        cli._on_robot_state(cli.conn, protocol_encoder.RobotState(status=status, cliff_data_raw=(0, 0, 0, 0)))
    assert states == [(True,) * 6, (False,) * 6]


def test_state_update_reports_current_orientation(cli: Client) -> None:
    orientation_at_update: list[robot.RobotOrientation] = []
    state = Mock(side_effect=lambda client: orientation_at_update.append(client.robot_orientation))
    order = Mock()
    order.attach_mock(state, "state_updated")
    cli.add_handler(event.EvtRobotStateUpdated, state)
    cli.add_handler(event.EvtRobotOrientationChange, order.orientation_changed)

    pkt = protocol_encoder.RobotState(accel_x=robot.GRAVITY, cliff_data_raw=(0, 0, 0, 0))
    cli._on_robot_state(cli.conn, pkt)
    cli._on_robot_state(cli.conn, pkt)

    assert orientation_at_update == [robot.RobotOrientation.ON_BACK, robot.RobotOrientation.ON_BACK]
    assert [call[0] for call in order.mock_calls] == ["state_updated", "orientation_changed", "state_updated"]
    order.orientation_changed.assert_called_once_with(cli, robot.RobotOrientation.ON_BACK)
