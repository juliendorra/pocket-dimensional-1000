#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/probe_logic.inc" "$tmp/check"; rmdir "$tmp"' EXIT
sed '/^int main(void)/,$d' probe.c > "$tmp/probe_logic.inc"
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -I../out/audio48/appotech-sdk/include -I"$tmp" test.c -o "$tmp/check"
"$tmp/check"
