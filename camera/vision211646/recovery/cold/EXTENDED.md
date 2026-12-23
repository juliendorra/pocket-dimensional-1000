# Lifting the 348 KiB limit

The first PD1000 cold launcher imposed this limit on itself. The 211646 has 2 MiB of SPI NOR and 4 MiB of volatile RAM. The factory header asks startup to copy 994 blocks of 512 bytes from flash 0x2200 to RAM 0x02000000. That 497 KiB transfer stops at flash 0x7E600 (exclusive). The old selector could only look at that copy. Subtract the 147.5 KiB before the game and round the end down to a whole sector, losing another 1.5 KiB. That leaves 348 KiB. This was convenient for an initial experiment because the selector needed no SPI driver. It was never a chip limit.

## Stage three

The original header and bootstrap still load exactly the same bytes. The redirect in the factory application calls our selector. A SHUTTER request bypasses every game read. BACK goes to the ROM loader. The independent WebUSB program remains entirely inside the original load window. Its expected digest is embedded in the selector. A bad game falls back to this program. If recovery is requested and the WebUSB program fails its digest, the fallback is the ROM loader.

For a v2 game the selector validates its descriptor and uses the SDK's guarded SPI read path. It reads up to 4096 bytes per iteration into fixed RAM banks, maintains a running CRC, and checks for the receiver marker in code. The optional final asset range passes through a reusable buffer for validation. The game can later open the SPI reader, read its validated descriptor at PD_META_AT and call pd_read_resource for slices. Shutdown restores the controller before handoff. The trampoline clears the unused RAM tails and scratch windows, flushes caches and starts the game. Failures before handoff never execute partial code. V1 retains its original 348 KiB bounds.

| Flash interval, end excluded | KiB | Purpose |
| --- | ---: | --- |
| 0x000000–0x027000 | 156 | Header, bootstrap, entry, selector, USB program, descriptor and gaps |
| 0x027000–0x1F8000 | 1860 | One game including optional resource data |
| 0x1F8000–0x200000 | 32 | Preserved settings and photo area |

The SPI reader addresses the entire 2 MiB. The game cannot occupy all 2 MiB. The new slot reuses stock assets such as the panel tables. Restoring stock requires the owner's backup. Keep factory users' data outside test images. The larger slot is independent of the legacy 1 MiB WebUSB RAM protocol.

V2 uses a 56-byte little-endian descriptor at 0x26000. The words are PDC1, board 211646, version 2, confirmed state 3, code length, data length, payload CRC32, 16 ASCII build ID bytes, media length, resource length and CRC32 of the first 52 bytes. The payload concatenates code, data, optional media and optional resources with no padding. RAM destinations are 0x02180000 (128 KiB), 0x02220000 (768 KiB) and 0x022E0000 (1152 KiB). All lengths combined must fit 1,904,640 bytes. This doesn't enlarge the executable bank to 1,860 KiB. Use a matching linker layout. Don't fill memory a running app needs as scratch. CRC and a receiver marker check structure and accidental corruption. Neither authenticates a release.

## Offline verification

After building the paired v1 WebUSB fixtures per README, run from camera/vision211646.

```sh
python3 recovery/cold/extended.py
python3 recovery/cold/check_extended.py "$VPC" "$ROM" "$SCENE"
```

The two capacity tests use real survey game code with deterministic synthetic padding in RAM banks or flash assets. They inspect DDR at the handoff instruction before the game reuses memory and require a first sensor frame. The instrumented Jonathan emulator reports attempted flash writes, provides the 856015 ID, models camera input and snapshots RAM. It does not model real USB enumeration, electrical faults or NOR programming times. The bench uses only the public reference. Do not upload EMU-ONLY images.

## RC1 initial copy length experiment

The header at flash offset 0x28 contains the little-endian count of 512-byte blocks. BootROM loads them from sector 17 (0x2200) into RAM at 0x02000000 after the DDR initialization hook. The 8 KiB vendor bootstrap and the RC1 programs were identical in these tests. Only the count changed between the normal-boot cases.

| Blocks | KiB | First excluded flash offset | Normal result | SPI bytes exchanged in 6 simulated seconds |
| ---: | ---: | ---: | --- | ---: |
| 287 | 143.5 | 0x26000 | Updater | 155,664 |
| 288 | 144 | 0x26200 | First frame | 366,974 |
| 994 | 497 | 0x7E600 | First frame | 728,446 |
| 1536 | 768 | 0xC2200 | First frame | 1,005,950 |

The selector uses the descriptor directly from the initial RAM copy. The v2 descriptor ends at 0x26038 exclusive, so the first whole block covering it brings the total to 288. With 287 blocks even a good game went to the updater. This lower bound applies to RC1's v2 layout only. The legacy v1 path also expects its payload in the initial copy. In each successful v2 case the selector issued 52 SPI reads for the 210,584-byte payload. SPI traffic fell by 361,472 bytes with the shorter copy. All three reached the first frame at 5.0649 simulated seconds. Physical timing and power savings are unknown.

For reproduction, use the stock-mode bench built by `recovery/permanent/test.py` with its `installed(base, hunt)` fixture, default scene, and the block counts above in temporary copies. Run each normally for 6 s, then separately for 4.5 s with the SHUTTER input at 0.8 s for 0.25 s or with bit zero flipped at flash offset 0x27001 before startup. Both alternate cases reached updater 51bd03acc6aec954 at each length. At 287 blocks the missing descriptor alone explains that result. The final NOR matched the corresponding input in all 12 cases. No printer head activity, SD command or exception was logged. The ROM model starts at SPI boot and stubs some undumped routines. Reaching updater code does not test physical USB enumeration.

Keep the factory count for RC1. A shorter copy reduces duplicate reads but adds a first-sector change and affects v1 compatibility. Even though 994 to 288 only clears bits, another program on that page needs qualification. Switching to 1536 requires setting bits and would ordinarily require erasing the sector containing the header and part of the bootstrap. It also extends the initial RAM copy into the later capture workspace. A larger permanent recovery program would need its own flash allocation and RAM review. Changing the count alone leaves the v2 slot at 1,860 KiB. No installer or firmware change was made.

### Why a half-kibibyte changes the result

The initial transfer starts at flash offset `0x2200`. The current selector reads a 56-byte description of the installed game from the resulting RAM copy. The descriptor identifies the board and build, gives the section lengths, and carries checksums. The game itself starts in the next 4 KiB sector.

```text
Flash        0x2200                   0x26000  0x26038  0x26200   0x27000
             | startup and updater    | record | padding          | game …
287 blocks   [------------------------)          record missing
288 blocks   [------------------------------------------)         record present
```

- **143.5 KiB** equals 287 × 512 = 146,944 bytes. Add `0x2200` to obtain the first excluded address, `0x26000`. The last byte copied is `0x25FFF`. None of the descriptor is in the startup copy. RC1 sees no valid descriptor and opens WebUSB. No game bytes need to be corrupted for this to happen.
- **144 KiB** adds one 512-byte block. Its first 56 bytes hold the entire descriptor, leaving 456 bytes. The selector now has enough information to fetch the game independently over SPI. No game payload bytes are in this initial copy.
- **497 KiB** preserves the factory header and remains the selected configuration. The selector can fetch the game even if only part of it falls inside the copy.
- **768 KiB** preloads more data into RAM. Storing useful additional startup code there would require a new allocation and review of overlapping buffers. The experiment alone adds no features.

A future selector could read the descriptor directly over SPI. That would move the boundary again and add a dependency on the flash reader before selecting the game. The 144 KiB minimum belongs to this build and layout.
