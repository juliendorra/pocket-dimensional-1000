#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
exec ./Runtime/bin/python3.12 -I -B -S ./bridge.py terminal ./Kit.zip
