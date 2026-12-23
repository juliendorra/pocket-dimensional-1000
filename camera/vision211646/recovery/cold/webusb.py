"""Offline-only composition of the two-stage WebUSB cold boot prototype."""
from pathlib import Path
import json,sys
import stage
from stage import CAM,require,digest
DOCK=0x18000
META=0x26000
APP=META+4096
END=0x7e000
WORK=CAM/'out/cold-webusb'
ID='98dbf0ba574e6716'
PIN=('0c3371d121d9cf8185eed98c22661c7efdbbafab5364aadf384a752b188cce9a',
     '4a5f014ea313ace611babf408a34fcb8233b554a18b1075659bbf39f20fdc47b')
def read_dock():
    folder=CAM/'out/dock/printer5/build'
    m=json.loads((folder/'pd1000.manifest.json').read_text())
    require(m['board']=='vision-211646' and m['entry']==0x2180000 and m['build_id']==ID,'unpaired launcher')
    require([s['address'] for s in m['segments']]==[0x2180000,0x2220000],'dock addresses')
    blobs=[]
    for row,pin in zip(m['segments'],PIN):
        b=(folder/row['file']).read_bytes()
        require(row['bytes']==len(b) and digest(b)==row['sha256']==pin,'launcher hash')
        blobs.append(b)
    require(0<len(blobs[0])<=0x20000 and 0<len(blobs[1])<=0xc0000 and sum(map(len,blobs))<=META-DOCK,'launcher bounds')
    return blobs

def prepare(app,blobs,dock_at):
    # All constants that select the executable launcher come from the stage.
    h=bytes.fromhex(digest(b''.join(blobs)))
    cfg=f'''#define WEB_DOCK 1
#define DOCK_AT {dock_at}u
#define DOCK_A {len(blobs[0])}u
#define DOCK_B {len(blobs[1])}u
#define META MAP({META}u)
#define SLOT MAP({APP}u)
#define SLOT_BYTES {END-APP}u
static const uint8_t expected_dock[32]={{{','.join(map(str,h))}}};
#define DOCK_FEED() apx_watchdog_feed()
'''
    (app/'dock.h').write_text(cfg+(stage.HERE.parent/'dock/verify.h').read_text())
    src=app/'cold.c'
    src.write_text(src.read_text().replace('#include "boot.h"', '#include "boot.h"\n#include "dock.h"'))
    ld=app/'cold.ld'
    ld.write_text(ld.read_text().replace('LENGTH = 0xc9e8',f'LENGTH = {dock_at-0x12618}'))

def buttons(s):
    anchor='if(buttons.state&APX_BUTTON_SHUTTER)'
    require(s.count(anchor)==1 and s.count('apx_bootrom();')==1,'recovery key logic')
    # Preserve a route to BLDR even if the vendor USB application hangs.
    return 'extern void request_dock(void);\n'+s.replace('apx_bootrom();','request_dock();break;').replace(
        anchor,'if(buttons.state&APX_BUTTON_EXIT)apx_bootrom();\n  '+anchor)

def build(root,prefix):
    blobs=read_dock()
    code=stage.compile_stage(root,prefix,web=blobs)
    require(0<len(code)<=DOCK-0x12618,'selector overlap')
    stock=(root/'dumps/stock-flash.bin').read_bytes()
    out=stage.image(stock,code,meta=META)
    raw=b''.join(blobs)
    out[DOCK:META]=raw.ljust(META-DOCK,b'\xff')
    require(len(out)==len(stock) and stock[:0x2200]==out[:0x2200] and stock[END:]==out[END:],'preserved ranges')
    (WORK/'EMU-ONLY.bin').write_bytes(out)
    print('Stage',len(code),'launcher',len(raw),'v1 capacity',END-APP,'v2 capacity',0x1f8000-APP,'bytes')
if __name__=='__main__':build(*[Path(a).resolve() for a in sys.argv[1:3]])
