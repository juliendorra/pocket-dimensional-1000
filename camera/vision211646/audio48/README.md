# 211646 audio clock probe

RAM build `94e96d17d9dcfaff` tests whether each digital audio path sustains 48,000 mono PCM samples/s. No physical result yet. Use a charged 211646 and the normal stock USB launch with a compatible backed-up card, volumes unmounted. Keep the card and cable in place. Press SHUTTER once when ready for brief microphone capture. M changes language. Photograph the four result rows after the test. Hold POWER for three seconds when idle and unplug after shutdown.

## Evidence and hypothesis

Both supplied 2 MiB flash reads and the public 211646 stock dump contain the same 11 little-endian 32-bit words at offset `0x6d4d0`. The words are 48000, 44100, 32000, 0, 24000, 22050, 16000, 0, 12000, 11025, 8000. This agrees with the [SDK audio selector table](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/research/audio.md#sample-rates-and-format). Table entries alone cannot establish operating rates. The [clock profiles](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/research/clock.md#peripheral-timing) and [mic notes](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/research/microphone.md) describe the timing evidence from the SDK.

| Clock | DAC selector | Mic control | Digital rate |
|---|---|---|---|
| 96 MHz | 0 | 0x00074000 | 32 kHz SDK profile |
| 144 MHz | 2 | 0x000b4000 | 32 kHz SDK profile |
| 144 MHz | 0 | 0x00074000 | 48 kHz hypothesis |

The shared audio divider stays at 0xb. The SDK's 96 MHz 32 kHz pair should scale by 144/96 if the clocks follow the measured relationships. At 144 MHz the observed 16 and 32 kHz mic controls imply counts of 24 and 12. Count 8 predicts 48 kHz. Undocumented filter or divider behavior may invalidate this prediction. No CPU overclock or custom PLL transition is involved.

## Method and limitations

After an explicit press, a clock readback check and mute, the probe plays zero samples at zero gain and then briefly captures the microphone in RAM. The display reports the speaker path (DAC) and microphone (MIC) separately. Each tries 32 kHz three times before trying 48 kHz three times. Each transfer uses 16,384 samples. Rate is estimated from completion ticks against the SDK's nominal 32,768 Hz reference. All three observations must lie within ±2% of the target, a screening tolerance chosen for this experiment. A failed baseline skips that path's 48 kHz row. A dash indicates a skipped row. The SDK retains its DMA limits and timeouts.

ERR 4 indicates a startup timeout. ERR 14 indicates a completion timeout. ERR 20 indicates too many untouched sentinel samples. ERR 21 indicates missing timing. ERR 22 indicates clock or audio setup failure. Other errors below 10 are driver startup errors and 10–19 are driver completion errors. Capture checks the sentinel and clears the working buffer after each trial. No sound is saved or transmitted. The bounded receiver and SDK information operation remain available. No sensor, printer, SD or flash driver is linked.

The stock emulator code for the DAC at 144 MHz defaults selector 0 to 16 kHz, and the microphone ready bit is unmodelled. In a run with the pinned emulator core the measured 32 kHz DAC row was 32000 / 31995 / 31995. The other rows gave ERR 14 / ERR 4 / skipped as expected. No SPI flash bytes or print strobes occurred. The printer trace reported the inherited PA9 level high, with PB6 supply off throughout. Host tests inject timing to exercise success, wrong-rate, partial-transfer, timeout and wrong-clock cases. These checks cannot establish the converter rate on silicon.

Even if both paths pass, the speaker, microphone, amplifier and filters may attenuate the 20.4 / 20.8 kHz band. The next measurement needs an independently verified wideband source and receiver to check each path and exclude aliases and distortion before claiming ultrasound. See the [link experiment](../../../lab/acoustic/README.md).

## Reproduce

From camera/vision211646 with the same dependencies as the landscape RAM build and the extracted validated PD1000-USB Mac launcher template, run

```sh
python3 recovery/build.py "$VPC" "$PREFIX" --audio-clock
sh audio48/test.sh
python3 audio48/package_mac.py "$TEMPLATE" "$VPC" /tmp/PD1000-Audio48-Mac.zip
```

The build only patches the exported SDK under out/audio48. The package script checks the template checksums, updates the build binding and runs the local dry run before creating a zip. No camera or USB access is required to build.

## Mac and camera link

Build `2c1dd6ce444a8ded` adds [an offline Web Audio bench](../../../lab/acoustic/mac/bench.html) and a half-duplex RAM test to the muted probe. The previous timing-only package cannot exchange sound. Open Acoustic.html in Chrome on the Mac and select the Mac's built-in speaker and microphone. Low volume only, no headphones, away from ears and pets. Keep the tab visible. The page uses a local WebAssembly module, requests unprocessed mono audio and displays the input name and reported rate when available. Hardware or browser filtering may remain active. No audio is uploaded or saved. The default macOS output is used.

1. Click Test Mac. The Mac listens for its own packets, a combined speaker and microphone control. It cannot isolate either component.
2. Launch the RAM test from the included Mac folder as described in README.txt. Press SHUTTER once to measure both clocks, then once more to open Link. DOWN listens for eight seconds. Click Send on the Mac immediately after pressing DOWN. Photograph the camera scores.
3. Click Listen on the Mac. As soon as it says Listening, press UP on the camera. Save a screenshot of the Mac scores. BACK stops a running camera test. Hold POWER for three seconds when idle. Do not disconnect during a transfer.

Each direction uses the highest rate that passed for that path. An invalid 32 kHz baseline disables that direction. At 32 kHz the camera skips the ultrasonic band, so disregard the Mac's third column when receiving from a 32 kHz transmitter. A 48 kHz run sends nine packets with three distinct known IDs per band in ascending frequency order. The score counts each ID once per band after CRC validation. The speaker code sets 20 percent gain with a digital peak below 0.04 full scale. Neither value measures sound pressure. Do not increase volume after a miss.

Compare the two directions with the Mac control at the same distance and orientation. A miss belongs to the whole path and is not proof of a particular component's failure. Repeat with a second camera or a calibrated wideband reference before drawing conclusions about ultrasound. No dispatch from received data to camera functions exists.

From camera/vision211646 use the original validated USB template, a Zig compiler and the same VPC and PREFIX as above.

```sh
python3 recovery/build.py "$VPC" "$PREFIX" --audio-link
sh ../../lab/acoustic/mac/build.sh
sh audio48/check_link.sh
python3 audio48/package_mac.py "$TEMPLATE" "$VPC" /tmp/PD1000-Acoustic-Mac.zip --link
```

The optional argument to check_link.sh is the emulator's WAV for a test starting with a 32 kHz DAC pass and 48 kHz DAC timeout, followed by SHUTTER then UP. The WAV header uses the initial idle rate. In this specific fixture only the 32 kHz fallback produces nonzero samples. The test resamples that section from 32 to 48 kHz. The camera model feeds mocked Mac output to the firmware receiver in 250 ms blocks and checks each transmitted packet against the Mac waveform.

## Compare the camera decoders on one capture

RAM build `792cca214d05a8a5` retains the stock microphone preset and 20 percent speaker setting. At a fixed distance, press DOWN and keep the Mac silent for an eight-second baseline. Photograph the results. Press DOWN again and click A in Acoustic.html. Leave the volume low, use built-in speakers, avoid headphones, ears and pets. Photograph the result. Optionally repeat with B, which reverses the order. Both omit the 20 kHz pair. The full Send button includes all three bands.

The camera lists the bands by their lower tone, rounded to whole kHz. V1 and V2 count distinct expected IDs with the correct sync and CRC from the very same samples. V1 requires three of four 5 ms votes on every symbol. V2 sums the quadrature vectors across the full 20 ms symbol with four staggered start times. It accepts a candidate when at least 19 of 24 symbols meet the amplitude and separation thresholds and all decoded bits form a valid frame. No bit correction or substitution. V2 can be more vulnerable to clock offsets because the longer window is more frequency selective.

PEAKS lists the largest estimated magnitudes for each of the two carriers over the entire run, in approximate PCM counts. Peaks need not be simultaneous and can be caused by transients. NEAR LIMIT counts samples with absolute value at least 32760. This can flag overload in the digitized signal. A zero count cannot exclude distortion earlier in the path. Compare against the silent run. These values do not measure sound pressure. The stock emulator lacks mic input, so real-time reception still needs physical validation.
