# Audio encoding and playback

`OutputAudio` (`0x8e`) carries 744 mono samples, one packet per 30 Hz animation frame. This gives a sample rate of
**22,320 Hz**. `OutputSilence` (`0x8f`) advances the same timeline without samples.

## Sample encoding

Each sample is one byte with a custom compander. It resembles G.711 µ-law, but has no bias and no bitwise complement.

```text
bit  7     sign, 1 for negative
bits 6-4   exponent e
bits 3-0   mantissa m

magnitude = m                       if e == 0
            (16 + m) << (e - 1)     otherwise
```

The robot adds the signed magnitude to 2047 for its 12-bit DAC and then applies the volume. `0x00` and `0x80` are
silence, and `0x7f` / `0xff` are +1984 / −1984.

PyCozmo encodes signed 16-bit PCM by dividing the magnitude by 16, choosing the exponent and truncating the mantissa.
The last packet is padded with `0x00`.

## WAVE input

`Client.play_audio()` accepts 16-bit WAVE files at 22,050, 22,320 or 48,000 Hz. Channels are mixed to mono, and the
audio is resampled to 22,320 Hz with a windowed sinc filter before it is split into packets.

## Playback

Audio is sent only while animations are enabled. While they are disabled, queued audio is kept.

`EvtAudioCompleted` means that the local audio queue has drained, not that the robot has finished playing. The robot
buffers several frames before it starts playing, so some latency is expected.

See [controller communication](controller_communication.md) for how audio reaches the robot's DAC.
