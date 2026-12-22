# Vision 211646 recovery policy

**Status — RAM only. No permanent image approved or supplied.** A successful RAM launch starts with memory already initialised. It cannot certify cold boot.

## Getting out of the current test

The settings probe and the read-only diagnostic omit USB initialisation and polling. Wait until the transfer is over and the screen is idle (BLOCKED or DONE). Hold POWER for three seconds, release, disconnect once off, then start stock again. For the stock USB route use a spare, backed-up FAT32 card the camera accepts. Unmount its volumes on the Mac before launching. Never interrupt a transfer or a BUSY screen. A RAM program disappears on power-off. A settings write, if performed by a different test, would persist.

Stock exposes storage (0219:3280) with a suitable card. The Mac launcher asks stock to enter the on-chip loader (1908:3319). Webcam mode (1908:3282) has no verified equivalent. The ROM survives a NOR replacement, but reaching it through stock depends on stock remaining runnable.

## Gates for a future installation

1. Resolve the physical probe mismatch. Make two independent read-only dumps of **this unit**, compare all 2 MiB, keep the originals and hashes offline, and map boot code, assets, calibration, settings and erase boundaries. Keep dumps private. Leave flight recording off. Never use another unit's dump as the restore master.
2. Prove an independent fallback **before changing any boot sector**. Test a documented board-specific forced-ROM entry with a read-only host and no card if available. Otherwise establish external SPI recovery with verified electrical isolation, voltage, ID and matching full reads. Rehearse restore and verify on a spare chip or sacrificial identical unit. No unverified pin shorting. Without an independent route, stay RAM-only.
3. Prototype a small first stage in RAM. Its cold-boot form must preserve the required vendor bootstrap and bring up only safe essentials. Keep printer supply and strobe off. Check for recovery before entering game code, even when the game is valid. POWER and SHUTTER share an ADC ladder. Test release of POWER followed by holding SHUTTER in a generous window, including USB power and battery starts. Verify entry to 1908:3319, host handshake, RAM diagnostic launch and return, without a card. Do not rely on the game, screen or its USB loop.
4. Reserve separate erase sectors for recovery, game and data. A routine updater must reject any overlap with recovery and data. Verify the game length, board, range and integrity before jumping. A missing or invalid game must enter recovery. If two complete game slots fit, write the inactive slot, verify by readback, commit redundant selection records last and roll back an unconfirmed boot. Otherwise require manual recovery for interrupted game updates. Two discovery records in the same erase sector cannot provide firmware rollback.
5. Exercise erased, partial, corrupt and valid-but-hanging games, damaged selection records and power interruption at every update boundary in simulation and on a spare. Test cold starts, deliberate rescue and complete factory restore on that hardware. Require a separate explicit decision before the first installation. That first transition itself can fail before the recovery code runs.

## Evidence and limits

Jonathan Perret's [211646 notes](https://github.com/jonathanperret/vision-print-cam/blob/9dde1701fa7e144fde5254ec4388d080da4fa6c8/AGENTS.md) document stock USB modes. In the pinned appotech-sdk a396dfd4, src/runtime.c and src/spi_boot.c check SHUTTER for 8192 ticks (250 ms) during SPI startup. boards/vision-211646/board.h documents the shared ladder and unverified trace sectors. tools/spi_image.py lists action and silvergear layouts only. The SDK's research/spi-boot-recovery.md records a different unit failing cold boot despite verified flash readback. None of that establishes independent recovery on this 211646.
