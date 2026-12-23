# Vision 211646 · Factory flash and startup choices

The camera has 2 MiB of SPI flash. Startup copies **497 KiB** to RAM, and the factory application reads other data over SPI as it needs it. The startup length, storage capacity and amount of executable code that fits in RAM are three separate quantities.

## Why 497 KiB?

The [factory header](BOOT.md) describes 994 blocks of 512 bytes, starting at flash offset `0x2200`. The copy ends just before `0x7E600`. The last nonzero application byte is at `0x7E5D7`, leaving 40 zero bytes. This is consistent with rounding the build up to a whole block. The maximum length accepted by the processor remains unknown.

The count belongs to the image header. Changing the count would leave the 8 KiB bootstrap program itself unchanged, but would still change critical startup data. A 512-byte transfer block and a 4 KiB flash erase sector are different units.

## Where the rest goes

All ranges exclude the upper address. The figures come from [Jonathan Perret’s published 211646 image](https://github.com/jonathanperret/vision-print-cam/tree/9dde1701fa7e144fde5254ec4388d080da4fa6c8/dumps).

| Flash range | Bytes | Contents |
| --- | ---: | --- |
| `000000–002200` | 8,704 | Header and bootstrap |
| `002200–07E600` | 508,928 | Startup copy |
| `07E600–07FA00` | 5,120 | Includes display and sensor configuration |
| `07FA00–07FC68` | 616 | Resource directory |
| `07FC68–1F7D60` | 1,540,344 | Factory resources |
| `1F7D60–1F8000` | 672 | Padding |
| `1F8000–200000` | 32,768 | Settings, photo area and final sector |
| **Total** | **2,097,152** | **2 MiB** |

The 77 directory entries are little-endian pairs of 32-bit relative offsets and lengths. Add the offset to `0x7FA00`. The records cover 28 JPEGs, 22 BMPs, eight PCM WAVE records and 19 other records, including tables still under study. The stock photo header reports zero usable photo slots.

A four-second run of the factory image in [vpcemu-rs](https://github.com/jonathanperret/vision-print-cam/tree/9dde1701fa7e144fde5254ec4388d080da4fa6c8/emu-rs) showed 39 SPI read commands starting beyond the initial copy. Entry 68 was followed by the JPEG at `0x1C1374`, and entry 48 by the WAVE at `0x1905B7`. These reads show how the application gets media after startup.

**An apparently empty sector can hold useful data.** All twelve all-FF sectors before settings fall inside the same 320 × 240, 24-bit bitmap, directory entry 42. The bytes encode white pixels.

## Three choices for a custom application

| Initial copy | Benefit | Cost |
| --- | --- | --- |
| Shorter | Less data to transfer before the application starts. Useful when the application reads most data on demand. | Changes the startup header. Every instruction and record needed before the first independent SPI read must still be available. |
| Factory length, 497 KiB | Preserves the known startup parameters. Leaves room for code and tables within the copied range. | Some data may be read twice if the application fetches it again over SPI. |
| Longer | More code and resources available in RAM immediately on entry. | Changes the startup header, transfers more bytes and may overlap RAM used for other purposes. |

**Keep the stock length as the baseline.** The copy length alone creates no additional storage. A shorter transfer could reduce startup work, but physical timing requires measurement.

### Why one block matters

If a program expects a 56-byte record in the initial RAM copy, stopping at the first byte of that record copies zero bytes of it. One more 512-byte block includes the whole record when it starts on that boundary. The original bytes remain in flash in both cases. A program that can independently read the record over SPI can use a shorter copy.

This example explains a custom layout. The unmodified factory application needs its own complete startup image. No alternate length has been qualified on this physical camera.
