
import unittest

import pycozmo
from pycozmo import anim, anim_encoder, procedural_face, protocol_encoder, robot


def face_kf(t: int, center_x: float = 0.0) -> anim_encoder.AnimProceduralFace:
    eye = list(procedural_face.ProceduralFace().params[5:24])
    return anim_encoder.AnimProceduralFace(trigger_time_ms=t, center_x=center_x, left_eye=eye, right_eye=eye)


class TestPreprocessedClip(unittest.TestCase):

    def test_frames_keep_timing(self) -> None:
        # Keyframes 33 ms apart must play on consecutive display frames.
        lights = [anim_encoder.AnimBackpackLights(trigger_time_ms=t, duration_ms=33) for t in (0, 33, 66, 100)]
        frames = anim.PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("test", lights)).frames()
        self.assertEqual(len(frames), 5)
        self.assertTrue(all(frames))

    def test_frame_index_rounds_up(self) -> None:
        # A keyframe plays at the first frame at or after its trigger time, so 133 ms and 150 ms do not share a frame.
        for time_ms, frame in ((0, 0), (33, 1), (50, 2), (100, 3), (133, 4), (150, 5)):
            self.assertEqual(anim.PreprocessedClip.frame_index(time_ms), frame)

    def test_frames_cover_duration(self) -> None:
        clip = anim_encoder.AnimClip("test", [anim_encoder.AnimHeadAngle(trigger_time_ms=0, duration_ms=1000)])
        self.assertEqual(len(anim.PreprocessedClip.from_anim_clip(clip).frames()), robot.FRAME_RATE)

    def test_images_in_same_frame_are_kept(self) -> None:
        clip = anim_encoder.AnimClip("test", [face_kf(0, -20.0), face_kf(10, 20.0)])
        frames = anim.PreprocessedClip.from_anim_clip(clip).frames()
        images = [[pkt for pkt in actions if isinstance(pkt, protocol_encoder.DisplayImage)] for actions in frames]
        self.assertEqual([len(i) for i in images[:2]], [1, 1])


class TestClientPlayAnim(unittest.TestCase):

    def setUp(self) -> None:
        # The client is not started, so nothing is sent.
        self.cli = pycozmo.Client()

    def tearDown(self) -> None:
        self.cli.conn.sock.close()

    def test_one_frame_per_display_frame(self) -> None:
        # Keyframes 33 ms apart must not be stretched by empty frames between them.
        lights = [anim_encoder.AnimBackpackLights(trigger_time_ms=t, duration_ms=33) for t in (0, 33, 66, 100)]
        ppclip = anim.PreprocessedClip.from_anim_clip(anim_encoder.AnimClip("test", lights))
        self.cli.play_anim_ppclip(ppclip)
        pkts = list(self.cli.anim_controller.queue.pkt_queue)
        # StartAnimation, 5 frames up to the end of the last keyframe, EndAnimation.
        self.assertEqual(len(pkts), 7)
        self.assertTrue(all(pkts))
