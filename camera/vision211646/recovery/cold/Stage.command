#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
python_bin="$(command -v python3)"
shasum -a 256 -c SHA256SUMS
"$python_bin" -I -B -S recover.py --dry-run
if [[ "${1:-}" == "--dry-run" ]]; then exit 0; fi
if [[ "$(uname -s)" != "Darwin" || $# != 0 ]]; then exit 1; fi
echo "211646 only. Two recovery tests in RAM. No permanent installation."
echo "Start from the idle PD1000 game (720 or this build). Close WebUSB."
echo "Keep the same cable, port and card. Never interrupt a transfer."
echo "The screen may stay frozen. Watch this terminal. Leave all buttons"
echo "released until TAP SHUTTER ONCE appears. Press and release normally."
read -r "answer?Press Return to start, or Ctrl-C to cancel. "
sudo "$python_bin" -I -B -S -u recover.py --stage
