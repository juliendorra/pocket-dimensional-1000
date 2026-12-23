#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${ZIG:-zig}" cc -target wasm32-freestanding -Oz -nostdlib -Wl,--no-entry -Wl,--export=memory_base -Wl,--export=draw -Wl,--export=profile_base render.c -o render.wasm
node build.cjs "$@"
