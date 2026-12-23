# Single-slot recovery · 211646

See the [illustrated RC1 reference](permanent/RC1.pdf) and [engineering review](PERMANENT.md) for the later third stage. This page documents the earlier RAM trials.

See the [new RAM launcher](dock/README.md) for executable WebUSB uploads and the [permanent plan](PERMANENT.md) for the remaining hardware gates.

**Original USB rehearsal.** This package boots the 237-species game in RAM. It has no persistent installer and no independent boot stage. The owner confirmed a full WebUSB transfer and matching CRC32 on a physical 211646 from macOS using RAM build `1b597339d5cc6da1`. This tested a running receiver with its own build. Later RAM trials also exercised a missing game. Cold recovery on hardware is still unverified. A power cycle returns to the factory firmware. No factory firmware files or USB credentials belong in the repository.

## Try the connection

On a Mac, Chrome or Edge can run the included PD1000-USB.html offline. Simulate offline uses the same receiver compiled to WebAssembly. This checks the package and the protocol without opening a USB device.

For a real transfer test, start the paired RAM build with Launch.command. The existing factory entry path still needs an accepted, backed-up FAT32 card each time the camera powers up. Unmount its volumes and keep the cable connected. Do not remove the card while powered. Hold SHUTTER as the RAM image starts for the USB TEST screen. Release it once the screen appears. Without that gesture the game runs, and the same check works while idle in the viewfinder. Avoid printing during the test.

Open PD1000-USB.html and choose Test with camera. Select JT5295 SDK Debug. The page checks the specific vendor interface and build, issues a new random challenge and streams the built-in package. The camera checks length, offset and CRC32 and discards the data. In USB TEST it should show CRC OK. The page must also report USB transfer verified. After a timeout wait until idle and start again. Hold POWER for three seconds when idle to leave. No flash write, reset to ROM, mount or card command comes from the page.

Factory mass storage, webcam and BLDR do not have this receiver. The SDK and BLDR share a VID and PID. Interface class, protocol, board, build and fresh response all matter. A generic browser cannot take over a protected USB mass storage interface. This is why the proposal keeps a USB vendor endpoint in the independent recovery stage.

## What protects the test

* The packaging step verifies ELF and both segment hashes, fixed addresses and bounds. It disassembles the ELF, checks calls from main to poll to apx_debug_poll to dispatch to pd_receiver, and compares those instructions to the linked bytes in the actual game segment. It rejects a missing receiver and common SPI write symbols. The packaging check targets this compiler and layout. Any change to the call pattern needs review.
* The only browser payload is bundled. The page checks the exact file length, board, protocol, build, receiver marker and pinned SHA-256 before sending. A marker alone is insufficient. Neither a hash stored next to its payload nor a USB challenge authenticates a release against a malicious replacement page. Obtain the tool from a trusted source. CRC32 only detects transmission errors.
* Trial op 16 has four commands, HELLO, BEGIN, DATA and END. It accepts a session cookie, a declared size up to 1 MiB, strictly ordered chunks of at most 4,088 bytes and a final checksum. No host-chosen physical address is accepted. Stream errors cancel the session. USB reset or timeout clears partial state. The paired experimental SDK keeps INFO, LOG and the existing developer return-to-ROM request. The browser only uses INFO and op 16. The normal raw memory and peripheral dispatch paths are omitted.
* The sender and receiver in this paired check have the same build. A future upgrade from X to Y must negotiate the old receiver's protocol separately from the candidate's identity. It must test Y's own reply before any erase. Static checks do not prove that the candidate will start. The present tool never executes the received candidate.

## Target with one application slot

