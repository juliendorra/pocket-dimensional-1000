# PD1000 permanent firmware RC1

**Experimental firmware for one 211646 with 856015 NOR.** The one-time Mac installer can permanently disable the camera. The owner reports a [successful first install and Hunt 2 update](../PERMANENT.md#hardware-results-on-the-856015). The installer rejects the 5E4015 variant. Interrupted installation and restoration remain unverified. No routine app update needs to change the factory bootstrap or recovery program.

## What WebUSB replaces

**An ordinary RC1 WebUSB installation replaces stage 4 only.** A `.pd2` contains an application descriptor and payload. The [browser](page.html) stages the package in RAM. The [resident updater](update.h) enforces the flash boundaries on the camera. Publishing a new browser page or selecting **Change game** by itself leaves flash unchanged.

### 1. The four boot stages

| Stage | Role on the converted 211646 | Effect of a game update |
| --- | --- | --- |
| 1 · BootROM | On-chip startup code and ROM loader | Outside the SPI flash |
| 2 · Factory bootstrap | Original 8 KiB that initializes the hardware | Preserved |
| 3 · RC1 recovery | Selector, startup SHUTTER gesture, independent WebUSB receiver and READY screen | Preserved |
| 4 · Application | Game code, its camera and printer drivers, in-game USB interface, graphics and resources | Replaced |

### 2. How the 2 MiB flash is divided

The [flash layout](../cold/resources.h) below uses inclusive byte offsets. The 497 KiB initial copy describes how much the factory startup loads into RAM. It does not reserve that entire range for stage 3.

| SPI NOR range | Size | What RC1 does during an update |
| --- | ---: | --- |
| `0x000000–0x025FFF` | 152 KiB | Preserves the startup and recovery region |
| `0x026000–0x026FFF` | 4 KiB | Erases the application descriptor sector first and writes the new 56-byte descriptor last |
| `0x027000–0x1F7FFF` | 1,860 KiB | Replaces the sectors needed for the new application payload |
| `0x1F8000–0x1FFFFF` | 32 KiB | Preserves settings, the photo header, and the remaining reserved space |

The payload can occupy about 90.8% of the chip. Its maximum size is 1,904,640 bytes. The 56-byte descriptor brings the maximum package size to 1,904,696 bytes. Individual RAM segments also have [size limits](../cold/resources.h).

### 3. What each update can change

| Change | Where it belongs |
| --- | --- |
| Species, generation rules, live view, analysis, game splash and receipt layout | Stage 4 game package |
| Camera and printer drivers, audio, in-game USB name and return command | Stage 4 game package for each affected game |
| A different application | Stage 4, replacing the current application in the single slot |
| Game catalogue, browser instructions and automatic reconnection attempts | Hosted page update, no camera write |
| Startup SHUTTER timing, recovery menu, READY shutdown gauge and updater USB descriptors | Stage 3, outside the ordinary update path |

For example, the game can change its own USB name. On **Change game**, control passes to RC1, which supplies its own name and serial descriptor. Updating the game alone cannot change what the browser sees in recovery mode.

### 4. How installation and recovery work

1. The browser sends the package to camera RAM. [RC1](update.h) checks the board, format, segment sizes, build ID, USB receiver marker and checksums.
2. Compare the build ID and digest prefix with the camera display. A fresh [physical confirmation](main.c) authorizes installation. Before that, the installed game remains intact.
3. RC1 erases the descriptor sector first. It writes the payload, verifies each page and rereads the complete payload to check its CRC.
4. RC1 writes and verifies the 56-byte descriptor last. Wait for **VERIFIED RESTART** before switching off.

**Recovery means reinstallation.** There is only one game slot. If an interruption leaves an invalid descriptor or payload, the selector should open the updater on restart. Reinstall a trusted package from READY. If a valid game crashes, use the [manual SHUTTER route](#what-the-camera-will-do). [Interruption tests](test.py) cover the emulator. Recovery from a power cut on hardware is unverified.

These limits apply to the RC1 writer. A running application has hardware access. Hunt writes discoveries separately, and untrusted code could overwrite reserved sectors. Integrity checks do not authenticate a publisher. Install only trusted packages.

### 5. Could we update stage 3?

**Future design only.** RC1 has no command to replace itself. A separate maintenance program running from RAM could in principle update the selector and receiver. Possible uses include a stable USB serial shared by the game and updater, a redesigned READY screen, a shutdown gauge or a new update protocol.

The selector checks the receiver’s digest, and the two share a 4 KiB erase sector. The current in-game return path also checks the exact RC1 image. A maintenance release would need to keep those checks consistent and provide a way to restore recovery if an interrupted write disables USB startup. That failure could remove the very route used to repair a broken game. See the [RC1 review and outstanding hardware risks](../PERMANENT.md#still-unverified). The one-time factory installer is a separate operation.

## What the camera will do

After commissioning, power on to run the installed application. For updates, release POWER and tap SHUTTER in the two-second startup window. If the application record is missing or fails validation, the independent updater starts automatically. BACK during that window requests the ROM loader. A valid but hung application needs a power cycle and manual SHUTTER. If the updater itself is damaged, requesting recovery falls back to the ROM loader when the selector is still intact.

The first installer replaces parts of the factory application. It keeps the original startup header and bootstrap bytes, saves the affected application sectors in RAM and builds the independent recovery program before changing the entry. It does not install a game. The first restart should land on READY. No game code is needed for subsequent WebUSB installs.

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

## Reproducing RC1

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

The source template `page.html` needs the transport and catalogue inserted by `page.py`. The generator emits two pages in `out/permanent/`.

- `local-files.html` is the hosted version. Select a local trusted game such as `hunt.pd2` or `audio.pd2`. It includes no firmware payload.
- `PD1000-Update.html` is the offline version with both applications embedded. It accepts a local file too.

A successful final acknowledgement checks the transfer CRC. The camera checks the package again before committing it. Only the camera display confirms the write. Transferring the installer as a game or uploading a full-chip dump is unsupported.

The legacy RAM launcher and its browser application have a different wire protocol. They cannot install RC1. The first-install RAM program and the permanent updater are separate build targets. The Mac packaging script expects a previously verified local launcher template. No owner dump or ready-to-install kit is required to build the emulator tests.
