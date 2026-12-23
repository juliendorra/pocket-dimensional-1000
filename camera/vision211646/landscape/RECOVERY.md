# Vision 211646 recovery policy

**Status — RAM only. No permanent image approved or supplied.** A successful RAM launch starts with memory already initialised. It cannot certify cold boot.

## Getting out of the current test

The settings probe and the read-only diagnostic omit USB initialisation and polling. Wait until the transfer is over and the screen is idle (BLOCKED or DONE). Hold POWER for three seconds, release, disconnect once off, then start stock again. For the stock USB route use a spare, backed-up FAT32 card the camera accepts. Unmount its volumes on the Mac before launching. Never interrupt a transfer or a BUSY screen. A RAM program disappears on power-off. A settings write, if performed by a different test, would persist.

Stock exposes storage (0219:3280) with a suitable card. The Mac launcher asks stock to enter the on-chip loader (1908:3319). Webcam mode 1908:3282 was confirmed by both macOS registry views on this unit. No equivalent loader handoff was verified in that mode. The ROM survives a NOR replacement, but reaching it through stock depends on stock remaining runnable.

## Gates for a future installation

1. Resolve the physical probe mismatch. Make two independent read-only dumps of **this unit**, compare all 2 MiB, keep the originals and hashes offline, and map boot code, assets, calibration, settings and erase boundaries. Keep dumps private. Leave flight recording off. Never use another unit's dump as the restore master.
2. Prove an independent fallback **before changing any boot sector**. Test a documented board-specific forced-ROM entry with a read-only host and no card if available. Otherwise establish external SPI recovery with verified electrical isolation, voltage, ID and matching full reads. Rehearse restore and verify on a spare chip or sacrificial identical unit. No unverified pin shorting. Without an independent route, stay RAM-only.
3. Prototype a small first stage in RAM. Its cold-boot form must preserve the required vendor bootstrap and bring up only safe essentials. Keep printer supply and strobe off. Check for recovery before entering game code, even when the game is valid. POWER and SHUTTER share an ADC ladder. Test release of POWER followed by holding SHUTTER in a generous window, including USB power and battery starts. Verify entry to 1908:3319, host handshake, RAM diagnostic launch and return, without a card. Do not rely on the game, screen or its USB loop.
4. Reserve a small independent recovery stage, one game area, transactional boot metadata and separate collection sectors. Keep the previous game on the Mac. Never let a routine update target the bootstrap, recovery stage or collection. Authenticate and preflight a candidate, record its state and confirm the candidate after a new USB exchange. An interrupted update must return to the updater. See [the single-slot plan](../recovery/README.md).

5. Exercise erased, partial, corrupt and valid-but-hanging games, damaged selection records and power interruption at every update boundary in simulation and on a spare. Test cold starts, deliberate rescue and complete factory restore on that hardware. Require a separate explicit decision before the first installation. That first transition itself can fail before the recovery code runs.

## Evidence and limits

Jonathan Perret's [211646 notes](https://github.com/jonathanperret/vision-print-cam/blob/9dde1701fa7e144fde5254ec4388d080da4fa6c8/AGENTS.md) document stock USB modes. In the pinned appotech-sdk a396dfd4, src/runtime.c and src/spi_boot.c check SHUTTER for 8192 ticks (250 ms) during SPI startup. boards/vision-211646/board.h documents the shared ladder and unverified trace sectors. tools/spi_image.py lists action and silvergear layouts only. The SDK's research/spi-boot-recovery.md records a different unit failing cold boot despite verified flash readback. None of that establishes independent recovery on this 211646.

## Full replacement is the target

The permanent design gives PD1000 the entire application space and keeps the board-specific bootstrap needed for memory setup. Stock menus, stock photo storage and compatibility with future stock preference saves are outside the target. A factory restore would replace the game and could destroy its collection. Back up the collection separately if that matters.

Treat the following routes as different tests.

