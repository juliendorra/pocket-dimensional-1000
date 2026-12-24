# Vision Print Camera 211646 · boot and USB observations

These notes distinguish what we saw on the camera, what the factory image describes and what we tested in simulation. The repository includes temporary RAM builds and the [permanent RC1 layout](recovery/permanent/README.md#what-webusb-replaces). The owner reports a [successful installation and game update](recovery/PERMANENT.md#cold-start-and-hunt-2) on one 856015 unit.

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

## Three different SD card paths

| Path | Requires | Evidence and limits |
| --- | --- | --- |
| Stock video player and RAM launcher | A working factory application and its video player | Jonathan’s team [reports a hardware run](https://github.com/jonathanperret/vision-print-cam/blob/42af1b54d93ff6d209cfd563af03de43e8d6bbe3/AGENTS.md#L141) on a 211646. This starts software temporarily. The launcher does not install RC1 or demonstrate persistent flash replacement. |
| Factory SD updater | The stock application reaching its boot-time update code | [Static analysis](https://github.com/jonathanperret/vision-print-cam/blob/42af1b54d93ff6d209cfd563af03de43e8d6bbe3/re/stock-updater.md) indicates whole-chip erase before programming, without checking the input image first. The card-ready condition at startup remains unverified. Keep factory update files off normal cards. A .pd2 is an application package, never a whole-chip image. |
| BootROM SD boot | The processor choosing SD during reset | [Direct emulator invocation](https://github.com/jonathanperret/vision-print-cam/blob/aed8eb8/re/flash-replacement.md) demonstrated the reader. Whether a real 211646 selects it with damaged flash is still unknown. |

The first two paths depend on factory code. Neither is an independent rescue path if that code no longer runs. On a converted camera, use the resident [RC1 WebUSB updater](recovery/permanent/README.md#what-webusb-replaces) for game changes. The stock video player is no longer the running application.

## Status

Once RC1 is installed, the independent updater can replace stage 4 without a card. It runs before the game and has its own USB interface. A working stock USB path, an emulator test and a guaranteed way to restore a camera after interrupted installation are separate milestones. Independent restoration on this board still requires hardware validation. Do not interrupt a transfer, remove a card while powered or use another unit's firmware as a restore image.

See the [factory flash map and startup choices](FLASH.md) for the resource directory, the initial copy boundary and the trade-offs of a shorter or longer copy.

## How much of the second camera is new?

The two 2 MiB reads from the second camera matched each other. The 64 KiB BootROM dump matched the [published reference](https://github.com/jonathanperret/vision-print-cam/tree/9dde1701fa7e144fde5254ec4388d080da4fa6c8/dumps) byte for byte, including the zero-filled beginning. The readable dumps cannot reveal code hidden in that range.

The two flash images agree in 2,097,146 of 2,097,152 bytes. All six differences are outside the executable and media.

| Changed bytes | Interpretation |
| --- | --- |
| Three | Language, print density and print mode |
| One | The resulting settings checksum changed in its low byte |
| Two | Part of an allocator pointer in padding copied from RAM when the factory formatter rounded 4,016 bytes up to 4,096 |

The meaningful photo header agrees and reports zero photo slots. No user photographs were identified. The flash part reports its JEDEC ID in response to a separate hardware query. Neither image encodes the difference in chip brand through those six bytes.

Use the published reference for emulator fixtures. Preserve each unit's own full backup offline for any restoration. The owner-specific reads, checksums, preferences and raw USB logs are unnecessary to reproduce the experiment.

## Can WebUSB start the first installer?

[Check WebUSB access](https://pd1000-update.juliendorra.chatgpt.site) in a top-level desktop Chrome or Edge tab with an idle camera. Unmount any camera card volumes first. The optional check requests permission and reads the selected device's interface descriptors. On the expected active mass-storage configuration it asks to claim the interface, then releases and closes it. It sends no SCSI command, changes no USB configuration and transfers no application data.

| Mode | Interface | Consequence |
| --- | --- | --- |
| Factory storage | 4, class 08, subclass 06, protocol 50 hex | A normal web page cannot claim the protected storage interface. |
| ROM loader | 0, same storage class and protocol | A second protected interface would be required even after a successful reboot. |
| RC1 updater | Vendor class FF | WebUSB can request the interface. The updater ID is verified separately before sending an application. |

WebUSB can hide a device altogether. A cancelled chooser or an unavailable interface does not demonstrate a missing camera. A successful claim alone does not establish a working RAM transfer. See the [WebUSB protected interface classes](https://wicg.github.io/webusb/#protected-interface-classes) and [upstream USB descriptors](https://github.com/jonathanperret/vision-print-cam/blob/9dde1701fa7e144fde5254ec4388d080da4fa6c8/tools/camusb.py). Use the native Mac launcher for the stock-to-RAM step. Do not disable browser protection or detach drivers to try to enable WebUSB.
