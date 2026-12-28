from pycozmo import anim
from pycozmo import anim_encoder
from pycozmo import lights
from pycozmo import protocol_encoder


def test_backpack_lights_keyframe_is_lit() -> None:
    clip = anim_encoder.AnimClip("test", [
        anim_encoder.AnimBackpackLights(trigger_time_ms=100, duration_ms=200,
                                        middle=anim_encoder.AnimLight(red=1.0)),
    ])
    ppclip = anim.PreprocessedClip.from_anim_clip(clip)
    on = [pkt for pkt in ppclip.keyframes[100] if isinstance(pkt, protocol_encoder.AnimBackpackLights)]
    off = [pkt for pkt in ppclip.keyframes[300] if isinstance(pkt, protocol_encoder.AnimBackpackLights)]
    assert on[0].colors[2] == lights.red.to_int16()
    assert on[0].colors[0] == lights.off.to_int16()
    assert list(off[0].colors) == [lights.off.to_int16()] * 5


def light_pkts(ppclip: anim.PreprocessedClip, time_ms: int) -> list[protocol_encoder.AnimBackpackLights]:
    return [pkt for pkt in ppclip.keyframes.get(time_ms, []) if isinstance(pkt, protocol_encoder.AnimBackpackLights)]


def test_consecutive_backpack_lights_are_not_turned_off_between() -> None:
    red = anim_encoder.AnimLight(red=1.0)
    clip = anim_encoder.AnimClip("test", [
        anim_encoder.AnimBackpackLights(trigger_time_ms=0, duration_ms=33, middle=red),
        anim_encoder.AnimBackpackLights(trigger_time_ms=33, duration_ms=33, front=red),
        anim_encoder.AnimBackpackLights(trigger_time_ms=200, duration_ms=33, back=red),
    ])
    ppclip = anim.PreprocessedClip.from_anim_clip(clip)
    # No off packet before the next colors, which would make the lights flicker.
    assert [pkt.colors[1] for pkt in light_pkts(ppclip, 33)] == [lights.red.to_int16()]
    # Off after the second keyframe, as the third one starts later, and after the last one.
    assert list(light_pkts(ppclip, 66)[0].colors) == [lights.off.to_int16()] * 5
    assert list(light_pkts(ppclip, 233)[0].colors) == [lights.off.to_int16()] * 5
