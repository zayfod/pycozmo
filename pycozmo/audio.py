"""

Cozmo audio encoding. See docs/audio.md for the sample format and rate.

"""

import pathlib
import shutil
import struct
import subprocess
import tempfile
import time
import wave

import numpy as np

from .logger import logger
from . import protocol_encoder


__all__ = [
    "SAMPLES_PER_FRAME",
    "SAMPLE_RATE",

    "load_speech",
    "load_wav",
    "encode_pcm",
    "encode_sample",
]


#: Number of samples in an OutputAudio packet.
SAMPLES_PER_FRAME = 744
#: Audio sample rate - one OutputAudio packet per 30 Hz animation frame.
SAMPLE_RATE = 22320


def load_speech(text: str, *, voice: str = "en") -> list[protocol_encoder.OutputAudio]:
    """ Synthesize plain text with eSpeak NG and encode it for Cozmo. Requires espeak-ng on PATH. """
    executable = shutil.which("espeak-ng")
    if executable is None:
        raise FileNotFoundError("Text-to-speech requires espeak-ng on PATH.")
    with tempfile.TemporaryDirectory() as directory:
        filename = str(pathlib.Path(directory) / "speech.wav")
        subprocess.run([executable, "--stdin", "-b", "1", "-v", voice, "-w", filename],
                       input=text.encode("utf-8"), check=True)
        return load_wav(filename)


def load_wav(filename: str) -> list[protocol_encoder.OutputAudio]:
    """ Load a 16-bit WAVE file into a list of OutputAudio packets, mixing channels and resampling as needed. """

    start_time = time.perf_counter()

    with wave.open(filename, "r") as w:
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        if sampwidth != 2 or framerate not in (22050, SAMPLE_RATE, 48000):
            raise ValueError('Invalid audio format, only 16 bit samples are supported, ' +
                             'with 22050Hz, 22320Hz or 48000Hz frame rates.')

        channels = w.getnchannels()
        # WAVE PCM is little-endian. Mix channels in floating point, so that adding them cannot overflow.
        samples = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        mixed = samples.reshape(-1, channels).mean(axis=1)
        mixed = _resample(mixed, framerate)
        pcm = np.clip(np.rint(mixed), -32768, 32767).astype(np.int16)

    pkts = encode_pcm(pcm)

    logger.debug("Loaded WAVE file in {:.02f} s.".format(time.perf_counter() - start_time))

    return pkts


def encode_pcm(pcm: np.ndarray) -> list[protocol_encoder.OutputAudio]:
    """
    Encode mono 16-bit PCM at SAMPLE_RATE into OutputAudio packets, one per animation frame. The last packet is
    padded with silence.
    """
    samples = np.asarray(pcm, dtype=np.int32)
    # Vectorized encode_sample().
    magnitude = np.minimum(np.abs(samples), 32767) >> 4
    # frexp() gives the bit length of positive integers, and 0 for 0.
    exponent = np.maximum(0, np.frexp(magnitude)[1] - 4)
    mantissa = (magnitude >> np.maximum(0, exponent - 1)) & 0x0f
    sign = np.where((samples < 0) & (magnitude > 0), 0x80, 0)
    encoded = (sign | (exponent << 4) | mantissa).astype(np.uint8)
    pkts = []
    for offset in range(0, len(encoded), SAMPLES_PER_FRAME):
        frame = bytearray(SAMPLES_PER_FRAME)  # 0x00 is silence.
        chunk = encoded[offset:offset + SAMPLES_PER_FRAME]
        frame[:len(chunk)] = chunk.tobytes()
        pkts.append(protocol_encoder.OutputAudio(samples=frame))
    return pkts


def _resample(samples: np.ndarray, source_rate: int) -> np.ndarray:
    """
    Resample mono PCM to SAMPLE_RATE with a windowed sinc low-pass filter.

    A single time base is kept across the whole file, so packet boundaries do not introduce discontinuities.
    Blocks bound the filter memory.
    """
    if not len(samples) or source_rate == SAMPLE_RATE:
        return samples
    count = (len(samples) * SAMPLE_RATE + source_rate - 1) // source_rate
    output = np.empty(count)
    radius = 32
    cutoff = min(1.0, SAMPLE_RATE / source_rate)
    taps = np.arange(-radius + 1, radius + 1)
    for start in range(0, count, 4096):
        end = min(start + 4096, count)
        positions = np.arange(start, end) * (source_rate / SAMPLE_RATE)
        indices = np.floor(positions).astype(np.int64)[:, None] + taps
        distances = positions[:, None] - indices
        window = 0.5 + 0.5 * np.cos(np.pi * distances / radius)
        weights = cutoff * np.sinc(cutoff * distances) * window
        weights /= weights.sum(axis=1)[:, None]
        values = samples[np.clip(indices, 0, len(samples) - 1)]
        output[start:end] = (values * weights).sum(axis=1)
    return output


def bytes_to_cozmo(byte_string: bytes, rate_correction: int, channels: int) -> bytearray:
    """
    Encode up to 744 little-endian 16-bit PCM frames into an OutputAudio payload, padding with silence.

    Channels are mixed and every rate_correction-th frame is kept, without filtering. Use load_wav() for proper
    resampling.
    """
    if channels < 1 or rate_correction < 1:
        raise ValueError("channels and rate_correction must be positive.")
    if len(byte_string) % (2 * channels):
        raise ValueError("Incomplete PCM frame.")
    pcm = struct.unpack("<{}h".format(len(byte_string) // 2), byte_string)
    stride = channels * rate_correction
    if (len(pcm) + stride - 1) // stride > SAMPLES_PER_FRAME:
        raise ValueError("Too many samples for one OutputAudio packet.")
    out = bytearray(SAMPLES_PER_FRAME)  # 0x00 is silence.
    for i, offset in enumerate(range(0, len(pcm), stride)):
        sample = int(sum(pcm[offset:offset + channels]) / channels)
        out[i] = encode_sample(sample)
    return out


def encode_sample(sample: int) -> int:
    """
    Encode a signed 16-bit PCM sample for Cozmo's 12-bit DAC.

    The encoded byte has a sign bit, 3 exponent bits and 4 mantissa bits. Unlike G.711 u-law, there is no bias or
    complement. The magnitude is truncated toward zero.
    """
    magnitude = min(abs(int(sample)), 32767) >> 4
    exponent = max(0, magnitude.bit_length() - 4)
    mantissa = (magnitude >> max(0, exponent - 1)) & 0x0f
    sign = 0x80 if sample < 0 and magnitude else 0
    return sign | (exponent << 4) | mantissa
