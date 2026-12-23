# Settings experiment · 211646

This page describes the historical stock settings experiment. [Installed Hunt on RC1](../recovery/permanent/DISCOVERIES.md) uses two separate sectors in the unused photo area and leaves the settings sector and photo header intact.

**Write trial suspended.** The first physical unit reported CHECK FAILED - BLOCKED. Read Only V2 returned SPI 3 ID 856015. The pinned SDK expects 5E4015 and stops before reading status. Do not interpret SR 00 as a protection measurement. The error was reproduced by changing the emulator's JEDEC response alone. Use the [private Mac audit](../audit/) to check the actual layout and make a backup before considering further experiments. The reference camera's addresses are unconfirmed for this unit.

[Read Only V3](PD1000-ReadOnly-V3-Mac.zip) is an optional on-camera diagnostic. It accepts both IDs only in the read-only build, repeats identification three times and has no flash writer. Use a spare backed-up card for RAM launch. Wait for DONE or BLOCKED, photograph the screen, then hold POWER for three seconds when idle. Do not retry the marker test or use the collection build.

Build with `--mode diagnose` and package with the third argument `diagnose`. SPI 0 means successful initialization. PREFIX covers the original guard. BOOT and APP divide it at 0x2200. SAVER covers the stock settings routines at 0x5258–0x558F. DIFF indicates a different fingerprint. DMA checks duplicate sector reads and BYTE READ checks a second transfer method. SUM compares the first 127 words against STORED. TAIL counts non-erased bytes after the settings. No reference fingerprint covers every device revision.

The RAM probe and the collection game are separate experiments. The physical test stopped before programming. Use a fully charged spare 211646 with a verified flash backup. Use a backed-up spare FAT32 card for USB launch only. Never hot-swap. Never deliberately cut power on hardware.

### Physical V3 result

On the second unit V3 read 856015 three times and returned SPI 0, SR 00. PREFIX D110CB1F, BOOT B25DA12D, APP 43764DC7 and SAVER ABD505E6 match the published reference. Both 4 KiB DMA reads agreed with the byte path. SUM matched STORED on this device. TAIL showed zero non-erased bytes. This supports the same factory settings location. A stock save can erase that entire sector. It does not qualify the alternate part for writing.

## What the original firmware does

The 2 MiB published stock-flash.bin at Jonathan Perret's 9dde170 has SHA-256 `10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c`. With the application at 0x02000000, 0x02003058 sums 127 little-endian words, matching 0x9b000bec in the last word of the record at 0x1F8000. The save at 0x020030AC erases the entire 4 KiB sector and programs the first two 256-byte pages. The loader is at 0x020032D4. Only this dump establishes that the trailing 14 pages are erased. This is no guarantee of future availability.

The next sector at 0x1F9000 contains a photo header with capacity 0x6000 and zero slots. The formatter at 0x02037824 divides the capacity by 0x14000. No persistent photo capacity is apparent in this configuration. The original settings experiment never wrote to that area. No pictures, time, place, or individual capture history go into this store.

## Historical test procedure · suspended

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

## Si macOS affiche « Élément Launch.command non ouvert »

Pour le message « Apple n’a pas pu confirmer… », macOS n’a pas pu vérifier ce script téléchargé. Le script de test diffère des précédents par le message qui prévient de l’écriture sur la mémoire NOR. Les droits d’exécution dans les archives sont identiques. Une autorisation précédente peut ne pas s’appliquer à ce fichier.

Vérifiez d’abord les fichiers dans Terminal. Ces commandes correspondent à [l’archive du test 3511a86b8cbb8ee5](https://raw.githubusercontent.com/juliendorra/pocket-dimensional-1000/ed23602ff845fcbce7d3fba1d5bb9613e461fbbf/camera/vision211646/landscape/PD1000-SettingsTest-Mac.zip) décompressée dans Téléchargements. Elles ne lancent aucun script du dossier et n’accèdent pas à la caméra.

```zsh
cd "$HOME/Downloads/PD1000-SettingsTest-Mac" &&
echo '5261c7f81bf4ab6467e2e32c4885e8ef1bddfb279dac049916b994cd37bf521b  SHA256SUMS' | /usr/bin/shasum -a 256 -c - &&
/usr/bin/shasum -a 256 -c SHA256SUMS
```

Si une vérification échoue, arrêtez-vous. En cas d’alerte indiquant un logiciel malveillant détecté ou un fichier endommagé, ne forcez pas l’ouverture.

Si toutes les lignes indiquent OK et que vous faites confiance à cette version, essayez de nouveau d’ouvrir Launch.command dans le Finder. Dans **Réglages Système → Confidentialité et sécurité**, descendez à **Sécurité** et cliquez sur **Ouvrir quand même** pour Launch.command. Confirmez à la demande du Mac. Cette exception concerne uniquement le fichier choisi. [Procédure Apple](https://support.apple.com/fr-fr/guide/mac-help/mh40616/mac).

Pour tester uniquement le lanceur, laissez la caméra débranchée. Après vérification, dans le même Terminal, exécutez `/bin/zsh ./Launch.command --dry-run`. Le résultat doit annoncer la version 3511a86b8cbb8ee5, sans connexion USB ni mot de passe. Le test d’écriture sur la caméra est une opération distincte. Lisez la procédure de sauvegarde avant de maintenir la touche BAS.
