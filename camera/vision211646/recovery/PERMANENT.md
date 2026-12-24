# Pocket Dimensional 1000 · permanent firmware RC1 review

[Illustrated RC1 reference](permanent/RC1.pdf) · [Installer and failure states](permanent/README.md) · [Factory resources](permanent/STOCK.md) · [Boot layout](cold/EXTENDED.md)

**Hardware update, 23 December 2026.** The owner reported successful first installation and game replacement on one 211646 with 856015 NOR. Original Hunt started from flash but failed sensor identification. After the WebUSB update to Hunt 2 the owner reported normal operation. See the [startup comparison and build IDs](#cold-start-and-hunt-2). Do not rerun the stock installer to update a game.

## Hardware results on the 856015

These are the observations behind [issue #1](https://github.com/juliendorra/pocket-dimensional-1000/issues/1). We tested one Vision Print Camera 211646. Its NOR reported `856015` three times. The [first installer](permanent/first.c) explicitly rejects other IDs, including `5E4015`.

| Question | Evidence from this camera |
| --- | --- |
| First installation | The first reported permanent installation succeeded with the 497 KiB RC1 Mac kit. The kit contains RAM installer `c9d650f3ea2dc15b` and resident WebUSB updater `51bd03acc6aec954`. Its selector and updater match the RC1 emulator fixture byte for byte. |
| Stock restoration | No full or partial restore was attempted on hardware. We kept two matching pre-install dumps. The pre-activation rollback test ran in the emulator. |
| Recovery after a write | The original Hunt reached its sensor error screen. Startup SHUTTER selects the independent WebUSB updater. Replacing only the game with Hunt 2 resolved the fault. No reset hole or external programmer was needed. No failure to reach either the game or recovery was reported. |
| Automatic ROM recovery | We saw the ROM loader respond at `1908:3319` after software explicitly handed control to it. Startup BACK also depends on a working selector. With intact stock firmware and no card we saw webcam `1908:3282`. We never tested missing or damaged startup code on this camera. |
| Entry programming | The successful boot through RC1 is evidence that the four-byte activation worked on this unit. See the exact comparison below. |
| Cold start | [Sensor selector 0](#cold-start-and-hunt-2) was the only confirmed cold-start-specific discrepancy. A separate long print hit a software deadline (`E8`, ADC 668). We have no evidence linking that timeout to booting from flash. |

### What changed at 0x2618

Comparing the stock reference with the RC1 fixture, these are the only differing bytes in the 4 KiB sector starting at `0x2000`.

| Flash offset | Stock bytes | RC1 bytes |
| --- | --- | --- |
| `0x2618–0x261B` | `FC 4F E1 D7` | `00 40 00 00` |

The [installer](permanent/first.c) programs these four bytes without erasing that shared sector. The little-endian word changes from `0xD7E14FFC` to `0x00004000`, clearing 20 bits. The installer then checks the result, including the CRC of the entry sector. It erases and rewrites 20 **other** sectors for recovery before activation.

We have no independent post-install hardware dump. The byte comparison is reproducible with the reference images. One successful boot cannot establish how the part behaves during a power cut or whether the same operation works on a different NOR.

## Follow-up from Jonathan Perret

Sources are the [reply on issue #1](https://github.com/juliendorra/pocket-dimensional-1000/issues/1#issuecomment-8038672273) and [flash-replacement notes at aed8eb8](https://github.com/jonathanperret/vision-print-cam/blob/aed8eb8/re/flash-replacement.md). At the time of the reply Jonathan’s team had studied dumps and tested in the emulator. They had made no writes to the physical `5E4015` camera.

### What changes for RC1

* **First installation.** Jonathan’s team cites Puya P25Q16H (`856015`) V1.7 §10.24, which recommends programming a page only once. Our activation at `0x2618` programs an already written page. Keep the successful result scoped to this unit. Zbit ZB25VQ16 (`5E4015`) §§6.5 and 7.2.1 specify previously erased bytes. Keep the installer’s chip check. Clearing bits alone does not establish support.
* **Routine writes.** The [RC1 writer](permanent/update.h) erases and checks each affected sector, writes each payload page once and commits the descriptor to a fresh page. The Hunt discovery journal appends to blank pages in two separate sectors. Neither operation repeats the activation write. The host discovery tests passed 9,731 simulated interruption points and checked all 237 DIDs. These tests model logical writes, not physical brownouts.
* **Startup validation.** With the stock header’s read settings, the readable BootROM flash path ignores a payload CRC mismatch. A broken image can still be entered. Keep the selector’s own validation and early SHUTTER route. Jonathan’s Rust prototype branches from the same entry to `0x52618` and loads its app from `0x100000`. RC1 branches to `0x12618` and has its own layout. The images are incompatible.
* **Sensor timing.** Their port used 50 ms. Keep our working 525 ms delay until a shorter wait passes repeated cold starts on hardware. Neither value establishes a minimum.

### Open recovery questions

The first 1 KiB of the ROM dump reads as zeros, leaving reset dispatch and boot order unknown. Direct invocation of the ROM’s raw SD loader in the emulator succeeded. A genuine cold boot from a spare card with a distinguishable RAM-only payload and untouched NOR would be useful evidence. Success with intact flash would still leave the damaged-flash case open. Do not use a card containing data for raw-image tests.

The readable ROM rejects a header with a cleared `BLDR` marker. The proposed marker-last restoration depends on reaching USB while the header is invalid. No 211646 has demonstrated that fallback in the cited tests. Keep this out of hardware restore instructions. A separate idea is to reconstruct the stock application in RAM from a matching backup and launch it without erasing the shared sector. That would be a temporary stock boot, not a persistent restoration. Neither proposal has been tested on the camera.

## What changed since the previous review

The fixed two-game RAM catalogue has been superseded for permanent installs. RC1 starts a separate updater before the game. It accepts both bundled games and future owner-selected v2 packages. It checks bounds and integrity, shows a digest prefix, and requires a fresh physical button gesture. The updater can only rewrite the descriptor at 0x26000 and the game slot from 0x27000 to 0x1F8000 exclusive. It invalidates the descriptor first, verifies each programmed page and rereads the entire payload before committing the descriptor. If the startup path remains intact, a crashing game can be bypassed at the next boot. These are software boundaries. A privileged or malicious game can still rewrite flash. No publisher signature or automatic rollback is claimed.

The entry at flash 0x2618 branches to the 20,224-byte selector at 0x12618. The selector checks the digest of the 57,548-byte WebUSB program at 0x17800 before running it. The new selector and updater share one erase sector. Neither is rewritten when switching games. The original factory header and 8 KiB bootstrap remain byte-identical in the tested result. First installation changes 20 factory application sectors from 0x12000 to 0x26000 exclusive, plus four bytes in the separate startup sector. Earlier 19-sector estimates were for a smaller RAM-only prototype.

The first installer reads each sector twice, compares the stock CRCs below 0x1F8000, retains the displaced application sectors in RAM and verifies all flash before activating. A detected error before activation triggers a best-effort restore while power remains available. Activation clears twenty bits of the original application entry in the same sector as the bootstrap tail. **The camera can still be lost during this first operation**, including before activation. A detected partial entry can call the ROM while RAM survives and SPI is idle. Power loss removes that route. No sector in the original assets was identified as disposable, even where all bytes read as FF.

## Verified in software

- The six commissioning cases covered a complete install and restart, cancellation, changed stock, unknown NOR, a dropped program byte with stock restoration and an incomplete startup instruction followed by a live ROM handoff.
- The update bench compared complete NOR snapshots. It installed the survey game, booted it, installed audio, booted it and returned to the original game. It rejected corrupt packages, wrong board, missing receiver, invalid length and absent confirmation. Tests covered a bad programmed byte, retry, a stop mid-write, a damaged updater, manual fallback, and a 1,860 KiB update and reboot. The synthetic user tail remained untouched in first-install tests.
- The extended loader passed eleven cases with both WebUSB versions. Both maximum-size fixtures reached first frame. The old 16-case boot suite and three RAM replay cases passed. Chromium ran both languages and both packages against a mock USB device. The extracted Mac kit passed offline file and manifest validation on Linux.

## Still unverified

Recovery after a damaged selector, bootstrap corruption or power loss during commissioning remains unverified on hardware. One successful installation does not establish general NOR partial programming limits. Keep an independent backup.

## Cold start and Hunt 2

The original installed application `6426507d7f1e20f1` displayed NO ID MATCH for sensor 0. SHUTTER retried the same probe. A trace of factory boot in the emulator showed the low six bits of SPR `0x8868` change to `0x30` at PC `0x020276f0` before probing, then to `0x2e` for the detected ID 39. The old application left them at zero until after the probe. A RAM launch after the factory application inherited the enabled state.

Hunt 2 enables selector 0 only when bit 5 is clear. It preserves the other bits, allows 525 ms to settle and retains the stock post-match setting. The existing head-supply check precedes this operation. The delay is a conservative reproduction of the observed startup interval. We have no measured minimum or independent electrical measurement of this rail.

| Build | Evidence |
| --- | --- |
| `51bd03acc6aec954` | RC1 recovery receiver paired with the first installation. |
| `a2f47d238f4efdaa` | Hunt 2 package supplied for the hardware test, SHA-256 prefix `c2a592894ade7140`. Owner reports successful installation and operation. The game later reported the same ID over USB. |
| `015f6eb06a2ac7ad` | Same initialization with TinyUSB name `PD1000 - Hunt`. Emulated replacement, live frame and return to recovery passed. Separate hardware test pending. |

With a local change to Jonathan Perret’s emulator at `747caae`, both lab sensors require bit 5 during stock-mode boot. The original build failed with NO ID MATCH, while the named revision sent 30 frames over 6.5 simulated seconds. The change leaves RAM launches alone. The tests exercise a hypothesis about the hardware. They cannot establish its actual voltage or timing.

The [WebUSB page](https://pd1000-update.juliendorra.chatgpt.site) reads APXD INFO before transferring. A running game and the updater can both appear as JT5295 SDK Debug. The updater ID, board, protocol and interface must match. A 100% transfer means the complete package reached RAM. Only the camera can confirm the flash write. The RC1 receiver is outside its own game-write range. Renaming that receiver would require a separate recovery upgrade.

## Evidence reconciled with the owner's tests

| Evidence | What it establishes |
| --- | --- |
| Two independent 2 MiB reads and the readable BootROM compared again | The owner's reads are identical. The boot and application window matches the reference. Only sectors 0x1F8000 and 0x1F9000 differ from the public dump. Preserve the owner's data. The first 1,024 ROM bytes read as zeros, so this comparison cannot settle reset dispatch. |
| Initial blocked settings probe, then V3 | The pinned SDK expects 5E4015. The owner's part identified as 856015 three times. V3 read the settings via DMA and byte reads. The first test stopped before a write. That probe established read access only. |
| Working game d4cc6404a45b9fd9 | The game entered the ROM USB loader and the replacement answered from RAM. |
| Two recovery routes, 8e14a5a204fc35ac | A missing game and a tap each produced a fresh ROM response and the game reloaded. The earlier disconnect occurred before the second jump. The successful tap test allowed 20 seconds. Cold firmware polls for two seconds starting in the selector, even if POWER is still held. The buttons share one ADC. |
| WebUSB rehearsals | The early checks proved transport and CRC. Later a physical WebUSB launch with the previous launcher returned the expected application ID. This was a real handoff in RAM. The resident RC1 updater is a different build. |
| No card with both connection orders | Both led to webcam mode. The second Mac observer saw 1908:3282 twice through two views of one device, 264 USB and 30 service samples, zero errors. It did not see the ROM loader. This does not resolve forced recovery with damaged startup. |
| Interrupted entry emulation | The intact control reached the selector. Three partial instruction prefixes and an erased shared sector missed it in the first 75 ms. An erased selector can still be jumped to. These are illustrative faults, with no measured probability. |

The initial factory storage route (0219:3280) uses a backed-up compatible FAT32 card. The storage-class ROM loader and vendor WebUSB interface are distinct. A USB ID alone is insufficient proof of a functioning loader. No more passive observation is needed for this installation decision.


## Reading and exporting the reference

Open `recovery/permanent/RC1.html` locally. Keep the adjacent `figures` folder for the five 320 × 240 emulator screens. From `camera/vision211646`, run `python3 recovery/permanent/reference.py` with Python Playwright and Chromium installed to create a self-contained HTML copy and a four-page A4 PDF in `out/reference`. The exporter checks layout at widths from 320 to 820 pixels and verifies that the print footers fit. No device or firmware dump is required for export.

The stock check was captured at 2.7 simulated seconds in the first-install bench with the public stock image. Its complete NOR snapshot still matched the input byte for byte. The error screen comes from the partial-entry trial. The READY, confirmation and verified screens come from the update bench's `return-to-updater`, `cancel` and `install` trials. The confirmation shows the moment before cancellation. These examples come from separate runs.

## 497 KiB release check

[Startup options and the 143.5 KiB boundary](cold/EXTENDED.md#why-a-half-kibibyte-changes-the-result) · [A4 reference](permanent/RC1.pdf)

Retested the extracted RC1 Mac archive on a disposable copy of the public stock image. Its dry run passed. The packaged RAM installer produced exactly the expected recovery fixture and restarted into updater 51bd03acc6aec954. Using the WebUSB page's embedded game bytes at the emulator dispatch hook produced COMMIT VERIFIED. After another simulated restart the game reached its first frame. A SHUTTER tap on the next boot returned to the updater. The factory header and bootstrap and the final 32 KiB remained identical throughout. The mock host bypasses physical USB and cannot verify real flash programming or restoration.
