# PD1000 cold boot 01 · emulator prototype

This is a development build for Vision Print Camera 211646. There is no physical installer. Do not copy this image onto a camera or a memory card. The Mac RAM test is separate.

## What runs

The 211646 BLDR reads the unchanged header, initializes memory and loads 994 sectors into DDR starting at 0x02000000. Disassembly of the SRAM bootstrap (flash 0x528–0x530) shows a call to **0x02000418**. The first experiment incorrectly treated the load address as the entry point and faulted. The corrected image takes a branch at flash 0x2618 to the independent stage at 0x12618, in memory at 0x02010418. The console trace confirms both PCs. The branch lies in the same 4 KiB sector as the tail of the bootstrap. Keeping the original bootstrap bytes in a file does not establish a safe hardware write procedure.

The first stage uses the pinned SDK SPI startup, saved ROM stack, clock setup, power-domain code and watchdog. SHUTTER in the two-second recovery window sends control to the built-in ROM loader, before the game, screen and printer. Because POWER and SHUTTER share the ladder, release POWER before holding SHUTTER. The intended target is BLDR v1.00, at 0x0010385c, with its saved stack and the 96 MHz clock. The emulator observes that PC and stack. It cannot confirm enumeration, cable timing, reset dispatch, real strap behavior or physical USB traffic.

The simulation uses a single metadata sector at 0x1f000 and one game slot at 0x20000..0x7dfff inside the original load window. This first experiment uses 376 KiB for the game. It does not divide the whole NOR in half or reserve a second game. Expanding beyond this window will need a separate loader. The stage checks the record CRC, board, version, confirmed state, segment lengths, payload CRC and receiver marker. CRC detects accidental damage. It does not authenticate a publisher or prove the game can respond. The emulator creates a simulated confirmed record. The stage never publishes one or writes the NOR. It sends invalid, incomplete and attempted records to the ROM. A valid but hanging game still needs manual SHUTTER at startup.

On a valid launch the stage sets only the printer idle levels required by the game (stock 0x0204a9dc). Without that setup the game correctly refused printing because PB5 was low. The SDK trampoline clears the six fixed memory windows and copies the two segments to known destinations. It restores the loader clock and stack for the RAM game. No SPI writer, SD driver, trace writer or printer driver is linked in the first stage.

## Test on the Mac today

Use the paired 736 Mac package. Launch.command uses the existing factory path with one backed-up, compatible card, its volumes unmounted. Keep the card and cable in place. At an idle viewfinder or USB TEST, close WebUSB and run Recover.command. It requests a cooperative ROM handoff, checks the USB port, loader descriptors and BootROM bytes, transfers the same RAM image with readback, and checks its board and build over USB. Success is **RECOVERY VERIFIED IN RAM** followed by the build ID. If this fails, keep the output for diagnosis. Never interrupt a transfer.

This establishes the cooperative route only. The direct terminal mode for a waiting cold stage is separate. It requires the paired stage's first KiB in DDR and the matching BootROM. Both routes target RAM exclusively. Neither operation proves that a damaged bootstrap is recoverable.

## Before the first permanent installation

* Retain two identical private 2 MiB backups and the BootROM dump. We verified the two supplied dumps match. They differ from the public emulator fixture in two sectors, 0x1f8000 and 0x1f9000. Never restore the public fixture to this camera.
* Verify independent recovery on the actual board. A working stock USB command, or a button handled by a working stage, cannot rescue damaged startup code. A technician can identify the exact chip, voltage and isolation requirements, read the isolated NOR twice with an external programmer, compare with the current USB dump, then program and verify a spare compatible chip and confirm it boots in an identical test board. A later factory save may change settings, so establish a fresh comparison baseline. Do not short pins or erase the only working chip to test it.
* The alternative is a documented forced-ROM entry that works without executing the NOR. Prove a matching loader and read-only capture on the actual board without a card before relying on it. No such entry has been verified here.
* There is no qualified write/restore backend for JEDEC 856015 here. Retain the upstream 5E4015 write guard. Complete authenticated updates, transactional trial/confirmation, board-specific readback and interrupted first-install tests on a spare before approving any real install.

## Reproduce from the source repository

Build the paired RAM game following ../README.md. Supply a clone with the commits pinned in ../../landscape/build.py, the AppoTech toolchain, rustc, a public 211646 BootROM and a synthetic textured 640 × 480 PGM (the supplied test scene). Commands run from this directory.

    python3 stage.py "$VPC" "$PREFIX"
    python3 bench.py "$VPC"
    python3 check.py "$ROM" "$SCENE"
    python3 package.py "$PAIRED_MAC_ZIP" "$OUTPUT_ZIP"
    python3 test_terminal.py "$UNPACKED_OUTPUT_FOLDER"

