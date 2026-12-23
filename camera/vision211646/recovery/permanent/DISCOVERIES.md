# Discovery tracking on the installed 211646

The first successful analysis of a species records its DID, even if the player leaves without printing. The screen and paper share that result. A first capture gets a highlighted **NEW** or **NOUVELLE**. Later captures show **KNOWN** or **CONNUE**. A failed capture or a scene without a signal adds nothing. Printing again does not record another discovery.

The analysis footer shows the number of distinct saved DIDs out of 237. It counts the bits in the accepted snapshot after the current find. A repeat does not raise the total. If the save status is unknown the counter stays hidden. No extra storage or receipt space is used.

This list starts with the first compatible game. Earlier builds left no history to import. Changing language, powering off or swapping games through RC1 preserves it. Restoring a complete flash image can replace the list. Browser discoveries are separate. No SD card, photos, coordinates or clock values are required. Older snapshots can reveal the order of recent discoveries.

## Two separate erase sectors

The [stock map](STOCK.md) reports zero usable photo slots. Both sectors below are blank in the reference image. The [owner comparison](../PERMANENT.md) found differences in the settings and photo header sectors only. This allocation is specific to the converted camera. A factory photo formatter or arbitrary replacement firmware could reuse the space.

| SPI NOR offset | Owner |
| --- | --- |
| 0x026000–0x1F7FFF | RC1 application descriptor and slot |
| 0x1F8000–0x1F8FFF | Original settings, preserved |
| 0x1F9000–0x1F9FFF | Original photo header, preserved |
| 0x1FA000–0x1FAFFF | Discovery bank A |
| 0x1FB000–0x1FBFFF | Discovery bank B |
| 0x1FC000–0x1FFFFF | Outside the discovery writer |

Only the cold-start Hunt target enables this driver. It checks the 856015 chip and clear status, the RC1 entry redirect, and the installed descriptor including board, version, sizes, state, CRC and matching build ID. The staged SDK driver limits writes to an aligned 256-byte page inside the banks and erases to the two sector bases. It exposes no general USB flash command. Existing RC1 app updates stop below 0x1F8000. Other applications must respect this reservation.

## Recovery rule

Each bank holds sixteen complete snapshots. Page bytes 0–7 hold PDID, version 1, bank, slot and 237. Bytes 8–37 are the 30-byte bitmap, starting with DID 1 at the low bit of the first byte. The top three bits of the last byte are zero. Bytes 38–41 hold the little-endian CRC32 of bytes 0–37. Bytes 42–247 stay erased. The last eight bytes repeat the header to detect incomplete pages.

1. Read each bank twice. Skip recognizable damaged records. Reject unstable reads, foreign content and conflicting histories. Within each journal every valid snapshot must contain all earlier finds.
2. Discoveries only accumulate. The valid superset is the latest list, even after a rollover. Never renumber or recycle DIDs. A future reset or incompatible catalogue needs an explicit migration.
3. Append the new list to the older copy first. Check the entire sector and re-read the journal. One verified copy commits the discovery. Mirror it to the other sector. A healthy repeat costs no program or erase cycles.
4. A full sector may be erased only after checking that its peer holds every previously committed find. Verify the erase before writing page zero. A complete run of 237 discoveries uses 474 page programs and 14 erases per sector without faults.
5. A surviving copy can repair a lagging mirror on the next analysis. A failed first commit or an unsafe storage check shows **UNSAVED** or **NON SAUVÉE**. A mirror failure after one committed copy leaves the result intact. Ambiguous damage can block saving. Loss of both copies cannot be recovered.

## Regression checks

From camera/vision211646, build [the cold game](README.md#current-game-build) first for the emulator check. The host test needs only a C compiler.

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror recovery/permanent/test_discovery.c -o /tmp/pd-discover-test
/tmp/pd-discover-test
python3 recovery/permanent/test_discovery_boot.py "$VPCEMU" "$VPC" "$ROM" \
    out/permanent/recovery.fixture out/permanent/hunt-cold.pd2
```

The host model interrupts sequential programming and erasing at 9,731 byte boundaries across first find, append and rollover. It checks all DIDs, repeat suppression, CRC damage, a missing copy, inconsistent reads and unrelated records. The emulator test generates a textured scene, checks both first pages, forces both banks to roll over, then reboots and checks for a repeat without writes. It requires vpcemu-rs with flash-id and flash-out support.

These tests model logical interruptions. Physical brownouts can affect individual cells in other patterns. Never deliberately interrupt a real save. For a hardware check, capture a well-textured scene, note the DID and print. Power off normally when idle. Repeat with the same DID and compare both the LCD and the paper.
