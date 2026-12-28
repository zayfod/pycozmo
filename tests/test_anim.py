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
