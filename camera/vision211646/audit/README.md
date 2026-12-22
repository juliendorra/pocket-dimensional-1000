# Vision 211646 · Private audit for Mac

Run only on this model, with the original firmware installed. This tool compares the entire internal flash to Jonathan Perret’s published 211646 image from commit 9dde170. The package includes comparison hashes, with no stock flash dump. The reader runs in SRAM. There is no flash writer, game, printer operation or upload.

1. Return to stock first. At DONE or BLOCKED on the idle diagnostic, hold POWER for three seconds. Disconnect when off. Charge the battery. Use a spare backed-up compatible FAT32 card, inserted with power off. Do not format a console card.
2. Connect just this camera with a USB data cable. Run Check-USB.command. Expect 0219:3280. In Disk Utility, unmount the camera card volumes. Leave the USB device connected. Do not eject.
3. Open Audit.command in the extracted folder. Read the prompts, press Return and enter the Mac administrator password locally for USB access. Requires Python 3.9 or later and Homebrew libusb. The launcher is unsigned. If macOS blocks it, review the source and verify the download before deciding whether to approve this file in Privacy & Security. No global setting change is needed.
4. The display can go dark. Watch Terminal for both passes. Do not interrupt power, disconnect or remove the card. After COMPLETE, power-cycle to return to stock. If it stops with an error, save the Terminal output. Do not attempt a write.
5. The private dated folder under ~/Backups/print-camera-211646/ contains bootrom.bin, flash-1.bin, flash-2.bin and report.txt. Keep a second copy in another safe location. The dumps could include private data. Share only report.txt for initial comparison. It contains hashes, address ranges, chip ID and comparison results. It contains no raw images, settings or paths.

Addresses in the report are hypotheses from the reference unit. Two matching reads establish reproducibility. They cannot establish write compatibility or prove a restore path. This is a flash and BootROM comparison, not a physical inventory of every part on the board.

## Reproduction

Use the PD1000-USB launcher source, tbelbek/luxorparts-kdc030d-re c3850025 and the public stock-flash.bin. Run package.py with those three paths. The dry run verifies files without opening USB. The host loop is adapted from Jonathan Perret’s camdump.py. reader.py is the read-only subset of Tughan Belbek’s flstub.py with the programming, erase and write-enable code removed. The supplied reader.bin is generated from it and stub_build.py. See the accompanying licences. The project source is at https://github.com/juliendorra/pocket-dimensional-1000/tree/main/camera/vision211646/audit
