# PD1000 · Première installation / First installation

Vision 211646 · NOR 856015 · RC1
https://pd1000-update.juliendorra.chatgpt.site

## Français

Si READY ou un jeu PD1000 apparaît déjà, utilisez directement la page WebUSB ci-dessus.
Pour la caméra d’origine uniquement, chargez la batterie et gardez deux copies identiques
de sa mémoire flash. Utilisez une carte FAT32 sauvegardée. La puce 5E4015 est incompatible.

1. Caméra éteinte, insérez la carte. Branchez une seule caméra au Mac et allumez-la.
   Attendez le mode stockage USB et fermez les fichiers ouverts sur la carte.
2. Double-cliquez sur Install.command. Laissez le dossier Support à côté.
   Le mot de passe administrateur du Mac reste invisible pendant la saisie.
   Le script démonte uniquement le disque identifié de la caméra si nécessaire.
   Si le disque est inconnu, démontez uniquement les volumes de la caméra
   dans Utilitaire de disque, sans éjecter. En cas de doute, annulez.
3. À STOCK OK NO WRITES, BACK annule sans modifier le logiciel.
   Pour le remplacer définitivement, appuyez sur PRINT puis sur le déclencheur.
   Toute coupure pendant l’écriture peut rendre la caméra inutilisable.
4. Attendez INSTALLED. Maintenez POWER 3 secondes. Une fois la caméra éteinte,
   débranchez le câble, retirez la carte et rallumez. À READY, utilisez WebUSB.

En cas d’erreur, gardez la caméra alimentée et relevez le message. Ne redémarrez
surtout pas à ENTRY ERROR ou RESTORE ERROR. Ne relancez pas un transfert incertain.

## English

Already see READY or a PD1000 game? Use the WebUSB page above directly.
Stock camera only. Fully charge it and keep two matching backups of its original
flash. Use a backed-up FAT32 card. The 5E4015 chip is unsupported.

1. Insert the card with power off. Connect one camera and turn it on.
   Wait for USB storage mode. Close any open files on the card.
2. Double-click Install.command. Keep Support beside it. Terminal hides your Mac
   password as you type. Only the identified camera disk is unmounted if needed.
   If the disk is unknown, unmount only the camera volumes in Disk Utility without
   ejecting the device. Cancel if unsure.
3. At STOCK OK NO WRITES, BACK cancels with the original firmware intact.
   PRINT then SHUTTER permanently replaces it. Losing power can brick the camera.
4. Wait for INSTALLED. Hold POWER for three seconds. Once off, unplug, remove the
   card and turn on again. At READY use WebUSB to install a game.

On error, keep power connected and record the screen. Do not restart after
ENTRY ERROR or RESTORE ERROR. Never repeat an unconfirmed transfer.

## Build and verification

Mac 2.0 uses Terminal, sudo and the original RC1 USB scripts. Python 3.9+
and libusb are selected from the original Mac paths when available. The
included universal runtimes serve Macs missing either dependency. The
fallback launcher differs only in the libusb path. No application, AppleScript,
disk formatting, card file writes, host-side flash commands or automatic
second transfer. This experimental package has no Apple notarization.

Run python3 package_command.py PD1000-497-WebUSB-Mac.zip PD1000-Mac.zip
with the pinned original archive in the source checkout. The builder uses
lipo and codesign on macOS, or RCODESIGN on Linux. See runtime.py for pinned
dependencies and PD_RUNTIME_CACHE. Run python3 -m unittest test_bridge
for simulated Mac checks. From the extracted folder, run
./Install.command --dry-run to check the files without USB or administrator access.
