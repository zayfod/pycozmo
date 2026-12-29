"""

Animation controller for audio, image, and animation playback.

"""

from typing import TYPE_CHECKING, Any
from collections.abc import Iterable
from threading import Thread, Lock
from collections import deque

from .logger import logger
from . import protocol_encoder
from . import util
from . import robot
from . import event
from . import procedural_face
from . import image_encoder

if TYPE_CHECKING:
    from .client import Client


#: DisplayImage data that clears the screen.
BLANK_IMAGE = b"\x3f\x3f"


class AnimationQueue:
    """ Synchronized animation queue class. """

    MAXLEN = 4500   # ~2.5 min of frames

    def __init__(self) -> None:
        self.lock = Lock()
        self.audio_queue: deque[protocol_encoder.OutputAudio | None] = deque(maxlen=self.MAXLEN)
        self.image_queue: deque[protocol_encoder.DisplayImage | None] = deque(maxlen=self.MAXLEN)
        self.pkt_queue: deque[Iterable[protocol_encoder.Packet] | None] = deque(maxlen=self.MAXLEN)

    def is_empty(self) -> bool:
        """ Return whether the queue is empty. """
        with self.lock:
            return not len(self.audio_queue) and \
                   not len(self.image_queue) and \
                   not len(self.pkt_queue)

    def put_audio(self, pkts: list[protocol_encoder.OutputAudio]) -> None:
        """ Queue audio frames. """
        with self.lock:
            available = self.MAXLEN - len(self.audio_queue)
            if len(pkts) > available:
                raise ValueError(f"Audio needs {len(pkts)} frames, but the playback queue has room for {available}.")
            self.audio_queue.extend(pkts)

    def put_image(self, pkt: protocol_encoder.DisplayImage) -> None:
        """ Queue an image frame. """
        with self.lock:
            self.image_queue.append(pkt)

    def put_anim_frame(
            self,
            audio_pkt: protocol_encoder.OutputAudio | None,
            image_pkt: protocol_encoder.DisplayImage | None,
            pkts: Iterable[protocol_encoder.Packet] | None) -> None:
        """ Queue an animation frame with audio, an image and other packets, any of which may be None. """
        with self.lock:
            self.audio_queue.append(audio_pkt)
            self.image_queue.append(image_pkt)
            self.pkt_queue.append(pkts)

    def get(self) -> tuple[protocol_encoder.OutputAudio | None,
                           protocol_encoder.DisplayImage | None,
                           Iterable[protocol_encoder.Packet] | None]:
        """ Return the next frame's audio, image and other packets. Each is None when there is none. """
        with self.lock:
            # Audio
            try:
                audio_pkt = self.audio_queue.popleft()
            except IndexError:
                audio_pkt = None
            # Image
            try:
                image_pkt = self.image_queue.popleft()
            except IndexError:
                image_pkt = None
            # Action
            try:
                pkts = self.pkt_queue.popleft()
            except IndexError:
                pkts = None

        return audio_pkt, image_pkt, pkts

    def clear(self) -> None:
        """ Clear the queue. """
        with self.lock:
            self.audio_queue.clear()
            self.image_queue.clear()
            self.pkt_queue.clear()


