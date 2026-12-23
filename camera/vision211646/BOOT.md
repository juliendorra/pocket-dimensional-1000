# Vision Print Camera 211646 · boot and USB observations

These notes distinguish what we saw on the camera, what the factory image describes and what we tested in simulation. The game in this repository is a temporary RAM build. No permanent installation has been verified.

## Two units with the same model number

| Observation | Evidence |
| --- | --- |
| Jonathan Perret’s unit has a 2 MiB SPI NOR identified as `5E4015`. | [Upstream hardware inventory](https://github.com/jonathanperret/vision-print-cam/blob/c81ece89159d3bf1eba0f13f91fea6e808886317/AGENTS.md#L25-L31) |
| The second 211646 reported `856015` three times. Its two 2 MiB reads agreed. | Physical read-only check and comparison of the owner's backups. The SPI ID describes the flash device. The screen has its own interface. |
| The read-only check passed after accounting for the other ID. | Byte reads matched repeated DMA reads. The earlier guard assumed `5E4015`. Passing a read check establishes no erase or programming compatibility. |

The reason for the different part is unknown. A common retail label does not guarantee identical flash hardware. Identify the actual component before assuming voltage, protection, programming or erase behavior. Keep the original backup for each unit separately.

## What happens at startup

The processor contains the BootROM. During normal startup, it reads the external flash header and runs the factory bootstrap to prepare memory. The stock header describes an application beginning at flash offset `0x2200`, with 994 sectors of 512 bytes (497 KiB). It loads at `0x02000000` and enters at `0x02000418`. See [the upstream boot analysis](https://github.com/jonathanperret/vision-print-cam/blob/c81ece89159d3bf1eba0f13f91fea6e808886317/sdboot/README.md#L69-L89).

The normal USB personality is selected by the running stock firmware. A successful RAM launch on a working camera establishes that this chain can run. It does not show that a computer can reach the same loader when the startup code is damaged.

## What a Mac sees

| Condition | USB VID:PID | Interpretation |
| --- | --- | --- |
| Factory system with an accepted FAT32 card | `0219:3280` | Mass storage. This is the starting mode for the stock USB RAM launcher. |
| Factory system without a card | `1908:3282` | Webcam mode on the second unit, consistent with the [upstream USB notes](https://github.com/jonathanperret/vision-print-cam/blob/c81ece89159d3bf1eba0f13f91fea6e808886317/AGENTS.md#L60-L66). |
| Loader after a software handoff, or SDK application | `1908:3319` | The two share a number. Check the actual interface and response to distinguish them. |

With no card, powering on before and after connecting the cable both produced the webcam display. In one 30-second passive observation, the macOS USB and service registry views each saw the same webcam ID appear and disappear. Both finished without read errors (264 and 30 samples respectively). Neither observed `1908:3319`. The two views describe one camera. Sampling can miss a short event. A normal boot with working flash cannot establish the behavior of a failed boot.

## Status

Card-free replacement of a broken application remains a design goal. A working stock USB path, an emulator test and a guaranteed way to restore a camera after interrupted installation are separate milestones. Independent restoration on this board still requires hardware validation. Do not interrupt a transfer, remove a card while powered or use another unit's firmware as a restore image.

See the [factory flash map and startup choices](FLASH.md) for the resource directory, the initial copy boundary and the trade-offs of a shorter or longer copy.
