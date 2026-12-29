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

## Animation sounds

Animation sounds are AudioKinetic WWise sounds from Cozmo's resources: soundbanks (`.bnk`) and WEM files (`.wem`),
which are RIFF WAVE files with WWise codecs. Cozmo uses two:

- WWise Vorbis (format `0xffff`), for most sounds.
- WWise IMA ADPCM (format `0x0002`). Each channel has 36-byte blocks: the first sample (int16), a step index, a
  reserved byte and 32 bytes of nibbles, low nibble first. Blocks give 64 samples; the last nibble is not used.
  Channels are interleaved by block.

WWise Vorbis is Vorbis without the Ogg container and the identification and comment headers. The setup header and the
audio packet headers are packed, and the codebooks are not in the files. Cozmo's files use the aoTuV 6.03 codebook set.
`pycozmo.audiokinetic.vorbis` rebuilds a standard Ogg Vorbis stream, following ww2ogg, and decodes it with libsndfile.

`pycozmo_resources download` downloads the codebooks from ww2ogg's repository, pinned to a commit and checked by
hash. `pycozmo_resources status` also checks the installed codebooks; rerun `pycozmo_resources download` to
replace invalid codebooks with a verified copy. Without them, WWise Vorbis sounds can't be decoded.

`pycozmo.audiokinetic.wem` decodes both formats.

### From events to sound files

Animation audio keyframes refer to WWise events by ID, with a probability for each, and a volume. An event's play
actions refer to sounds or containers in the soundbanks' `HIRC` chunk. Containers don't list their children; each sound
or container names its parent in its node base parameters, also across soundbanks. A sound refers to a WEM file, either
a file of its own in `cozmo_resources/sound` or one embedded in a soundbank's `DATA` chunk.

`pycozmo.audiokinetic.resolver.EventResolver` follows this hierarchy. Random/sequence and switch containers play one
of their children, and layer containers play all of them together. WWise picks by container settings and game state,
which are not modelled: callers pick at random. 357 of the 380 events used by the stock animations resolve.

`pycozmo.anim_audio.AnimAudioMixer` picks events and alternatives at random, decodes the sounds, resamples them to
22,320 Hz and mixes them at their trigger times. Each 744-sample block of the result belongs to one animation frame.
No external decoder is needed, but most sounds need the downloaded WWise Vorbis codebooks.

## Playback

`Client.play_anim()` mixes the clip's sounds each time it plays it, so random picks differ, and sends one
`OutputAudio` packet with each animation frame. The animation lasts until its sound ends.

Audio is sent only while animations are enabled. While they are disabled, queued audio is kept.

`EvtAudioCompleted` means that the local audio queue has drained, not that the robot has finished playing. The robot
buffers several frames before it starts playing, so some latency is expected.

See [controller communication](controller_communication.md) for how audio reaches the robot's DAC.
