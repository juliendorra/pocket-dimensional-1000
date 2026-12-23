#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=${1:-../../../camera/vision211646/out/audio-link}
mkdir -p "$out"
"${ZIG:-zig}" cc -I.. -target wasm32-freestanding -Oz -nostdlib -Wl,--no-entry -Wl,--export=samples -Wl,--export=send -Wl,--export=start -Wl,--export=feed -Wl,--export=score ../link.c bench.c -o "$out/bench.wasm"
python3 - "$out" <<'PY'
from pathlib import Path
import base64,sys
out=Path(sys.argv[1])
wasm=base64.b64encode((out/'bench.wasm').read_bytes()).decode()
(out/'Acoustic.html').write_text(Path('bench.html').read_text().replace('__WASM__',wasm))
PY
