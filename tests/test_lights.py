from pycozmo import lights
from pycozmo import protocol_encoder


def test_robot_rgb_roundtrip() -> None:
    for packed in range(0x8000):
        assert lights.Color.from_int16(packed).to_int16() == packed


def test_robot_color_rounds_channels_to_nearest_level() -> None:
    # 8, 128 and 254 map to levels 1, 16 and 31, respectively.
    packed = (1 << 10) | (16 << 5) | 31
    assert lights.Color(rgb=(8, 128, 254)).to_int16() == packed
    assert lights.Color.from_int16(packed).int_color == 0x0884ffff


def test_robot_color_channels() -> None:
    assert lights.Color.from_int16(0x7c00).int_color == 0xff0000ff
    assert lights.Color.from_int16(0x03e0).int_color == 0x00ff00ff
    assert lights.Color.from_int16(0x001f).int_color == 0x0000ffff
    # The IR flag is not part of the RGB color.
    assert lights.Color.from_int16(0xffff).int_color == 0xffffffff


def test_reuse_light_pattern_colors() -> None:
    state = protocol_encoder.LightState(on_color=0x0421, off_color=0x0001, on_frames=5, off_frames=8)
    on_color = lights.Color.from_int16(state.on_color)
    off_color = lights.Color.from_int16(state.off_color)
    reused = protocol_encoder.LightState(
        on_color=on_color.to_int16(), off_color=off_color.to_int16(), on_frames=5, off_frames=8)
    assert reused.to_bytes() == state.to_bytes()
