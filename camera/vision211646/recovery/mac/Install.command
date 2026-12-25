#!/bin/zsh -f
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
cd -- "${0:A:h}/Support" || exit 1
echo 'PD1000  ·  211646 / 856015  ·  RC1'
echo 'Vérification / Checking files…'
if [[ "$(/usr/bin/shasum -a 256 SHA256SUMS)" != "@HASH@  SHA256SUMS" ]] ||
   ! /usr/bin/shasum -a 256 -c --quiet SHA256SUMS; then
    echo 'Dossier incomplet ou modifié. / Incomplete or changed download.'
    exit 1
fi

# Match the original script’s Python selection. Avoid triggering a developer tools install.
python_bin="$(command -v python3 || true)"
if [[ -z "$python_bin" ]] ||
   { [[ "$python_bin" == /usr/bin/python3 && "$OSTYPE" == darwin* ]] && ! /usr/bin/xcode-select -p >/dev/null 2>&1; } ||
   ! "$python_bin" -I -B -S -c 'import sys, ctypes, plistlib; sys.exit(sys.version_info < (3,9))' 2>/dev/null; then
    python_bin="$PWD/Runtime/bin/python3.12"
fi
launcher=launch.py
if [[ -f /opt/homebrew/lib/libusb-1.0.dylib ]]; then
    usb=/opt/homebrew/lib/libusb-1.0.dylib
elif [[ -f /usr/local/lib/libusb-1.0.dylib ]]; then
    usb=/usr/local/lib/libusb-1.0.dylib
else
    usb="$PWD/Runtime/lib/libusb-1.0.dylib"
    launcher=launch_bundled.py
fi
echo "Python · $python_bin"
echo "libusb · $usb"
if [[ "$OSTYPE" == darwin* ]]; then
    "$python_bin" -I -B -S -c 'import ctypes, sys; ctypes.CDLL(sys.argv[1]).libusb_init' "$usb"
fi
if [[ "$#" == 1 && "$1" == --dry-run ]]; then
    exec "$python_bin" -I -B -S "$launcher" --dry-run
fi
[[ "$OSTYPE" == darwin* && "$#" == 0 && -t 0 && "$EUID" != 0 ]] || exit 1
"$python_bin" -I -B -S "$launcher" --dry-run > /dev/null
echo 'Caméra d’origine uniquement. Batterie chargée, deux sauvegardes identiques. Fermez les fichiers de la carte.'
echo 'Stock camera only. Fully charge it, keep two matching backups and close any open files on the card.'
echo 'STOCK OK → BACK annule / cancels. PRINT + SHUTTER remplace le logiciel / replaces stock firmware.'
echo 'Une coupure peut rendre la caméra inutilisable. / Power loss during installation can brick the camera.'
"$python_bin" -I -B -S bridge.py
echo 'Chargement en RAM / Loading into RAM…'
if ! /usr/bin/sudo -n "$python_bin" -I -B -S "$launcher" --ram; then
    echo 'Arrêt. Vérifiez l’écran de la caméra. / Stopped. Check the camera screen before any retry.'
    exit 1
fi
echo 'RAM OK · Sur la caméra / On camera → STOCK OK'
echo 'BACK = annuler / cancel    PRINT puis déclencheur / then SHUTTER = installer / install'
echo 'Attendez INSTALLED avant de redémarrer. / Wait for INSTALLED before restarting.'
echo 'READY → https://pd1000-update.juliendorra.chatgpt.site'
