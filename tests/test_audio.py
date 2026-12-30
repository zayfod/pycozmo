import os
import shutil
import struct
import subprocess
import tempfile
import wave
from typing import Any
from unittest.mock import patch

import numpy as np
import pytest

from pycozmo import Client
from pycozmo import audio
from pycozmo import protocol_encoder


def decode_sample(code: int) -> int:
    """ Decode an encoded sample to a signed DAC magnitude, as the robot does. """
    mantissa = code & 15
    exponent = (code >> 4) & 7
    magnitude = mantissa if exponent == 0 else (16 + mantissa) << (exponent - 1)
    return -magnitude if code & 128 else magnitude


class TestAudio:

    @staticmethod
    def synthesize(args: list[str], *, input: bytes, check: bool) -> None:
        assert args[:-1] == ["espeak-ng", "--stdin", "-b", "1", "-v", "de", "-w"]
        assert input == "Grüße; --help".encode("utf-8")
        assert check
        with wave.open(args[-1], "wb") as stream:
            stream.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            stream.writeframes(struct.pack("<h", 1000) * 2205)

    def test_say_text_queues_synthesized_pcm(self, cli: Client) -> None:
        with patch.object(shutil, "which", return_value="espeak-ng"), \
                patch.object(subprocess, "run", side_effect=self.synthesize):
            cli.say_text("Grüße; --help", voice="de")
        packets = list(cli.anim_controller.queue.audio_queue)
        assert len(packets) == 3
        assert all(packet is not None and any(packet.samples) for packet in packets)

    def test_speech_requires_espeak_ng(self) -> None:
        with patch.object(shutil, "which", return_value=None), pytest.raises(FileNotFoundError, match="espeak-ng"):
            audio.load_speech("Hello")

    def load_wav(self, samples: Any, rate: int, channels: int = 1) -> list[protocol_encoder.OutputAudio]:
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "test.wav")
            with wave.open(filename, "wb") as stream:
                stream.setnchannels(channels)
                stream.setsampwidth(2)
                stream.setframerate(rate)
                stream.writeframes(np.asarray(samples, dtype="<i2").tobytes())
            return audio.load_wav(filename)

    def test_encode_pcm_matches_encode_sample(self) -> None:
        pcm = np.arange(-32768, 32768, dtype=np.int16)
        encoded = b"".join(bytes(pkt.samples) for pkt in audio.encode_pcm(pcm))
        assert list(encoded[:len(pcm)]) == [audio.encode_sample(int(sample)) for sample in pcm]

    def test_encode_pcm_pads_last_packet(self) -> None:
        pkts = audio.encode_pcm(np.full(audio.SAMPLES_PER_FRAME + 1, 1000, dtype=np.int16))
        assert len(pkts) == 2
        assert pkts[1].samples[0] == audio.encode_sample(1000)
        assert not any(pkts[1].samples[1:])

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
            assert audio.encode_sample(sample) == expected

    def test_all_wire_magnitudes_round_trip(self) -> None:
        for code in range(256):
            encoded = audio.encode_sample(decode_sample(code) * 16)
            assert decode_sample(encoded) == decode_sample(code)

    def test_full_pcm_range_quantization(self) -> None:
        previous = -32768
        for sample in range(-32768, 32768):
            decoded = decode_sample(audio.encode_sample(sample)) * 16
            assert decoded >= previous
            assert abs(decoded) <= abs(sample)
            assert abs(decoded - sample) <= 1024
            previous = decoded

    def test_little_endian_and_tail_silence(self) -> None:
        packet = audio.bytes_to_cozmo(b"\x00\x01\x00\xff", 1, 1)
        assert packet[:2] == bytes([0x10, 0x90])
        assert packet[2:] == bytes(742)
        assert len(packet) == 744

    def test_stereo_is_mixed(self) -> None:
        # Equal/opposite channels cancel; selecting the left channel would fail.
        packet = audio.bytes_to_cozmo(struct.pack("<4h", 1000, -1000, 32767, 32767), 1, 2)
        assert packet[:2] == bytes([0, 0x7f])
        packets = self.load_wav([[12000, -12000]] * 2205, 22050, channels=2)
        assert all(not any(packet.samples) for packet in packets)

    def test_one_second_is_thirty_packets_at_all_supported_rates(self) -> None:
        for rate in (22050, 22320, 48000):
            packets = self.load_wav(np.zeros(rate), rate)
            assert len(packets) == 30
            assert all(len(packet.samples) == 744 for packet in packets)
            assert all(not any(packet.samples) for packet in packets)

    def test_empty_and_partial_files(self) -> None:
        assert self.load_wav([], 22320) == []
        packets = self.load_wav([256] * 745, 22320)
        assert len(packets) == 2
        assert bytes(packets[1].samples) == bytes([0x10]) + bytes(743)

    def test_resampling_preserves_pitch_and_rejects_alias(self) -> None:
        for rate in (22050, 48000):
            t = np.arange(rate) / rate
            tone = 12000 * np.sin(2 * np.pi * 1000 * t)
            packets = self.load_wav(tone, rate)
            decoded = np.array([decode_sample(code) for packet in packets for code in packet.samples])
            spectrum = np.abs(np.fft.rfft(decoded))
            assert np.argmax(spectrum) == 1000
        t = np.arange(48000) / 48000
        high_tone = np.sin(2 * np.pi * 18000 * t)
        filtered = audio._resample(high_tone, 48000)[64:-64]
        assert np.sqrt(np.mean(filtered ** 2)) < 0.01

    def test_invalid_pcm_frames(self) -> None:
        for data, rate, channels in [(b"\0", 1, 1), (bytes(1490), 1, 1), (b"", 0, 1), (b"", 1, 0)]:
            with pytest.raises(ValueError):
                audio.bytes_to_cozmo(data, rate, channels)

    def test_unsupported_rate(self) -> None:
        with pytest.raises(ValueError):
            self.load_wav([0], 44100)
