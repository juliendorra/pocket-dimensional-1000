"""Replay the released emulator bundle using the pinned upstream tree and rustc."""
from pathlib import Path
import sys,subprocess
import stage,bench
root=Path(sys.argv[1]).resolve()
rom=Path(sys.argv[2]).resolve()
work=stage.CAM/'out/cold'
candidate=stage.image((root/'dumps/stock-flash.bin').read_bytes(),(work/'printer5/cold.bin').read_bytes())
stage.require(stage.digest(candidate)==(work/'fixture.sha256').read_text().strip(),'build mismatch')
(work/'EMU-ONLY.bin').write_bytes(candidate)
bench.build(root,work)
subprocess.run([sys.executable,str(stage.HERE/'check.py'),str(rom),str(work/'scene.pgm')],check=True)
