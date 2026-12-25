# First installation on Mac

[Download Pocket Dimensional for Mac](https://pd1000-update.juliendorra.chatgpt.site/PD1000-First-Install-Mac.zip) for a stock 211646 with 856015 NOR. The [public updater](https://pd1000-update.juliendorra.chatgpt.site) offers this single universal package under **First installation on Mac**. Unzip it and open **Pocket Dimensional.app**. Apple has not notarized this app. The 5E4015 variant is unsupported.

For a commissioned camera, open the [game chooser](https://pd1000-update.juliendorra.chatgpt.site) in Chrome or Edge. No Mac app, SD card or admin access is needed. The launcher bundles the same page for offline use.

For a **stock** 211646 read the [one-time setup guide](../permanent/README.md) first. Use a charged camera, two matching backups, one supported camera on USB and a backed-up FAT32 card. Unmount its volumes without ejecting the device. Check camera reads macOS USB and mount information. If macOS cannot map the disk, manual verification is required. The RAM action requests authorization through macOS and repeats the checks. The installer will only change startup after physical confirmation on the camera. Never use first installation to update a game. The stock path requires Python 3.9+ and Homebrew libusb.

The application targets macOS 12 or later. Run `python3 package_app.py KIT.zip GAMES.html Launcher.zip` here with the pinned RC1 archive and bilingual page, Pillow and Inkscape. On Mac use Xcode command line tools. The Linux cross build uses Zig and rcodesign via ZIG and RCODESIGN. `python3 check_app.py Launcher.zip` checks the bundle and both slices. The cross build is ad hoc signed, without an Apple identity, CMS signature or notarization. macOS can block it. No Mac runtime or device test is claimed.

## Release check

Version 1.1 embeds a snapshot of the three-game chooser. The first-install RC1 kit stays pinned independently in `bridge.py`. For an offline catalogue refresh, regenerate and test the public page, review its digest, update the page pin in `package_app.py`, then build and test the app. Place the resulting `PD1000-First-Install-Mac.zip` beside `index.html` in the Site release. Ordinary online game updates can ship independently.