| State | Entry | What it proves |
|---|---|---|
| Stock still runs | [Factory storage and 0xDA](https://github.com/jonathanperret/vision-print-cam/blob/6794f87633f2f5d293760a389e58fc9121cf2080/tools/camusb.py#L347-L385) | A working stock USB session can hand control to BLDR. |
| PD1000 responds | Request BootROM over the SDK debug interface while idle | The running game can cooperate with an update. The RAM build includes debug.c and polls it. A hang defeats this route. |
| Application is invalid or hangs | Independent first stage, SHUTTER at startup or automatic failure fallback | Required for the permanent build. The current RAM package uses printer5/stubs.c for SPI startup. Its recovery function is empty. |
| Bootstrap or first stage is damaged | Board-specific forced ROM entry or external programmer | Remains unverified for this model. A backup alone is insufficient. |

The SDK application and BLDR both use 1908:3319. Verify the protocol and device identity at each handoff. A reboot to the ROM allows the host to transfer code to RAM. To change persistent storage the host must also run a compatible installer, read the flash ID, restrict the target address range and verify the result. The [pinned rescue flasher](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/boot/flasher.c#L155-L170) restricts ordinary writes to 5E4015. Its other build targets a specific Silvergear repair. Keep that guard. The [SDK recovery key](https://github.com/jonathanperret/appotech-sdk/blob/a396dfd4a62efc006aa660777f4d748faaa67876/src/spi_boot.c#L76-L90) only helps if the code implementing it is intact.

In a full replacement, one application slot preserves space. Store a verified previous release on the Mac before the first erase. A valid candidate needs to run in RAM first and answer a new challenge from the USB client. After programming and full readback, mark a one-shot trial before starting the game. Only confirm it after the required USB exchange. An interrupted installation, invalid image, failed trial or held SHUTTER must enter the independent updater with an empty card slot. It can reinstall from the Mac even if the entire game region is blank. With only one slot, recovery after an interruption can require the host. This describes the target, not a feature of the RAM trial.

## What the latest upstream tests establish

Jonathan [ran an SD launcher on a real 211646](https://github.com/jonathanperret/vision-print-cam/commit/dd77ffd3a5a21621158b3c10998f1a1ab5d2bb8b) and printed from PD1000.APX. USB first put the launcher into RAM. That proves a running program can load another program from the card. The [remaining boot options](https://github.com/jonathanperret/vision-print-cam/blob/6794f87633f2f5d293760a389e58fc9121cf2080/sdboot/README.md#L61-L89) are proposals for this board. Keep the one-bit bus on this model because printer motor phases share pins with the wider route.

The [emulator entry](https://github.com/jonathanperret/vision-print-cam/blob/6794f87633f2f5d293760a389e58fc9121cf2080/emu-rs/core/src/stock.rs#L10-L19) is the SPI reader at 0x1037BC. The ROM has an SD reader at 0x103834. The published dump reads as zeros in its first 0x400 bytes, including reset dispatch. An erased image and a broken header both return to the emulator's artificial failure address 0xFFFFFFF0. Real SD and USB fallback order therefore remains unknown. See [the offline test](check_stock_save.py).

## First cold-stage experiment

The owner's two reads match each other. The 856015 chip and board-level recovery remain unqualified for a permanent write. [Cold stage 01](../recovery/cold/README.md) now boots the SDK game from a modified **public fixture** and reaches the ROM entry with SHUTTER or invalid game data in an instrumented emulator. It has no flash writer. The paired Mac Recover.command exercises returning from a running game to the loader and back to the game in RAM. A valid cold boot and independent recovery on a physical board are still open.

## Forced USB entry on JT5295 boards

The owner's 65,536-byte ROM capture matches [Jonathan's 211646 dump](https://github.com/jonathanperret/vision-print-cam/blob/1d6d5aac2e85c66a8a2227f219e84f7793bcd5b6/dumps/bootrom.bin) and the Action Vision reference byte for byte. SHA-256 is `f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39`. The first 1,024 bytes read as zeros on both dumps. This missing reset logic limits what a matching capture proves.

| Board | Evidence |
| --- | --- |
| Vision Print 211646 | [Jonathan's SD boot notes](https://github.com/jonathanperret/vision-print-cam/blob/1d6d5aac2e85c66a8a2227f219e84f7793bcd5b6/sdboot/README.md#L60-L89) describe disrupting flash reads during power-up as the hardware fallback and distinguish the earlier Vision test. No physical 211646 rescue result found. [The emulator](https://github.com/jonathanperret/vision-print-cam/blob/1d6d5aac2e85c66a8a2227f219e84f7793bcd5b6/emu-rs/core/src/stock.rs#L13-L22) starts inside the SPI path and cannot establish the fallback order. |
| Action Vision 3216907 | [Hardware rescue instructions](https://github.com/matu6968/Action_Digital_Kids_Camera_DOOM/blob/c3c86686c7b9a4ac734e850ffef8c0ea77605597/docs/FLASHING.md#L182-L199) describe making SPI unreadable briefly during startup, then releasing it when BLDR enumerates. Its 5E4015 flash differs from the owner's 856015. |
| Silvergear 3222882 | [Hardware backup report](https://github.com/matu6968/apxtool/blob/main/docs/silvergear-printer-backup.md) records forced entry and verified reading on a JT5295 thermal camera with 944016 NOR. Different PCB, geometry and power management. |

The mechanism relies on the ROM failing to obtain a valid boot image before it executes external code. A broken game behind an intact header can still hang. No verified button-only factory route or forced SD fallback was found for this board. Never assume pin numbers or voltage from another PCB. Driving a signal against a power rail or another output can damage the camera.

The forced loader may have only [on-chip SRAM available](https://github.com/matu6968/apxtool/blob/main/README.md#L46-L53). The desktop RAM launcher and Stage.command require initialized external memory. For a hardware check, use a qualified bench setup with the actual board revision, verified voltage and flash isolation. With no card and flash unavailable at reset, require BLDR descriptors, BuildWin Video050Loader and matching ROM bytes. Then verify a read-only SRAM-based identification and duplicate dumps after normal flash access is restored. The [SDK writer](https://github.com/matu6968/appotech-sdk/blob/main/boot/flasher.c) has no qualified 856015 restore path. Prove restoration on a spare separately before trusting the first permanent installation.
