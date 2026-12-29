from typing import Any

from PIL import Image
import pytest

import pycozmo
from pycozmo import protocol_encoder
from pycozmo.anim_controller import AnimationController


BLANK = b"\x3f\x3f"
FACE = b"face"


class FakeConnection:
    """ Records sent packets instead of sending them to a robot. """

    def __init__(self) -> None:
        self.sent: list[protocol_encoder.Packet] = []
        self.events: list[Any] = []

    def send(self, pkt: protocol_encoder.Packet) -> None:
        self.sent.append(pkt)

    def post_event(self, evt: Any, *args: Any) -> None:
        self.events.append(evt)


class FakeClient:

    def __init__(self) -> None:
        self.conn = FakeConnection()


class MarkerFaceAnimationController(AnimationController):
    """ Uses a marker packet instead of rendering procedural faces. """

    def _get_face_image(self) -> protocol_encoder.DisplayImage:
        return protocol_encoder.DisplayImage(image=FACE)


class TestAnimationControllerImages:

    def setup_method(self) -> None:
        self.cli = FakeClient()
        self.controller = MarkerFaceAnimationController(self.cli)    # type: ignore[arg-type]
        self.controller.enable_animations(True)
        self.controller.enable_procedural_face(True)

    def run_frames(self, n: int) -> list[bytes]:
        """ Run n frames and return the displayed image data for each. """
        images = []
        for _ in range(n):
            self.cli.conn.sent.clear()
            self.controller._run_frame()
            frame_images = [pkt.image for pkt in self.cli.conn.sent
                            if isinstance(pkt, protocol_encoder.DisplayImage)]
            assert len(frame_images) == 1
            images.append(bytes(frame_images[0]))
        return images

    def test_procedural_face(self) -> None:
        assert self.run_frames(3) == [FACE, FACE, FACE]

    def test_displayed_image_is_kept(self) -> None:
        # Procedural face must not replace a displayed image.
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image"))
        assert self.run_frames(4) == [b"image", b"image", b"image", b"image"]

    def test_displayed_image_returns_after_animation(self) -> None:
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image"))
        assert self.run_frames(1) == [b"image"]
        self.controller.anim_id = 1
        self.controller._on_animation_started(self.cli, protocol_encoder.AnimationStarted(anim_id=1))
        self.controller.play_anim_frame(None, protocol_encoder.DisplayImage(image=b"animation"), None)
        assert self.run_frames(1) == [b"animation"]
        self.controller._on_animation_ended(self.cli, protocol_encoder.AnimationEnded(anim_id=1))
        assert self.run_frames(1) == [b"image"]

    def test_clear_screen_resumes_procedural_face(self) -> None:
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image"))
        self.run_frames(2)
        self.controller.clear_screen()
        assert self.run_frames(3) == [BLANK, FACE, FACE]

    def test_consecutive_images(self) -> None:
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image1"))
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image2"))
        assert self.run_frames(3) == [b"image1", b"image2", b"image2"]

    def test_procedural_face_disabled(self) -> None:
        self.controller.enable_procedural_face(False)
        assert self.run_frames(2) == [BLANK, BLANK]
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image"))
        assert self.run_frames(2) == [b"image", b"image"]
        self.controller.clear_screen()
        assert self.run_frames(2) == [BLANK, BLANK]

    def test_animations_disabled(self) -> None:
        self.controller.enable_animations(False)
        self.controller.display_image(protocol_encoder.DisplayImage(image=b"image"))
        self.controller._run_frame()
        assert self.cli.conn.sent == []

    def test_animations_disabled_keeps_queue(self) -> None:
        self.controller.enable_animations(False)
        audio = protocol_encoder.OutputAudio(samples=bytes(744))
        image = protocol_encoder.DisplayImage(image=b"image")
        action = protocol_encoder.SetRobotVolume(level=1234)
        self.controller.play_anim_frame(audio, image, [action])
        self.controller._run_frame()
        assert self.cli.conn.sent == []
        self.controller.enable_animations(True)
        self.controller._run_frame()
        assert self.cli.conn.sent == [audio, image, action]


