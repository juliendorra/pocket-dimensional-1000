"""Generate the USB-only rehearsal. Exclude the SPI bootstrap and game."""
import json,sys
from pathlib import Path
import stage

def build(root,prefix):
    code=stage.compile_stage(root,prefix,ram=True)
    stage.require(0<len(code)<=65536 and len(code)%4==0,'RAM rehearsal size')
    app=stage.game.OUT/'printer5'
    out=app/'build'
    data=json.loads((stage.CAM/'out/rehearsal/printer5/build/pd1000.manifest.json').read_text())
    stage.require(data['entry']==0x2180000 and [0x2220000,0xc0000] in data['reservations'],'RAM windows')
    name='stage-ram.bin'
    (out/name).write_bytes(code)
    data.update(segments=[dict(address=data['entry'],file=name,bytes=len(code),memory_bytes=131072,
                  flags=7,sha256=stage.digest(code))],build_id=stage.digest(code)[:16],
                  elf_sha256=stage.digest((app/'cold.elf').read_bytes()))
    (out/'pd1000.manifest.json').write_text(json.dumps(data,indent=2))
    print('Stage RAM',len(code),stage.digest(code))
if __name__=='__main__':
    build(*map(Path,sys.argv[1:3]))
