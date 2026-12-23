# PD1000 permanent firmware RC1

**Experimental firmware for one 211646 with 856015 NOR.** The one-time Mac installer can permanently disable the camera. The owner reports a successful first install and a working [Hunt 2 update](../PERMANENT.md#cold-start-and-hunt-2). Interrupted installation and restoration remain unverified. No routine app update needs to change the factory bootstrap or recovery program.

## What the camera will do

After commissioning, power on to run the installed application. For updates, release POWER and tap SHUTTER in the two-second startup window. If the application record is missing or fails validation, the independent updater starts automatically. BACK during that window requests the ROM loader. A valid but hung application needs a power cycle and manual SHUTTER. If the updater itself is damaged, requesting recovery falls back to the ROM loader when the selector is still intact.

The first installer replaces parts of the factory application. It keeps the original startup header and bootstrap bytes, saves the affected application sectors in RAM and builds the independent recovery program before changing the entry. It does not install a game. The first restart should land on READY. No game code is needed for subsequent WebUSB installs.

### Startup and WebUSB

With a compatible game running, connect USB and open the [public updater](https://pd1000-update.juliendorra.chatgpt.site) in desktop Chrome or Edge. From the live viewfinder, click **Check camera**, select the game, then **Change game**. Keep the cable plugged in. The page tries to reconnect automatically. If the camera shows **PD1000 WEBUSB UPDATE** and **READY** while the page is still waiting, click **Reconnect camera** and select **JT5295 SDK Debug**. Choose a game and send it. Compare both codes on the camera before pressing SHUTTER to install. Wait for **VERIFIED RESTART** before switching off. Entering the updater alone leaves the current installation intact.

**Browser permission.** After a successful switch request the page watches for up to eight seconds using WebUSB connection events and `getDevices()`. This API lists only devices the site can already access. The game and RC1 have no USB serial, so Chrome may revoke the grant on detach. Only a user gesture can open the chooser again. The manual option is available throughout the search.

Automatic selection requires one matching camera before the switch, a fresh device handle with the updater product name and a valid APXD INFO response for the expected board, protocol and RC1 build. The page rechecks that only that device remains visible. This does not prove physical identity between USB sessions. Connect one camera at a time. No package is sent on reconnect.

**Older games or a failed switch.** Use manual startup. With the camera off, turn it on, release POWER and immediately tap SHUTTER during the selector’s two-second window while the display is still dark. Check for **PD1000 WEBUSB UPDATE** and **READY**. On a normal boot, Hunt shows the Pocket Dimensional 1000 title while the sensor starts. Once the title appears, the startup window has closed.

**RC1 handoff.** The installed release build keeps the bounded receiver marker and advertises `return_to_updater` in APXD INFO. The page checks the known game build and capability twice. Operation 16 command 5 takes a nonzero 32-bit challenge and the exact 16 ASCII bytes of the running build ID. It accepts no address or executable data. The build ID and challenge correlate requests. They do not authenticate the host. A USB host with permission can request a return while idle. Writing a replacement still requires confirmation at the camera.

The only accepted target is RC1 `51bd03acc6aec954`. The loader already copied its two segments into DDR starting at 0x02015600. The game checks SHA-256 over all 57,548 bytes before acknowledging. It only opens the command window at the viewfinder or a sensor failure, with printer supply, strobe and motor phases inactive. After the USB reply drains, it stops capture, shuts down peripherals, detaches USB and runs the SDK trampoline outside the game windows. The trampoline rebuilds those windows and starts RC1. No SD card, loader rewrite or BootROM command is involved. The browser requires a fresh identity check before enabling game transfer. A different recovery layout needs separate validation.

Older games and the separate RAM rehearsal can show **PD1000 USB TEST** after a late SHUTTER hold. This test checks a stream checksum and discards the bytes. RAM ONLY describes the test, even when Hunt launched from flash. When idle, hold POWER for three seconds to turn off and try the earlier gesture.

### Title artwork

The 320 × 240 frame uses the leaflet’s Interplanar Optical Works mark and survey illustration with the carton’s typography in the viewfinder’s indigo, cyan and lime palette. The firmware build reads the checked-in `splash_art.h`. To regenerate it, run `node web/kit/splash.cjs` from the repository root with Sharp and Liberation Sans available. Supply an optional SVG output filename for a vector proof of the artwork before the firmware draws the live-view reticle. Each run stores a length of 1–16 and one of 16 ink shades in a single byte. The linker places the runs alongside the game tables in EXTRA_RAM.

## Hunt discoveries

The current [cold-start Hunt game](#current-game-build) remembers the first successful analysis of each DID across power cycles and ordinary RC1 updates. See [storage and recovery tests](DISCOVERIES.md). It needs no new loader or SD card. Earlier games could not record these discoveries retroactively.

## Before any physical change

- **Check-Files.command** verifies the package without opening USB. The HTML file can be opened offline without connecting a camera.
- Use only the tested board variant with a known good, independent two-read backup. Keep the original flash and ROM copies offline. A file alone cannot restore a nonbooting board. No independent hardware rescue has been demonstrated here.
- The four-byte redirect at 0x2618 only clears bits. The installer uses a partial page program without erasing the sector shared with the bootstrap. This remains unqualified on this chip. Earlier writes to 20 factory application sectors can also disable stock USB if interrupted. An external programmer may be necessary. Do not rely on an SD card or the no-card webcam mode for rescue.
- The recommended hardware stopping point is **STOCK OK  NO WRITES**. Cancel with BACK. Before committing on a valued camera, verify the part's programming rules, erase and restore on matching hardware, and an independent restore path. An owner who elects to proceed without that evidence is accepting possible permanent loss of the device.

## One-time Mac path

The launcher needs Python 3.9+, libusb and an accepted backed-up FAT32 card for the stock USB storage route. Power off before inserting or removing a card. Charge the battery, use stable USB power and keep the Mac awake. Connect only this camera. Verify 0219:3280 with Check-USB.command. Unmount its volumes in Disk Utility without ejecting the device. Never interrupt a transfer.

First-Install.command checks the files, explains the risk and loads the installer into RAM. A local macOS administrator prompt is for USB access. The terminal verifies the running RAM build, **not installation success**. If the camera is unrecognized or reports BLOCKED, stop. The installer checks the NOR ID and status, compares two reads of every sector, and checks the stock CRC of every sector before the settings region. No write occurs without two distinct physical gestures. PRINT arms installation. SHUTTER confirms the irreversible replacement. BACK cancels before confirmation. An idle prompt expires after 90 seconds.

- CANCELLED or BLOCKED means no install. STOCK RESTORED means the pre-entry rollback compared successfully. Stop and record the screen.
- During INSTALLING leave the device powered and connected. If the screen says ENTRY ERROR or RESTORE ERROR, keep power connected and do not restart. BACK for three seconds is available only if shown and the controller reports idle. This requests the live ROM loader for expert intervention while RAM survives. It does not repair damaged flash.
- Only after INSTALLED, hold POWER for three seconds, disconnect after shutdown and remove the card. Restart without the card. The updater should display READY and build 51BD03ACC6AEC954.

## WebUSB after commissioning

Open PD1000-Update.html locally in desktop Chrome or Edge. Connect the camera in READY, select Pocket Dimensional or the audio test and choose JT5295 SDK Debug. The browser only stages bytes. Verify the BUILD and first 16 SHA-256 digits on the camera against your trusted package. A fresh SHUTTER press and release approves replacement. Wait for VERIFIED on the camera before powering off and restarting. The browser cannot infer persistence from 100% transfer. If a replacement fails, restart in recovery and send a known-good package again. The camera has one game slot. It does not save the previous application.

The audio test can play high-frequency tones. Avoid headphones and keep away from ears and pets. Pocket Dimensional can activate the printer. Use suitable paper and leave the mechanism clear.

The local picker also accepts future .pd2 files. This is an owner-controlled build. It checks structure, board, CRC, a receiver marker and build ID. The fingerprint identifies the file. It is not a publisher signature. Only run trusted code. Privileged games can still damage recovery, and a marker alone cannot prove a game works. Do not offer this version as a public unattended flashing service.

## POWER gauge in the development updater

On READY, REPLACE GAME, VERIFIED RESTART, RETRY or STOP, hold POWER. The bottom of the display counts down from three seconds. Let go early to cancel or wait for the full bar and RELEASE POWER to shut down. Cancelling leaves the game selection unchanged. Installing still requires a separate press and release of SHUTTER.

During RECEIVING, CHECKING and WRITING, keep power connected. Shutdown is disabled for these operations. If POWER was already held, release it and press again after the camera finishes.

This is a change to the permanent updater. RC1 cameras continue to show their static prompt after a game update. The WebUSB game slot cannot replace the selector or its paired updater. Keep the existing RC1 package and public catalogue paired with the installed updater. Do not rerun the factory installer on an already converted camera.

To reproduce the gauge in the emulator, use the first four build commands below in a fresh checkout of the development revision, then run the following command. The screenshots and traces appear under `out/update-bench/`.

```sh
python3 recovery/permanent/test.py "$VPC" "$PREFIX" "$ROM" "$SCENE" --power
```

## Reproducing RC1

Use the pre-gauge revision `30f6627` for the previous updater source. The RC1 packaging script checks the exact build identities.

From camera/vision211646 with the original SDK dependencies, a working AppoTech toolchain, pyelftools, rustc and the pinned source trees described in [the camera build notes](../../landscape/README.md), use the commands below. The legacy selector builds separately. The new selector pins its own updater's digest and never trusts addresses over USB.

```sh
python3 recovery/build.py "$VPC" "$PREFIX"
python3 recovery/build.py "$VPC" "$PREFIX" --audio-link
python3 recovery/build.py "$VPC" "$PREFIX" --permanent
python3 recovery/permanent/firmware.py "$VPC" "$PREFIX"
python3 recovery/build.py "$VPC" "$PREFIX" --first
python3 recovery/permanent/test_first.py "$VPC" "$ROM"
python3 recovery/permanent/test.py "$VPC" "$PREFIX" "$ROM" "$SCENE"
python3 recovery/permanent/page.py
python3 recovery/permanent/test_page.py
```

Set VPC to the upstream checkout with its SDK and TinyUSB submodules, PREFIX to the AppoTech toolchain, ROM to the upstream public dumps/bootrom.bin, and SCENE to a 640 × 480 raw luma or binary PGM test frame. The browser test requires Python Playwright and /usr/bin/chromium. Generated files stay in the ignored out/ directory.

The emulator uses a scratch export of Jonathan Perret's vpcemu-rs revision 9dde170. The updater test inserts APXD messages at the compiled firmware's dispatch function and observes the emulator's in-memory NOR at shutdown. It tests the real firmware binary and its button logic, without emulating the host USB electrical link. The page test runs Chromium with a mock USB transport. See STOCK.md and EXTENDED.md for the two memory maps.

## Browser options

[Open the WebUSB page](https://pd1000-update.juliendorra.chatgpt.site) in a top-level desktop Chrome or Edge tab. [USB modes and access check](../../BOOT.md#can-webusb-start-the-first-installer) explains the protected stock interface and what the optional test measures. The access check works independently of package selection. No device serial, USB log or firmware file is sent to a server.

The public catalogue uses `catalogue.py`. For legacy builds the same template also accepts the transport and catalogue inserted by `page.py`. The generator emits two pages in `out/permanent/`.

- `local-files.html` is the file-only variant. Select a local trusted game such as `hunt.pd2` or `audio.pd2`. It includes no firmware payload.
- `PD1000-Update.html` is the offline version with both applications embedded. It accepts a local file too.

A successful final acknowledgement checks the transfer CRC. The camera checks the package again before committing it. Only the camera display confirms the write. Transferring the installer as a game or uploading a full-chip dump is unsupported.

The legacy RAM launcher and its browser application have a different wire protocol. They cannot install RC1. The first-install RAM program and the permanent updater are separate build targets. The Mac packaging script expects a previously verified local launcher template. No owner dump or ready-to-install kit is required to build the emulator tests.

### Current game build

The original rehearsal build remains pinned for historical tests. From `camera/vision211646` with the original toolchain and RC1 artifacts available, use the separate target below for cold starts.

```sh
python3 recovery/build.py "$VPC" "$PREFIX" --sensor
PYTHONPATH=recovery/permanent python3 - <<'PY'
from firmware import CAM, WORK, base_image, package, digest
build, data = package(base_image()[1], CAM/'out/sensor/printer5/build/pd1000.manifest.json')
(WORK/'hunt-cold.pd2').write_bytes(data)
print(build, digest(data))
PY
```

The bilingual public catalogue is packaged separately to keep the projects independent. Run `python3 recovery/permanent/catalogue.py /path/to/release/catalog.json /tmp/games.html` with the Site checkout and `node recovery/permanent/check_catalogue.cjs /tmp/games.html` for a mock transport test. The loader still reports JT5295 SDK Debug. Use Check camera to distinguish it from older applications. For a red sensor screen, disconnect only when idle, power off, then release POWER and hold SHUTTER for about one second immediately after switching on. Reconnect at WEBUSB UPDATE and READY.


### Testing a direct return

After building the sensor release and the matching RC1 fixture, run `python3 recovery/permanent/test_switch.py "$VPC" "$PREFIX" "$ROM" "$SCENE" /path/to/hunt.pd2`. The harness uses the matching ELF symbols, cold-boots the game, and substitutes USB receive and send at the SDK boundary in a disposable emulator build. It checks the full response, the updater’s UART identity, zero NOR write attempts and an idle print head. Negative cases exercise corrupted resident bytes, a mismatched game ID, and a failed send. The browser test in `check_catalogue.cjs` separately covers device reidentification and the challenge. Neither test emulates physical USB enumeration on macOS.
