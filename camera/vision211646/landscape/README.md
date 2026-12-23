# Pocket Dimensional 1000 · Vision 211646 · RAM launch

The C build uses the same PD_ZONE and full-size encounter as the public web engine. The default build has no landmark cache, SD driver, flash programmer or persistent installation. Two separate test builds can program internal NOR while running from RAM. The experimental build can drive the real thermal printer. The generic SDK printer capability flag is false even with this separate driver linked.

## Collection experiments · paused

The physical probe blocked on a second NOR ID. The read-only V3 check subsequently passed. See the [settings results](SETTINGS.md) and [private audit](../audit/) first. The following archives are historical, with no verified hardware retention.

* [Settings probe · 3511a86b8cbb8ee5](PD1000-SettingsTest-Mac.zip) uses `--mode probe`. Hold DOWN for three seconds only to authorize a permanent two-marker test. BACK cancels. No sensor or printer startup.
* [Collection game · 70fa9ebb867094a4](PD1000-Collection-Mac.zip) uses `--mode collection`. Only on a recognized device with both probe markers, a successful analysis saves the ID automatically, even if the receipt is discarded. The game reports UNSAVED if persistence is unavailable. A stock settings save may erase both copies. Only SHUTTER or PRINT at confirmation prints.
* For packaging, add the same mode name as the third positional argument to package_mac.py. The original PD1000-USB folder is the launcher template.

### Emulator evidence

| Read-only start | Write verified | Reloaded from snapshot |
| --- | --- | --- |
| ![Ready](evidence/pr.png) | ![Verified](evidence/pr2.png) | ![Retained](evidence/pr3.png) |

| First capture | Restart and M | Partial second record | Unmarked flash |
| --- | --- | --- | --- |
| ![New](evidence/analysis.png) | ![Known](evidence/known.png) | ![Recovered](evidence/recover.png) | ![Unsaved](evidence/none.png) |

![Emulated thermal receipt, rotated for reading](evidence/paper.png)

See the [boot and USB observations](../BOOT.md) for a comparison of the two 211646 units.

## Building the game

Run `python3 camera/vision211646/landscape/build.py --prefix /path/to/or1k-appotech-elf/toolchain/install` from the project root. Provide a neighbouring vision-print-cam clone with the pinned revisions available in its appotech-sdk and TinyUSB submodule histories. The script exports them into the ignored out/landscape directory. It uses the printer5 SDK build, capture and sensor paths, locally patched printer driver, stock delay loops, and the RAM layout of the Rust port. It replaces the printer test program's menu and photograph screen. Analysis uses the last locked preview. The full 640 × 480 still determines seed and contours. The preview is used as a fallback if there are no anchors in the still.

French at boot. Tap M to switch language, hold for sound. Hold BACK to switch lens. Aim at a distinct patch of texture for one second. SHUTTER or PRINT captures. Release and press either again to confirm printing. BACK discards. Timeout is one minute. Hold POWER for three seconds when idle. Do not disconnect during upload or printing. Do not use valuable storage, reformat a card or remove it while powered.

The current 736 × 384 layout places two vertical headings before a centred 560 × 384 crop. The vertical strip carries the locked X and Y profiles from the viewfinder. The ID is the stable catalogue number. The badge area stays empty while the camera has no persistent discovery record. Each label is left aligned, each value centred. The build applies continuous.patch to a clean printer5 export. The driver prechecks the heat share of each half and prints one continuous raster. One deadline of 22 ms per printed line gives 11.264 s for 512, 14.784 s for 672, 15.840 s for 720 or 16.192 s for 736. The 80-line final feed usually needs about 1.07 s at 13.34 ms per line. Its own 3 s deadline and independent 18 s supply cutoff both apply. At the maximum print budget, less than 1.808 s remains for the feed after setup. A compile-time check reserves 20 ms per feed line and 200 ms for other work. Deadlines are checked at half-line boundaries during printing and line boundaries during feeding. They are software guards. A timeout ends the job without a restart. Per-line thermistor readings can only reduce the pulse budget. The paper and hot-head stops still apply. Use `python3 check_continuous.py FILE.head` on a successful emulator --head-log. See the [editor](../../../lab/receipt/README.md). The 80-line feed remains separate. Motor steps and pulse limits are unchanged. Validate using the emulator before running on hardware. Repackage with `python3 landscape/package_mac.py /path/to/PD1000-USB /path/to/new-name.zip` from camera/vision211646 using the original launcher as template.

The colour build samples the 640 × 480 still's NV21 chroma before modifying its luma. A neutral signal uses the luminance descriptor alone. The emulator provides neutral chroma and does not validate colour on the physical camera. The earlier Mac packages use the same upload procedure. Build f9a1ec4b0c3b534c is the luma baseline and 1886866962f242e5 adds colour.

## Field names and steady lamp build

Earlier release. [Mac RAM launcher for 211646, build dbfdf56ad8811db5](PD1000-Fauna-Mac.zip) with 237 bilingual field names, 189 relief bodies, 12 original filament forms and 36 hybrids. Run Check-USB.command first, unmount the backed-up card volumes and follow README.txt in the archive. This is an experimental RAM build. It has only been run in the emulator. The Mac launcher passed its dry run.

Tap UP while aiming to toggle the steady lamp. The yellow bolt beside the percentage shows the requested state. Changing the light restarts the one-second lock. The light stays on through a still exposure, then switches off before analysis. It also switches off on lens change, shutdown or after 30 seconds. The timeout is a software precaution. The LED duty rating, temperature and battery draw have not been verified. Switch it off if the camera gets warm.

The 211646 stock image lists the ir device at 0x02078864. Its open and ioctl entries at 0x02002540 and 0x02002894 configure bank B mask 1 as an output and set the latch to 0 or 1. The game uses masked SDK writes only for PB0 and leaves the pin alone until requested. Test with paper clear of the slot and the printer idle.

See the [RAM exit procedure and permanent recovery requirements](RECOVERY.md) before considering any installation.

## If printing stops

A completed print returns to the viewfinder. The camera only shows an alert when it detects a problem. The first count is for image rows. The second count is for blank paper advance. ADC is the last raw reading from a printed line, not a temperature in degrees. It may be zero if nothing was printed.

* **Curved arrow · Fermer l’alerte / Dismiss alert** abandons the unfinished print and returns to the viewfinder. Closing the alert never moves the paper. M switches languages.
* **Printer key** is available only when an action appears, after a five-second pause. Release the key and press it once. The pause does not guarantee cooling. The driver checks the printer again before it can move or heat.
* **Finir le tirage / Finish print** prints just the remaining rows. Leave the strip in place. A fine seam is possible.
* **Finir l’avance / Finish feed** advances only the remaining blank rows. The print head stays inactive.
* **Réimprimer la photo / Reprint photo** restarts the interrupted image on a replacement roll. Replace the roll before pressing PRINT. **Réessayer / Try again** starts an image that had not yet begun.

One extra attempt is available per image. If no action appears, dismiss the alert. After one minute without a choice the camera discards the pending job. A stopped motor, paper slippage or a weak thermal mark may be invisible to the software.
