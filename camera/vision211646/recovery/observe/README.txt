PD1000 • USB observer v2 • macOS with Python 3

Use the original operating system on an idle, charged 211646. Wait until
any previous transfer, print or other operation has finished before
shutting down and disconnecting. Remove the card only with power off.
Leave other USB devices alone during the test.

1. With the camera disconnected, open Observe.command. Or in Terminal
   inside this folder run python3 -IB observe.py. No sudo is required.
2. Wait for CONNECT NOW. Plug in using the same data cable and Mac port.
   Turn on normally if needed. No special button presses.
3. Leave the camera connected for 30 seconds. Note whether its own
   screen shows webcam mode. The script does not use a video stream.
4. Save the baseline counts, added / removed lines and final sample
   counts. Check for unrelated USB IDs before sharing the lines.
   You do not need to send the Mac's registry or any images.

The tool reads two snapshots of the macOS registry at different rates.
USB polls the IOUSB tree. Service checks IOUSBHostDevice entries and
looks for video class interfaces when exposed by macOS. One physical
device can appear in both. The labels only describe cached properties.
A new numerical ID could belong to any device added during the test.
No serial numbers, registry locations or arbitrary names are printed.

If nothing changes even though the camera shows webcam mode, try once
with a known working USB data accessory in place of the camera to
check the observer. No SD card, flasher or firmware is required.

This does not open a USB device, send camera commands, request a
password, contact the network, or program anything. macOS itself
enumerates devices normally. The pass is inconclusive if no changes
appear. A short-lived event can fall between samples. A 1908:3319
descriptor is shared between SDK and ROM. Even a loader label cannot
prove recovery from damaged startup code with working stock flash.
