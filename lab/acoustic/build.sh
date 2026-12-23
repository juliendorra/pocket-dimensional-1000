#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${ZIG:-zig}" cc -target wasm32-freestanding -Oz -nostdlib -Wl,--no-entry -Wl,--export=samples -Wl,--export=listen -Wl,--export=send_id -Wl,--export=process_pcm link.c wasm.c -o link.wasm
