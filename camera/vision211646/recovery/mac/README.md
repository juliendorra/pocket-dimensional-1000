# First installation on Mac

[Download Pocket Dimensional for Mac](https://pd1000-update.juliendorra.chatgpt.site/PD1000-First-Install-Mac.zip?v=1.5) for a stock 211646 with 856015 NOR. The [public updater](https://pd1000-update.juliendorra.chatgpt.site) offers this single universal package under **First installation on Mac**. Unzip it and open **Pocket Dimensional.app**. Apple has not notarized this app. The 5E4015 variant is unsupported.

For a commissioned camera, open the [game chooser](https://pd1000-update.juliendorra.chatgpt.site) in Chrome or Edge. No Mac app, SD card or admin access is needed. The launcher bundles the same page for offline use.

## Mac 1.5

For a **stock** 211646 read the [one-time setup guide](../permanent/README.md) first. Use a fully charged camera, two matching original flash backups and a backed-up FAT32 card. With the camera off, insert the card. Connect one camera and turn it on. Open the app and check its result. If connected later, choose **Check again**. Close any files on the card. Choose **Load into RAM** and approve macOS access. No separate Python or Homebrew installation is needed.

The app never opens the card's files. USB storage mode (0219:3280) can persist after the volume is unmounted. The older script could claim the storage interface by detaching the kernel driver. Losing that interface with a mounted card can interrupt pending filesystem writes. The new launcher asks macOS to unmount the camera volumes normally so macOS can flush any pending writes.

- Checking only reads the USB registry, disk metadata and mount list. No automatic transfer.
- Match the stock camera across IOUSB and IOService by registry entry ID or matching location. If the exported registry omits media, query the camera’s IOKit descendants directly. Resolve only its descendants to one whole physical external USB disk. Check its identity again after the administrator prompt.
- If mounted, run normal diskutil unmountDisk for that disk only. No force, eject, format or operation on unrelated external drives. Verify the same device and no camera mounts before loading. Multiple disks, a changed identity during authorization or a busy volume stop the attempt.
- An already unmounted camera needs no diskutil metadata. If macOS cannot map the disk, **Volumes unmounted · Load into RAM** lets you confirm the unmount manually. Verify that only the camera’s volumes have been unmounted in Disk Utility. Keep the USB device connected. Cancel if unsure. This route issues zero unmount commands and refuses a detected mount. If macOS exposes no disk mapping, it relies on your confirmation and the stock USB checks. It cannot verify mount status independently.
- The USB transfer loads RC1 into RAM. BACK at STOCK OK cancels. PRINT then SHUTTER on the camera authorizes irreversible internal flash writes. Keep power connected. Only INSTALLED confirms success.

## USB failure before RAM launch

The owner reported a generic USB failure in 1.4 after authorization while the camera stayed on the original storage screen. The exact libusb error was discarded. This observation alone cannot distinguish discovery, permissions, a busy interface or a failed stock inquiry.

Version 1.5 waits 650 ms after the disk check and checks device identity and mount state again. Only a busy interface claim (libusb −6) on the same stock device can be repeated, at most three times. Detachment, stock inquiry, switching to the loader and writing the RAM image are never repeated by this change.

If the stock screen is still visible and **Try via Terminal** appears, the operator can explicitly start a new attempt in Terminal. It runs the same bundled runtime, verifies the kit and camera again and asks for `RAM` before using macOS sudo. Return cancels. No password is passed to the app. Once the handoff has been attempted, check the device screen and avoid retrying an unconfirmed transfer. The app shows a short local error summary. The Terminal route also prints the transfer log locally.

| Diagnostic | What was attempted |
| --- | --- |
| ENUM | Find the stock camera using libusb |
| DESCRIPTORS | Read the stock USB descriptors |
| DETACH | Ask macOS to release the storage driver |
| CLAIM | Obtain exclusive access to the interface |
| INQUIRY | Verify the stock storage response |
| LOADER | Switch to or verify the BootROM loader |
| RAM | Load or verify the temporary image |
| APP | Confirm the running installer |

## Build and verification

The application targets macOS 12 or later. Run `python3 package_app.py KIT.zip GAMES.html Launcher.zip` here with the pinned RC1 archive and bilingual page, Pillow and Inkscape. On Mac use Xcode command line tools. The Linux cross build uses Zig and rcodesign via ZIG and RCODESIGN. The cross build is ad hoc signed, without an Apple identity, CMS signature or notarization. macOS can block it.

The builder fetches the SHA-256 pinned CPython and libusb inputs in `runtime.py` or uses a prefilled PD_RUNTIME_CACHE. It combines native slices into universal binaries. The installed app uses only the bundled isolated interpreter and libusb, with PyUSB from the pinned kit. The app adapts temporary copies of the pinned host scripts to select bundled libusb, log stages and retry a busy claim. RC1 firmware and all device and readback checks are unchanged. The runtime includes dependency notices and libusb source.

Run `python3 -m unittest test_bridge` with Python 3.11+ for mock disk and transfer tests, then `python3 check_app.py Launcher.zip` to verify the kit, launcher layout and executable page hashes for both architectures. Test on a real Mac separately. The cross-build tests cannot establish actual USB behavior.

For an offline catalogue refresh, regenerate and test the public page, review its digest, update the page pin in `package_app.py`, then build and test the app. Place the resulting `PD1000-First-Install-Mac.zip` beside `index.html` in the Site release. Ordinary online game updates can ship independently.

## 1.2 startup repair

The 1.1 cross build crashed in `applicationDidFinishLaunching:` before any camera check. Our minimal NSObject declaration omitted the 64-bit class pointer. The compiler placed `Launcher.window` at offset zero. On the first assignment ARC tried to release the object header as a window. The ARM64 crash site matched the published binary. Version 1.2 reserves that first word on both architectures. The package check inspects the final Mach-O slices for window at byte 8 and body at byte 16. The RC1 installer archive is unchanged.

For a Mac smoke test, open the app with no camera attached. Confirm that the window stays open, change the language and open the guide. Checking the camera should report no device when dependencies are available. No RAM load or flash operation is required to test the repair.
