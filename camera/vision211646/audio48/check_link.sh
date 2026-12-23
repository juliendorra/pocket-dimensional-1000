#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
dest=$(mktemp -d)
trap 'rm -f "$dest/mac.raw" "$dest/link"; rmdir "$dest"' EXIT
lab=../../lab/acoustic
MAC_PCM="$dest/mac.raw" node "$lab/mac/test.cjs" "$@"
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -Iout/audio-link/appotech-sdk/include -I"$lab/mac" -I"$lab" audio48/test_link.c "$lab/link.c" -o "$dest/link"
"$dest/link" < "$dest/mac.raw"
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -I"$lab/mac" -I"$lab" audio48/test_compare.c "$lab/link.c" -o "$dest/link"
"$dest/link"
