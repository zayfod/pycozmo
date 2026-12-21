

import os
import struct
import tempfile
import unittest
import wave
from typing import Any

import numpy as np

from pycozmo import audio, protocol_encoder


def decode_sample(code: int) -> int:
    """ Decode an encoded sample to a signed DAC magnitude, as the robot does. """
    mantissa = code & 15
    exponent = (code >> 4) & 7
    magnitude = mantissa if exponent == 0 else (16 + mantissa) << (exponent - 1)
    return -magnitude if code & 128 else magnitude


class TestAudio(unittest.TestCase):

    def load_wav(self, samples: Any, rate: int, channels: int = 1) -> list[protocol_encoder.OutputAudio]:
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "test.wav")
            with wave.open(filename, "wb") as stream:
                stream.setnchannels(channels)
                stream.setsampwidth(2)
                stream.setframerate(rate)
                stream.writeframes(np.asarray(samples, dtype="<i2").tobytes())
            return audio.load_wav(filename)

    def test_codec_vectors(self) -> None:
        # Includes silence, exponent boundaries, sign and full-scale PCM.
        vectors = [
            (0, 0x00), (15, 0x00), (-15, 0x00),
            (16, 0x01), (-16, 0x81), (240, 0x0f),
            (256, 0x10), (496, 0x1f), (512, 0x20),
            (1024, 0x30), (16384, 0x70), (32767, 0x7f),
            (-32768, 0xff),
        ]
        for sample, expected in vectors:
            self.assertEqual(audio.encode_sample(sample), expected)

    def test_all_wire_magnitudes_round_trip(self) -> None:
        for code in range(256):
            encoded = audio.encode_sample(decode_sample(code) * 16)
            self.assertEqual(decode_sample(encoded), decode_sample(code))

    def test_full_pcm_range_quantization(self) -> None:
        previous = -32768
        for sample in range(-32768, 32768):
            decoded = decode_sample(audio.encode_sample(sample)) * 16
            self.assertGreaterEqual(decoded, previous)
            self.assertLessEqual(abs(decoded), abs(sample))
            self.assertLessEqual(abs(decoded - sample), 1024)
            previous = decoded

    def test_little_endian_and_tail_silence(self) -> None:
        packet = audio.bytes_to_cozmo(b"\x00\x01\x00\xff", 1, 1)
        self.assertEqual(packet[:2], bytes([0x10, 0x90]))
        self.assertEqual(packet[2:], bytes(742))
        self.assertEqual(len(packet), 744)

    def test_stereo_is_mixed(self) -> None:
        # Equal/opposite channels cancel; selecting the left channel would fail.
        packet = audio.bytes_to_cozmo(struct.pack("<4h", 1000, -1000, 32767, 32767), 1, 2)
        self.assertEqual(packet[:2], bytes([0, 0x7f]))
        packets = self.load_wav([[12000, -12000]] * 2205, 22050, channels=2)
        self.assertTrue(all(not any(packet.samples) for packet in packets))

    def test_one_second_is_thirty_packets_at_all_supported_rates(self) -> None:
        for rate in (22050, 22320, 48000):
            packets = self.load_wav(np.zeros(rate), rate)
            self.assertEqual(len(packets), 30)
            self.assertTrue(all(len(packet.samples) == 744 for packet in packets))
            self.assertTrue(all(not any(packet.samples) for packet in packets))

    def test_empty_and_partial_files(self) -> None:
        self.assertEqual(self.load_wav([], 22320), [])
        packets = self.load_wav([256] * 745, 22320)
        self.assertEqual(len(packets), 2)
        self.assertEqual(bytes(packets[1].samples), bytes([0x10]) + bytes(743))

    def test_resampling_preserves_pitch_and_rejects_alias(self) -> None:
        for rate in (22050, 48000):
            t = np.arange(rate) / rate
            tone = 12000 * np.sin(2 * np.pi * 1000 * t)
            packets = self.load_wav(tone, rate)
            decoded = np.array([decode_sample(code) for packet in packets for code in packet.samples])
            spectrum = np.abs(np.fft.rfft(decoded))
            self.assertEqual(np.argmax(spectrum), 1000)
        t = np.arange(48000) / 48000
        high_tone = np.sin(2 * np.pi * 18000 * t)
        filtered = audio._resample(high_tone, 48000)[64:-64]
        self.assertLess(np.sqrt(np.mean(filtered ** 2)), 0.01)

    def test_invalid_pcm_frames(self) -> None:
        for data, rate, channels in [(b"\0", 1, 1), (bytes(1490), 1, 1), (b"", 0, 1), (b"", 1, 0)]:
            with self.assertRaises(ValueError):
                audio.bytes_to_cozmo(data, rate, channels)

    def test_unsupported_rate(self) -> None:
        with self.assertRaises(ValueError):
            self.load_wav([0], 44100)