1. Preserve the board-specific memory bootstrap. Install a small, independent USB updater before the game. Keep both out of every routine erase range, including at the underlying flash driver. The updater must receive only typed, authenticated game packages and must never expose the general SDK debugger. Validate boundaries on the device even if a browser has already checked them. Physically confirm installation on camera.
2. Start the updater without a card when SHUTTER is held, the application fails validation or the last trial is unconfirmed. Keep the printer off. Never depend on the display or sensor for USB availability. Prove a separate hardware recovery route before the first installation. A fault in the bootstrap is outside the protection of this design.
3. Save a verified copy of the previous release on the Mac. Stage the new game in RAM, validate board, signature, receiver version, segment ranges and full bytes, and ask that game to answer a fresh WebUSB challenge. Reset to the independent updater before programming. The exact candidate tested in RAM must be bound to the proposed installation. Do not accept a replacement file after the trial.
4. Invalidate the existing game receipt and verify it before any game erase. Write only the single game slot. Verify full readback before publishing the candidate descriptor. A new generation must bind metadata to the precise image. No usable descriptor means USB recovery. Independently validate the full game on every boot.
5. Persist ATTEMPTED and verify it before the first jump. An interrupted attempt, watchdog reset or missing handshake returns to USB. Commit CONFIRMED only after the new game answers the host over USB and the host acknowledges that exact trial. Use separate erase domains for transactional boot metadata and collection records. Plan for torn erases as well as torn programming.
6. Retry or restore the previous release from the Mac after a failure. One slot saves space but cannot promise offline rollback. No physical addresses or sector sizes for a permanent install have been assigned. A definitive layout depends on the real bootstrap, controller and flash qualification.

The boot.h model expresses only the route decision. gate.h calls it with a known-good RAM state to exercise SHUTTER in the current game. No persistent descriptor, watchdog trial or update command is installed. It cannot rescue an erased game by itself.

## Reproduce

From this directory use the upstream repositories and toolchain described in ../landscape. Supply VPC, PREFIX, ZIG, OUT and LAUNCHER for your local paths. OUT is a temporary output directory. LAUNCHER contains the original unmodified Mac package sources used by package_mac.py.

```sh
python3 build.py "$VPC" "$PREFIX"
ZIG="$ZIG" python3 package_trial.py "$OUT" "$PREFIX/bin/or1k-appotech-elf-objdump"
node test.cjs "$OUT"
cc -std=c11 -Wall -Wextra -Werror test_boot.c -o "$OUT/check-policy"
"$OUT/check-policy"
python3 ../landscape/package_mac.py "$LAUNCHER" "$OUT/PD1000-WebUSB-Mac.zip" rehearsal "$OUT/PD1000-USB.html"
```

The test suite checks the browser framing with a fake USB interface and the C receiver compiled for WebAssembly. It rejects mismatched hardware, BLDR, wrong build, absent marker, stale reply, incorrect offset, corrupted packet, truncation and bad checksum. A fresh session must work after every interrupted test. The browser test can use a temporary localhost web server in OUT if the browser blocks local files.

## Standalone receiver

For a separate **RAM-only missing-game rehearsal**, append `--standalone` to both build.py and package_trial.py above. Use a separate OUT directory. Pass `standalone` to package_mac.py in place of `rehearsal`. The two packages have different build IDs. Use the HTML included with the matching launcher.

Only main and SDK boot stubs are linked as application objects. The pinned panel and button helpers are reused. The receiver starts unconditionally, with no SHUTTER gesture, application check, game, printer, sensor, SD driver or flash writer. The standalone command interface accepts INFO and the bounded trial operation. It discards the received bytes. The owner confirmed this transfer on hardware with build `79652fd14ec17bab` (CRC32 A93ADF79). Stock startup still needs a compatible card. It cannot boot or repair a damaged flash.

## Cold-start work

See [the first cold-stage prototype](cold/README.md) for the emulator-only SPI branch and direct terminal RAM recovery. The earlier standalone receiver and WebUSB rehearsal still do not install anything. The Mac 720 package adds Recover.command for a real cooperative handoff test. The stage and a physical flash installer are separate pieces of work.