class TestClientDisplayImage:

    @pytest.fixture(autouse=True)
    def use_client(self, cli: pycozmo.Client) -> None:
        # The client is not started, so nothing is sent.
        self.cli = cli
        self.im = Image.new("1", (128, 32), color=0)

    def queued_images(self) -> list[bytes]:
        images = []
        while self.cli.anim_controller.queue.image_queue:
            pkt = self.cli.anim_controller.queue.image_queue.popleft()
            assert pkt is not None
            images.append(bytes(pkt.image))
        return images

    def test_display_image(self) -> None:
        self.cli.display_image(self.im)
        assert self.cli.anim_controller.image_displayed
        assert len(self.queued_images()) == 1

    def test_display_image_with_duration(self) -> None:
        self.cli.display_image(self.im, duration=0.01)
        # The image is followed by a blank screen, and procedural face may resume.
        assert not self.cli.anim_controller.image_displayed
        images = self.queued_images()
        assert len(images) == 2
        assert images[1] == BLANK

    def test_clear_screen(self) -> None:
        self.cli.display_image(self.im)
        self.cli.clear_screen()
        assert not self.cli.anim_controller.image_displayed
        assert self.queued_images()[-1] == BLANK


def test_cancel_anim_ends_animation_between_frames() -> None:
    cli = FakeClient()
    controller = AnimationController(cli)    # type: ignore[arg-type]
    controller.enable_animations(True)
    controller.play_anim_frame(None, None, (protocol_encoder.StartAnimation(anim_id=1), ))
    controller.cancel_anim()
    # Nothing is sent from the calling thread.
    assert cli.conn.sent == []
    controller._run_frame()
    # The frame starts with audio, as the robot expects, and the animation ends after the frame's image.
    assert [type(pkt) for pkt in cli.conn.sent] == [
        protocol_encoder.OutputSilence, protocol_encoder.DisplayImage, protocol_encoder.EndAnimation]


def test_only_the_current_animation_completes() -> None:
    cli = FakeClient()
    controller = AnimationController(cli)    # type: ignore[arg-type]
    controller.anim_id = 2
    controller.playing_animation = True
    # The robot ends a canceled animation after the next one is queued.
    playing = []
    for anim_id in (1, 2):
        controller._on_animation_ended(cli, protocol_encoder.AnimationEnded(anim_id=anim_id))
        playing.append(controller.playing_animation)
    assert playing == [True, False]
    assert cli.conn.events == [pycozmo.event.EvtAnimationCompleted]


def test_canceled_animation_does_not_complete() -> None:
    cli = FakeClient()
    controller = AnimationController(cli)    # type: ignore[arg-type]
    controller.anim_id = 1
    controller.playing_animation = True
    controller.cancel_anim()
    # The robot ends the canceled animation before the next one has an ID.
    controller._on_animation_ended(cli, protocol_encoder.AnimationEnded(anim_id=1))
    assert not controller.playing_animation
    assert cli.conn.events == []


class PausedFace:
    """ A procedural face that does not move. """

    def render_current(self) -> Image.Image:
        return Image.new("1", (128, 32), color=1)


def test_face_is_shown_again_after_an_animation() -> None:
    cli = FakeClient()
    controller = AnimationController(cli)    # type: ignore[arg-type]
    controller.procedural_face = PausedFace()    # type: ignore[assignment]
    controller.face_generator = iter([None, None])
    # A face is shown while the generator pauses.
    controller.last_image_pkt = protocol_encoder.DisplayImage(image=FACE)
    assert controller._get_face_image() is None
    # The end of an animation clears the screen. The face is shown again, although it does not move.
    controller._clear_last_image_pkt()
    pkt = controller._get_face_image()
    assert pkt is not None and bytes(pkt.image) != BLANK