class AnimationController:
    """ Animation controller class. """

    def __init__(self, cli: "Client") -> None:
        self.cli = cli
        self.thread: Thread | None = None
        self.stop_flag = False
        self.queue = AnimationQueue()
        self.playing_audio = False
        self.playing_animation = False
        #: ID of the last animation started with StartAnimation. Only its end completes the animation: a canceled
        #: animation's AnimationEnded arrives after the next animation is queued.
        self.anim_id: int | None = None
        # Whether an image, displayed with display_image(), is shown. Procedural face is paused while it is.
        self.image_displayed = False
        self.last_image_pkt = protocol_encoder.DisplayImage(image=BLANK_IMAGE)
        self.procedural_face = procedural_face.ProceduralFaceGenerator()
        self.face_generator = iter(self.procedural_face)
        self.animations_enabled = False
        self.procedural_face_enabled = False

    def _clear_last_image_pkt(self) -> None:
        self.last_image_pkt = protocol_encoder.DisplayImage(image=BLANK_IMAGE)

    def start(self) -> None:
        """ Start the animation thread. """
        self.thread = Thread(daemon=True, name=AnimationController.__name__, target=self._run)
        self.stop_flag = False
        self.thread.start()
        self.cli.add_handler(protocol_encoder.AnimationState, self._on_animation_state)
        self.cli.add_handler(protocol_encoder.Keyframe, self._on_keyframe)
        self.cli.add_handler(protocol_encoder.AnimationStarted, self._on_animation_started)
        self.cli.add_handler(protocol_encoder.AnimationEnded, self._on_animation_ended)
        self.cli.add_handler(event.EvtRobotAnimatingChange, self._on_animating_change)
        self.cli.add_handler(event.EvtRobotAnimBufferFullChange, self._on_anim_buffer_full_change)
        self.cli.add_handler(event.EvtRobotAnimatingIdleChange, self._on_amimating_idle_change)

    def stop(self) -> None:
        """ Stop the animation thread. """
        self.stop_flag = True
        if self.thread:
            self.thread.join()
            self.thread = None

    def _on_animation_state(self, cli: Any, pkt: protocol_encoder.AnimationState) -> None:
        self.num_audio_frames_played = pkt.num_audio_frames_played

    def _on_keyframe(self, cli: Any, pkt: protocol_encoder.Keyframe) -> None:
        pass

    def _on_animation_started(self, cli: Any, pkt: protocol_encoder.AnimationStarted) -> None:
        logger.debug("Animation {} started.".format(pkt.anim_id))
        self.playing_animation = True

    def _on_animation_ended(self, cli: Any, pkt: protocol_encoder.AnimationEnded) -> None:
        if self.anim_id is None:
            # Canceled, and no animation was started since.
            logger.debug("Canceled animation {} ended.".format(pkt.anim_id))
            self.playing_animation = False
            self._clear_last_image_pkt()
            return
        if pkt.anim_id != self.anim_id:
            logger.debug("Canceled animation {} ended.".format(pkt.anim_id))
            return
        logger.debug("Animation {} ended.".format(pkt.anim_id))
        self.playing_animation = False
        self._clear_last_image_pkt()
        self.cli.conn.post_event(event.EvtAnimationCompleted, self.cli)

    def _on_animating_change(self, cli: Any, state: bool) -> None:
        pass

    def _on_anim_buffer_full_change(self, cli: Any, state: bool) -> None:
        pass

    def _on_amimating_idle_change(self, cli: Any, state: bool) -> None:
        pass

    def _get_face_image(self) -> protocol_encoder.DisplayImage | None:
        im = next(self.face_generator)
        if im is None:
            if self.last_image_pkt.image != BLANK_IMAGE:
                # The face does not move. Keep showing it.
                return None
            # The end of an animation cleared the screen while the face does not move. Show the face again.
            im = self.procedural_face.render_current()
        encoder = image_encoder.ImageEncoder(im)
        buf = bytes(encoder.encode())
        image_pkt = protocol_encoder.DisplayImage(image=buf)
        return image_pkt

    def _run(self) -> None:
        logger.debug("Animation controller started...")

        # Initialize animation playback, which also enables AnimationState events. Requires Enable (0x25).
        pkt: protocol_encoder.Packet = protocol_encoder.InitAnimController()
        self.cli.conn.send(pkt)

        timer = util.FPSTimer(robot.FRAME_RATE)
        while not self.stop_flag:
            self._run_frame()
            timer.sleep()

        logger.debug("Animation controller stopped...")

    def _run_frame(self) -> None:
        """ Send the audio, image, and animation packets for a single frame. """
        if not self.animations_enabled:
            # Keep queued frames until animations are enabled.
            return

        audio_pkt, image_pkt, pkts = self.queue.get()

        audio_out: protocol_encoder.Packet
        if audio_pkt:
            audio_out = audio_pkt
            if not self.playing_audio:
                self.playing_audio = True
        else:
            audio_out = protocol_encoder.OutputSilence()
            if self.playing_audio:
                self.playing_audio = False
                self.cli.conn.post_event(event.EvtAudioCompleted, self.cli)
        self.cli.conn.send(audio_out)

        if not image_pkt and self.procedural_face_enabled and not self.playing_animation \
                and not self.image_displayed:
            image_pkt = self._get_face_image()

        if image_pkt:
            self.cli.conn.send(image_pkt)
            self.last_image_pkt = image_pkt
        else:
            # If not refreshed, the robot stops displaying an image after 30 s.
            self.cli.conn.send(self.last_image_pkt)

        if pkts:
            for pkt in pkts:
                self.cli.conn.send(pkt)

    def play_audio(self, pkts: list[protocol_encoder.OutputAudio]) -> None:
        """ Queue audio frames for playing. """
        self.queue.put_audio(pkts)

    def display_image(self, pkt: protocol_encoder.DisplayImage) -> None:
        """ Display an image until clear_screen() is called or another image is displayed. """
        # Set before queueing, so that procedural face cannot replace the image in between.
        self.image_displayed = True
        self.queue.put_image(pkt)

    def clear_screen(self) -> None:
        """ Clear the screen and resume procedural face, if enabled. """
        self.queue.put_image(protocol_encoder.DisplayImage(image=BLANK_IMAGE))
        self.image_displayed = False

    def play_anim_frame(
            self,
            audio_pkt: protocol_encoder.OutputAudio | None,
            image_pkt: protocol_encoder.DisplayImage | None,
            pkts: Iterable[protocol_encoder.Packet] | None) -> None:
        """ Queue an animation frame with audio, an image and other packets, any of which may be None. """
        self.queue.put_anim_frame(audio_pkt, image_pkt, pkts)

    def cancel_anim(self) -> None:
        """ Clear the queue and end the animation that is playing. It does not complete. """
        # The robot ends the animation later, possibly while the next one is prepared and has no ID yet.
        self.anim_id = None
        self.queue.clear()
        # Send EndAnimation from the animation thread, between frames. Sent from another thread, it can split a
        # frame, which corrupts the robot's animation buffer.
        self.queue.put_anim_frame(None, None, (protocol_encoder.EndAnimation(), ))

    def enable_animations(self, enabled: bool = True) -> None:
        """ Enable or disable sending animation frames to the robot. """
        self.animations_enabled = bool(enabled)

    def enable_procedural_face(self, enabled: bool = True) -> None:
        """ Enable or disable the procedural face, shown when no animation is playing. """
        self.procedural_face_enabled = bool(enabled)
