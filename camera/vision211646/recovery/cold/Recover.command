#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
python_bin="$(command -v python3)"
shasum -a 256 -c SHA256SUMS
"$python_bin" -I -B -S launch.py --dry-run
"$python_bin" -I -B -S recover.py --dry-run
if [[ "${1:-}" == "--dry-run" ]]; then exit 0; fi
if [[ "$(uname -s)" != "Darwin" || $# != 0 ]]; then exit 1; fi
echo "211646 USB recovery rehearsal. RAM only. No permanent installation."
echo "Run Launch.command from this folder first. Wait for the idle viewfinder"
echo "or USB TEST. Close the WebUSB tab. Keep the cable and card in place."
echo "Never start during capture or printing. Connect only this camera."
read -r "answer?Press Return to reload this game via BootROM, or Ctrl-C to cancel. "
sudo "$python_bin" -I -B -S recover.py --rehearse
