# Settings experiment · 211646

The RAM probe and the collection game are separate experiments. No physical test has been done. Use a fully charged spare 211646 with a verified flash backup. Use a backed-up spare FAT32 card for USB launch only. Never hot-swap. Never deliberately cut power on hardware.

## What the original firmware does

The 2 MiB published stock-flash.bin at Jonathan Perret's 9dde170 has SHA-256 `10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c`. With the application at 0x02000000, 0x02003058 sums 127 little-endian words, matching 0x9b000bec in the last word of the record at 0x1F8000. The save at 0x020030AC erases the entire 4 KiB sector and programs the first two 256-byte pages. The loader is at 0x020032D4. Only this dump establishes that the trailing 14 pages are erased. This is no guarantee of future availability.

The next sector at 0x1F9000 contains a photo header with capacity 0x6000 and zero slots. The formatter at 0x02037824 divides the capacity by 0x14000. No persistent photo capacity is apparent in this configuration. No PD1000 write touches that area. No pictures, time, place, or individual capture history go into this store.

## Trial sequence

1. Build with `python3 build.py --mode probe` using the toolchain in README.md or use PD1000-SettingsTest-Mac.zip. Check its README and run Check-USB.command. Unmount the card volumes, keep USB connected, then run Launch.command. The transfer only loads RAM. This build has no USB command server, sensor startup or print job.
2. Check for READ OK. With buttons released, BACK cancels. No automatic write. On a suitable test unit only, hold DOWN for three seconds to authorize the two permanent page programs. Check for BOTH MARKS VERIFIED. On any failure stop, keep a record of the screen and investigate.
3. When idle, hold POWER for three seconds. Boot stock normally and relaunch the same probe. BOTH MARKS PRESENT checks retention. If it says READ OK again, the marks disappeared. Do not write again. Also test a normal stock settings save and check for retention. Expect both marks to be lost if the device erases this sector.
4. Only a separate collection build recognizes the two markers as permission to save. Keep using the default build if you want no discovery writes.

Checks include the SDK JEDEC ID, FNV-1a on the stock prefix through 0x7E5FF, the settings checksum, two identical sector reads, and blank space before the first test. These are compatibility checks. Verify the model yourself. The driver excludes the erase and remote SPI handlers. The test only programs seven bytes at 0x1F8200 and seven at 0x1F8900. Each step reads back and compares the entire sector. It refuses to repeat a partial probe.

## Limits of redundancy

Each bank occupies seven pages. Each page contains 34 seven-byte slots and 18 unused bytes. Slot zero is the test marker. Slots 1–237 are fixed discovery IDs. A complete codeword holds PD, format/bank, ID and complement, A5 5A. A blank or partial prefix never marks a discovery. After a successful first copy, the second is written separately. A surviving complete copy suffices. A torn prefix is skipped. Unknown bytes block all writes. Existing complete pairs cost no extra programs. Each discovery is monotonic. There is no erase, reset, recycling or preference change command.

Both banks share the same erase domain. A stock settings save, a whole-sector fault or a brownout affecting unrelated bytes may destroy both. Interrupted programming can leave an arbitrary bit pattern. Unrecognised damage disables saving. Byte-prefix tests do not model those physical effects or validate repeated partial-page programming on this chip. This experiment cannot promise permanent retention across stock boots.

For host fault injection, compile test_discoveries.c using cc -O2 with and without -DPD_PROBE. Run each executable with the published stock-flash.bin path. The fixtures are RAM copies only.

## Checking real backups when a test camera is available

[Jonathan Perret's read-only camdump.py](https://github.com/jonathanperret/vision-print-cam/blob/9dde1701fa7e144fde5254ec4388d080da4fa6c8/tools/camdump.py) with its upstream dependencies reads the entire device twice. Keep both passes private. The Mac launchers do not create backups. Use the included repository script offline before the probe, then again with fresh passes after the probe and normal stock boot, before running the collection build.

```sh
python3 check_probe.py before/flash-1.bin before/flash-2.bin
python3 check_probe.py before/flash-1.bin before/flash-2.bin --after after/flash-1.bin after/flash-2.bin
```

This comparison never opens USB or writes to the files. A stock change between captures is also a difference. Investigate it before any further trial. Proving retention across a probe reboot in the emulator says nothing about a particular stock boot on hardware.
