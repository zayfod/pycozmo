"""

Animation sound mixing.

Mixes the sounds that an animation clip's audio keyframes trigger into one track at audio.SAMPLE_RATE, where each
block of audio.SAMPLES_PER_FRAME samples is one animation frame (30 fps). The track can be sent to the robot as
OutputAudio packets alongside the animation frames, or saved for off-line previews.

"""

import functools
import random

import numpy as np

from .logger import logger_animation
from . import anim_encoder
from . import audio
from .audiokinetic import exception
from .audiokinetic import resolver
from .audiokinetic import vorbis
from .audiokinetic import wem


__all__ = [
    "AnimAudioMixer",
]


class AnimAudioMixer:
    """ Mixes the sounds of animation clips. Decoded sounds are kept in a cache. """

    def __init__(self, event_resolver: resolver.EventResolver, codebooks: vorbis.CodebookLibrary | None = None,
                 cache_size: int = 256) -> None:
        """ codebooks are for WWise Vorbis sounds; the downloaded codebooks are used if none are given. """
        self.resolver = event_resolver
        self.codebooks = codebooks
        self._decode_cached = functools.lru_cache(maxsize=cache_size)(self._decode)

    def decode(self, source: resolver.AudioSource) -> np.ndarray | None:
        """ Decode a sound to mono float samples at audio.SAMPLE_RATE, or return None if it can't be decoded. """
        return self._decode_cached(source)

    def _decode(self, source: resolver.AudioSource) -> np.ndarray | None:
        try:
            wem_file = wem.load(source.read())
            samples = wem_file.decode(self.codebooks)
        except (exception.AudioKineticBaseError, OSError) as e:
            # Logged once per source, as the result is cached.
            logger_animation.warning("Failed to decode sound {} from {}: {}".format(source.file_id, source.path, e))
            return None
        mono = samples.mean(axis=1)
        resampled: np.ndarray = audio._resample(mono, wem_file.sample_rate)
        return resampled

    def mix(self, clip: anim_encoder.AnimClip, seed: int | None = None) -> np.ndarray:
        """
        Mix a clip's sounds into a track of int16 samples at audio.SAMPLE_RATE that starts at clip time 0. The track
        ends with the last sound, rounded up to whole frames.

        Like Cozmo, each audio keyframe picks one of its events by their probabilities, or none, and each event
        picks one of its alternatives, at random. seed makes the picks repeatable.
        """
        rng = random.Random(seed)
        track = np.zeros(0)
        for keyframe in clip.keyframes:
            if not isinstance(keyframe, anim_encoder.AnimRobotAudio):
                continue
            event_id = self._pick_event(keyframe, rng)
            if event_id is None:
                continue
            options = self.resolver.resolve(event_id)
            if not options:
                logger_animation.debug("No sound for audio event {} in {}.".format(event_id, clip.name))
                continue
            start = keyframe.trigger_time_ms * audio.SAMPLE_RATE // 1000
            for source in rng.choice(options):
                samples = self.decode(source)
                if samples is None:
                    continue
                end = start + len(samples)
                if end > len(track):
                    track = np.pad(track, (0, end - len(track)))
                track[start:end] += samples * keyframe.volume
        num_frames = -(-len(track) // audio.SAMPLES_PER_FRAME)
        track = np.pad(track, (0, num_frames * audio.SAMPLES_PER_FRAME - len(track)))
        return np.clip(np.rint(track), -32768, 32767).astype(np.int16)

    @staticmethod
    def _pick_event(keyframe: anim_encoder.AnimRobotAudio, rng: random.Random) -> int | None:
        """ Pick an event by probability. Probabilities that add up to less than 1 leave room for no sound. """
        event_ids = keyframe.audio_event_ids
        if not event_ids:
            return None
        # AnimRobotAudio wraps a probability that is not a list, e.g. the default (), in a list.
        probabilities = [float(p) for p in keyframe.probabilities[:len(event_ids)] if isinstance(p, (int, float))]
        # Events without a probability always play.
        probabilities += [1.0] * (len(event_ids) - len(probabilities))
        x = rng.random() * max(1.0, sum(probabilities))
        for event_id, probability in zip(event_ids, probabilities):
            if x < probability:
                return int(event_id)
            x -= probability
        return None
