# Communication between the controllers

The normal runtime path is:

```text
Phone / PyCozmo
    ↕ UDP + Cozmo reliable transport
ESP8266 Wi-Fi controller
    ↕ custom "I2SPI" link: ESP8266 I2S + DMA ↔ RTIP SPI + DMA
Kinetis K02 RTIP controller
    ↕ half-duplex UART, alternating head/body frames
nRF51822 body controller
```

The body is reached through the RTIP. Audio samples are decoded by the RTIP and written to its DAC; they do not
pass through the body UART.

## ESP8266 ↔ RTIP

"I2SPI" is an internal name for a custom framed serial link. It is not an I²C bus, and not an audio-only I²S
stream.

The ESP8266 separates ordinary commands from the animation stream and ESP8266-local commands. Ordinary commands are
forwarded to the RTIP through a small message queue that accepts at most 45 bytes per message, including the
message ID.

Audio does not use that queue. `OutputAudio` is buffered with the animation stream and its 744 samples go into a
separate audio buffer. The RTIP decodes the samples into its DAC. Display images have their own transfer path.

## RTIP ↔ body

The RTIP and the body share one half-duplex UART line and take turns: the RTIP sends a 56-byte frame starting with
ASCII `head`, and the body replies with a frame starting with `body` (80 bytes in firmware v2381). This is a framed
exchange, not a transparent forwarding of UDP packets.

Each frame carries fixed control and status fields plus a list of queued messages. Each message is a one-byte length
followed by the message ID and payload; a zero length ends the list.

Firmware updates may use other transfer modes.
