# Acoustic link · two-device experiment

Send a discovered species number across a table, for instance to let a second camera print its own version of the same creature. The packet carries an ID from 1 to 237. There is no photo, identifying information, pairing or remote command channel. A valid ID alone should never start a print or write a discovery to flash. Confirm reception on the second device.

## Try it on phones

Serve `index.html` and `link.wasm` together over HTTPS. On the first phone tap **Listen**, allow microphone access and wait for the eight-second window. On the second choose an ID and tap **Send** once. Start about 30 cm apart on the same 2.0 / 2.4 kHz band. The receiving phone should report the sending phone's number. Swap roles. The silent test bypasses the mic, speaker and air entirely.

Use low volume, no headphones, away from ears and pets. Each tap sends one 520 ms burst, with peak digital level about −28 dBFS. Device volume and gain still determine sound pressure. Do not compensate for an unsuccessful test by turning the volume up. The receiver requests disabled voice processing. Mobile browsers can override it, resample, filter, block or suspend audio. The mic stops on a valid frame, Stop, page hide or timeout. Audio stays local. The preview uses ScriptProcessorNode for simple foreground testing in compatible browsers.

## Hardware evidence

* The [211646 board configuration](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/boards/vision-211646/board.h#L58-L76) and the [speaker](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/include/appotech/audio.h) and [mic](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/include/appotech/microphone.h) drivers support mono signed PCM16 at 8, 16 or 32 kHz. PD1000 uses 8 kHz cues and links only the speaker driver. This prototype is separate.
* At 32 kHz sampling, the Nyquist limit is 16 kHz. The 2.0 / 2.4 kHz and 12.0 / 12.4 kHz experiments both use audible frequencies. A [stock DAC selector table](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/research/audio.md#L80-L102) mentions 48 kHz. That table alone cannot establish 48 kHz recording or playback on this board. [Clock-dependent selectors](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/research/clock.md#L68-L83) need separate timing verification.
* True ultrasound at 20.4 / 20.8 kHz uses 48 kHz in this prototype. Even a 48 kHz browser context cannot establish end-to-end response. A positive decode could come from distortion or aliases. Validate the signal with an independent calibrated wideband microphone and verify both camera sample clocks before claiming ultrasound. No range, transducer response or hardware data rate was measured.

## Camera port plan

First build a RAM-only diagnostic with explicit send and listen controls. Start with one 32 kHz transmission per tap at 2 kHz. Play only when the camera is idle and use the minimum practical speaker level. Avoid the printer motor and mute UI cues during a test. Test the microphone and speaker separately against a known source and receiver, then try two actual cameras at 10, 30 and 100 cm in both directions. Count correct IDs, wrong IDs, misses and silence false positives. Compare 12 kHz before pursuing new sample clocks.

Use 32-byte aligned DDR. A 32 kHz transmission is 16,640 samples or 33,280 bytes within the 65,536-byte SDK transfer limit. Call `link_send` before `apx_audio_play`. Keep the buffer unchanged until playback ends. For receive, link `microphone.c`, call `link_init`, and alternate two 2,048-sample buffers with continuous capture and prompt rearming. Process only completed buffers, preserving the decoder across blocks. Feed PCM to `link_sample`. Stop after one frame or timeout and release the mic. This design adds 8 KiB for the two RX buffers. Non-overlapping send/listen modes could reuse the TX storage. Verify DMA continuity and frame timing on hardware. Check the first capture for a startup transient.

## Protocol and checks

Binary frequency-shift keying at 50 symbols/s. A frame has 20 ms of silence, sync byte D3, species byte, CRC-8 over the ID using polynomial 07 and initial value zero, then 20 ms silence. Bytes are MSB first. Each 20 ms symbol has a 1 ms ramp at both ends. The decoder compares the energy at both tones in 5 ms quadrature windows. Four staggered lanes look for at least three consistent votes per symbol. A short hold suppresses overlapping detections. No FFT, floating point or allocation is required. The CRC detects common errors and offers no sender authentication.

From this directory run

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined link.c test.c -o /tmp/pdlink
/tmp/pdlink
ZIG=/path/to/zig sh build.sh
node test.cjs
```

OpenRISC GCC with `-Os -mappotech -fno-delayed-branch` reported 2,524 bytes of code and constants in link.o before linking. Decoder state is 64 bytes. All five combinations decoded all 237 IDs in a deterministic synthetic channel with varying start phase, one-third gain, 2 ms echo, DC offset and uniform noise. A separate stress case added a duplicated or lost sample every 2,000 samples, a harsher disruption than smooth clock drift.

| Sample rate | Tone pair in kHz | Baseline correct | With sample slips |
| --- | --- | --- | --- |
| 32 kHz | 2.0 / 2.4 | 237 | 237 |
| 48 kHz | 2.0 / 2.4 | 237 | 237 |
| 32 kHz | 12.0 / 12.4 | 237 | 236 |
| 48 kHz | 12.0 / 12.4 | 237 | 237 |
| 48 kHz | 20.4 / 20.8 | 237 | 187 |

There were no wrong IDs in those trials. The tests rejected a mismatched CRC and 100 seconds of simulated random noise across the bands. The WebAssembly test also checked all 711 valid IDs at 48 kHz and a mocked send/receive cycle. These are digital tests only.
