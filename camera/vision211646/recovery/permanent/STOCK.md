# What the factory loads and what it leaves in flash

The 497 KiB figure is a per-image choice. In the 211646 stock image the last nonzero application byte is at 0x7E5D7, leaving just 40 zero bytes before the next 512-byte boundary. The 994-block transfer is consistent with rounding the application up. We haven't established the maximum accepted by the ROM. Enlarging that transfer would require changing the factory header and reviewing the memory layout. Stage three leaves it alone.

All offsets below are flash addresses, with the end excluded. The owner's two earlier reads match the public reference through 0x1F8000.

| Interval | Contents |
| --- | --- |
| 0–0x2200 | 512-byte header and 8 KiB bootstrap |
| 0x2200–0x7E600 | 508,928 bytes copied to DDR at 0x02000000 |
| 0x7E600–0x7FA00 | 5 KiB including display and sensor configuration |
| 0x7FA00–0x7FC68 | 77 pairs of 32-bit little-endian relative offset and byte length |
| 0x7FC68–0x1F7D60 | 1,540,344 bytes of contiguous resource records |
| 0x1F7D60–0x1F8000 | 672 bytes of padding |
| 0x1F8000–0x200000 | Settings sector, photo area and final sector. The stock photo header reports zero usable photo slots. |

The first index word is 0x268, exactly 77 × 8 bytes. Each payload begins at 0x7FA00 plus its offset. All 77 records line up without gaps. They include 28 top-level JPEG records (547,474 bytes), 22 BMPs (411,710), eight PCM WAVE records including padding (140,852) and 19 other records (440,308). The latter include the build string and some tables whose interpretation is incomplete. Counting embedded JPEG start sequences also counts thumbnails and false positives. These are factory resources, not 28 pictures taken by the owner.

An instrumented four-second run of the original firmware in Jonathan Perret's emulator logged 39 read commands starting beyond the initial load. At 0x0202A0C4 the application reads the display record at 0x7E600, then the panel name and commands. It reads settings at 0x1F8000 and 0x1F8100. It fetches index entry 68 at 0x7FC20 followed by a JPEG at 0x1C1374, and entry 48 at 0x7FB80 followed by a WAV at 0x1905B7. It also reads sensor tables at 0x7EC54 and bitmap pixels at 0x1475F1. These are selective SPI reads after startup. The trace does not establish that the factory runs executable overlays in those areas.

**Correction to our blank-sector assumption.** All twelve all-FF sectors before 0x1F8000 are inside record 42, a 320 × 240, 24-bit BMP at 0x1475BB–0x17F9F1. White pixel data looks like erased NOR. None can be assumed to be disposable. This also applies to the seemingly empty spaces discussed in earlier SD loader research.

The current 210,584-byte PD1000 payload ends at 0x5A698. Programming its final sector through 0x5AFFF does not touch the factory media. A maximum-size replacement does take over that area. The new firmware carries the panel and sensor data it needs. Keep both owner backups for stock restoration.

Reproduce with `python3 recovery/permanent/stock_map.py "$VPC" "$ROM"` using the pinned source checkout, public ROM, Pillow and rustc. See [Jonathan's stock notes](https://github.com/jonathanperret/vision-print-cam/blob/1d6d5aa/dumps/README.md) and [sensor analysis](https://github.com/jonathanperret/vision-print-cam/blob/1d6d5aa/re/sensor/notes.md).
