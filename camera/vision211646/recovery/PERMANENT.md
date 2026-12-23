# Pocket Dimensional 1000 · permanent firmware RC1 review

[Illustrated RC1 reference](permanent/RC1.pdf) · [Installer and failure states](permanent/README.md) · [Factory resources](permanent/STOCK.md) · [Boot layout](cold/EXTENDED.md)

**Experimental development candidate.** Keep first installation separate from game replacement. The 211646 with 856015 has passed RAM tests with earlier builds. The actual device has never demonstrated a successful erase/program/restore cycle in this project. The new firmware was tested only in emulation and through a mock browser transport.

## What changed since the previous review

The fixed two-game RAM catalogue has been superseded for permanent installs. RC1 starts a separate updater before the game. It accepts both bundled games and future owner-selected v2 packages. It checks bounds and integrity, shows a digest prefix, and requires a fresh physical button gesture. The updater can only rewrite the descriptor at 0x26000 and the game slot from 0x27000 to 0x1F8000 exclusive. It invalidates the descriptor first, verifies each programmed page and rereads the entire payload before committing the descriptor. A broken game cannot prevent manual selection of WebUSB on next boot. These are software boundaries. A privileged or malicious game can still rewrite flash. No publisher signature or automatic rollback is claimed.

The entry at flash 0x2618 branches to the 20,224-byte selector at 0x12618. The selector checks the digest of the 57,548-byte WebUSB program at 0x17800 before running it. The new selector and updater share one erase sector. Neither is rewritten when switching games. The original factory header and 8 KiB bootstrap remain byte-identical in the tested result. First installation changes 20 factory application sectors from 0x12000 to 0x26000 exclusive, plus four bytes in the separate startup sector. Earlier 19-sector estimates were for a smaller RAM-only prototype.

The first installer reads each sector twice, compares the stock CRCs below 0x1F8000, retains the displaced application sectors in RAM and verifies all flash before activating. A detected error before activation triggers a best-effort restore while power remains available. Activation clears twenty bits of the original application entry in the same sector as the bootstrap tail. **The camera can still be lost during this first operation**, including before activation. A detected partial entry can call the ROM while RAM survives and SPI is idle. Power loss removes that route. No sector in the original assets was identified as disposable, even where all bytes read as FF.

## Verified in software

- The six commissioning cases covered a complete install and restart, cancellation, changed stock, unknown NOR, a dropped program byte with stock restoration and an incomplete startup instruction followed by a live ROM handoff.
- The update bench compared complete NOR snapshots. It installed the survey game, booted it, installed audio, booted it and returned to the original game. It rejected corrupt packages, wrong board, missing receiver, invalid length and absent confirmation. Tests covered a bad programmed byte, retry, a stop mid-write, a damaged updater, manual fallback, and a 1,860 KiB update and reboot. The synthetic user tail remained untouched in first-install tests.
- The extended loader passed eleven cases with both WebUSB versions. Both maximum-size fixtures reached first frame. The old 16-case boot suite and three RAM replay cases passed. Chromium ran both languages and both packages against a mock USB device. The extracted Mac kit passed offline file and manifest validation on Linux.

## Still unverified

Actual NOR programming rules for an already programmed page, real power-loss behavior, on-device cold start, WebUSB enumeration with this build, and independent restoration after failed startup. The next low-risk stop is the read-only stock check. Keep an independent backup and do not infer physical safety from emulator success.

## Evidence reconciled with the owner's tests

| Evidence | What it establishes |
| --- | --- |
| Two independent 2 MiB reads and the readable BootROM compared again | The owner's reads are identical. The boot and application window matches the reference. Only sectors 0x1F8000 and 0x1F9000 differ from the public dump. Preserve the owner's data. The first 1,024 ROM bytes read as zeros, so this comparison cannot settle reset dispatch. |
| Initial blocked settings probe, then V3 | The pinned SDK expects 5E4015. The owner's part identified as 856015 three times. V3 read the settings via DMA and byte reads. The first test stopped before a write. Neither erase nor programming nor restoration has been demonstrated here. |
| Working game d4cc6404a45b9fd9 | The game entered the ROM USB loader and the replacement answered from RAM. |
| Two recovery routes, 8e14a5a204fc35ac | A missing game and a tap each produced a fresh ROM response and the game reloaded. The earlier disconnect occurred before the second jump. The successful tap test allowed 20 seconds. Cold firmware polls for two seconds starting in the selector, even if POWER is still held. The buttons share one ADC. |
| WebUSB rehearsals | The early checks proved transport and CRC. Later a physical WebUSB launch with the previous launcher returned the expected application ID. This was a real handoff in RAM. The current two-app launcher is a different build. |
| No card with both connection orders | Both led to webcam mode. The second Mac observer saw 1908:3282 twice through two views of one device, 264 USB and 30 service samples, zero errors. It did not see the ROM loader. This does not resolve forced recovery with damaged startup. |
| Interrupted entry emulation | The intact control reached the selector. Three partial instruction prefixes and an erased shared sector missed it in the first 75 ms. An erased selector can still be jumped to. These are illustrative faults, with no measured probability. |

The initial factory storage route (0219:3280) uses a backed-up compatible FAT32 card. The storage-class ROM loader and vendor WebUSB interface are distinct. A USB ID alone is insufficient proof of a functioning loader. No more passive observation is needed for this installation decision.


## Reading and exporting the reference

Open `recovery/permanent/RC1.html` locally. Keep the adjacent `figures` folder for the five 320 × 240 emulator screens. From `camera/vision211646`, run `python3 recovery/permanent/reference.py` with Python Playwright and Chromium installed to create a self-contained HTML copy and a four-page A4 PDF in `out/reference`. The exporter checks layout at widths from 320 to 820 pixels and verifies that the print footers fit. No device or firmware dump is required for export.

The stock check was captured at 2.7 simulated seconds in the first-install bench with the public stock image. Its complete NOR snapshot still matched the input byte for byte. The error screen comes from the partial-entry trial. The READY, confirmation and verified screens come from the update bench's `return-to-updater`, `cancel` and `install` trials. The confirmation shows the moment before cancellation. These examples come from separate runs.

## 497 KiB release check

[Startup options and the 143.5 KiB boundary](cold/EXTENDED.md#why-a-half-kibibyte-changes-the-result) · [A4 reference](permanent/RC1.pdf)

Retested the extracted RC1 Mac archive on a disposable copy of the public stock image. Its dry run passed. The packaged RAM installer produced exactly the expected recovery fixture and restarted into updater 51bd03acc6aec954. Using the WebUSB page's embedded game bytes at the emulator dispatch hook produced COMMIT VERIFIED. After another simulated restart the game reached its first frame. A SHUTTER tap on the next boot returned to the updater. The factory header and bootstrap and the final 32 KiB remained identical throughout. The mock host bypasses physical USB and cannot verify real flash programming or restoration.