bench.py builds a scratch emulator from the same upstream revision. It uses 856015 as the emulated ID, logs entry PCs and delegates I2C command writes to the existing bench sensor model. Stock mode otherwise consumes the commands before the capture model sees them. The program under test is unchanged. The emulated SPI entry bypasses the undumped reset dispatch. The terminal checks use a memory model, no USB device.

## Stage.command · two RAM routes with the game absent

From idle RAM build d4cc6404a45b9fd9 or the paired build, close WebUSB and run Stage.command directly. Keep the USB port, cable and card unchanged. Leave buttons released until Terminal shows TAP SHUTTER ONCE. Press and release normally within 15 seconds. The RAM probe detects release, so there is no timed release prompt. Wait for BOTH STAGE ROUTES VERIFIED IN RAM and the paired game ID. A missed key restores the game and reports an incomplete test. Keep any error message. Avoid interrupting any transfer.

The first game only requests ROM entry. After checking the port and ROM, the Mac clears both game segment windows, loads the 13,856-byte RAM probe and verifies every write. It clears the result before each run. Each trip back to the ROM checks the USB port, loader and ROM again, then reads a result containing the reason, its complement, a marker and board number. The second test exercises SHUTTER before fallback. Only a successful USB reply from the reloaded game completes the test.

The probe uses USB startup, a two-second missing-game window and a separate 20-second tap window with up to five seconds for release, an empty RAM descriptor and the cold stage validation code. It omits the game launch path and printer setup. This exercises the decision and the handoff from initialized DDR. It does not test the physical reset vector, bootstrap, NOR programming or recovery from a damaged startup sector. The permanent goal is an independent stage and a single replaceable game, with the previous image on the Mac and cardless USB rescue even if no game runs.

Before package.py, run these additional commands after the cold build and bench build.

    python3 stage_ram.py "$VPC" "$PREFIX"
    python3 check_ram.py "$VPC"

The bench root needs dumps/bootrom.bin and dumps/stock-flash.bin. Run test_terminal.py against the unpacked Mac folder.

## WebUSB cold-start variant

This **emulator-only** variant keeps the first 0x2200 bytes of the public stock fixture, including the complete memory bootstrap. The same application branch leads to a 16,136-byte selector. It can start the default game or the existing 52,324-byte WebUSB launcher 98dbf0ba574e6716. All target addresses and the launcher SHA-256 digest are compiled into the selector. No physical NOR installer is included.

* With a valid confirmed descriptor and no key, start the default Pocket Dimensional game.
* After releasing POWER, tap SHUTTER during the two-second startup window. The selector skips the game and starts WebUSB. No hold or release cue is needed. A missing, incomplete or damaged game also selects WebUSB.
* Tap BACK in that window to request the silicon USB loader independently of the WebUSB application. A failed launcher digest also selects the ROM when the launcher is requested. This route still requires an intact bootstrap and selector. It cannot rescue their destruction.
* At READY, the matching generated page can transfer a reviewed RAM application. The same launcher accepts exactly two pinned applications. It requires a separate shutter tap after HASH OK. A reboot restores the default choice.

The emulator layout reserves 0x18000 through 0x25fff for the launcher, 0x26000 through 0x26fff for the descriptor and 0x27000 through 0x7dfff for the default image. This leaves 348 KiB inside the factory load window for a default application. Persistent replacement still requires an extended loader, authenticated releases, a transactional writer and hardware qualification. The selector handles integrity, not publisher authentication. No durability claim follows from launching in the emulator.

Build the pinned games and WebUSB RAM launcher first. Use the existing instrumented cold bench described above. Run here with the public ROM and synthetic PGM scene.

```sh
python3 webusb.py "$VPC" "$PREFIX"
python3 check_webusb.py "$ROM" "$SCENE"
```

The stock emulator has no USB host. For the separate payload replay test, prepare the throwaway dock from ../dock/replay.py once in a clean workspace. Then run the following command.

```sh
python3 replay_webusb.py "$VPC" "$PREFIX" "$ROM" "$SCENE"
```

This harness supplies bytes to the replay launcher at its first entry, after the selector has finished. The receiver checks the payload and waits for a new SHUTTER press. The replay launcher ID differs from the real one. Only the non-replay cold-start tests use the exact matched WebUSB release. Both test directories are internal and must stay off hardware.

### First-install interruption model

After the WebUSB build, run `python3 check_first_install.py "$VPC" "$SCENE"`. This uses a temporary copy of the public emulator image. The intact control reaches 0x02010418 at about 48.5 ms. An erased shared sector and three partial entry words all miss that immediate handoff during the first 75 ms. An erased selector can still reach its entry address. A PC marker by itself does not establish a working receiver. A separate three-second intact control reaches the WebUSB build banner. The byte prefixes are examples only. Neither NOR programming physics nor reset fallback is emulated. The tests issue no hardware commands.

The [v2 loader and memory map](EXTENDED.md) supersede the original cold application size limit.
