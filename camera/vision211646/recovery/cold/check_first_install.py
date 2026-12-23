"""Simulate incomplete startup bytes on the public SPI fixture. No USB or physical I/O."""
from pathlib import Path
import subprocess, sys, tempfile
from stage import CAM, digest, require

root,scene=(Path(p).resolve() for p in sys.argv[1:])
rom=root/'dumps/bootrom.bin'
stock=(root/'dumps/stock-flash.bin').read_bytes()
require(digest(stock)=='10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c','public fixture only')
require(digest(rom.read_bytes())=='f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39','ROM')
release=(CAM/'out/cold-webusb/EMU-ONLY.bin').read_bytes()
entry=0x2618
a,b=stock[entry:entry+4],release[entry:entry+4]
require(len(stock)==len(release) and stock[:entry]==release[:entry] and
        stock[entry+4:0x3000]==release[entry+4:0x3000],'other changes in startup')
require(all(x&y==y for x,y in zip(a,b)),'0 to 1 bit transition')
print('Shared sector, changed bits',sum(bin(x^y).count('1') for x,y in zip(a,b)))
# Prefixes illustrate possible damage, not the physical bit order of this chip.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'test.fixture'
    def run(case,offset,data):
        image=bytearray(release)
        image[offset:offset+len(data)]=data
        path.write_bytes(image)
        cmd=[str(CAM/'out/cold/bench'),'stock','--root',str(root),'--flash',str(path),
             '--bootrom',str(rom),'--trace','--sensors','--dvp','--timer3','--te-ms','16.7',
             '--adc1','812','--scene',str(scene),'--key','1:SHUTTER:0.23','--seconds','3' if case=='complete' else '0.075']
        r=subprocess.run(cmd,cwd=tmp,capture_output=True,timeout=40)
        trace=r.stderr.decode(errors='replace')
        if r.returncode or 'stock firmware' not in trace:
            raise RuntimeError(trace[-500:])
        markers=['entry 02000418','entry 02010418','PD1000 RAM DOCK 98dbf0ba574e6716','entry 0010385c']
        print(case,*(int(m in trace) for m in markers),flush=True)
        return tuple(m in trace for m in markers)
    print('case | app entry | selector | webusb | ROM USB')
    # The normal branch executes at ~48.5 ms. Compare early PC markers
    # within the same 75 ms window. A later reset is outside this model.
    require(run('intact-early',entry,b)==(True,True,False,False),'early control')
    require(run('complete',entry,b)==(True,True,True,False),'control')
    for n in range(1,4):
        require(run(f'entry-prefix-{n}',entry,b[:n]+a[n:])==(True,False,False,False),'unexpected route')
    require(run('sector-erased',0x2000,b'\xff'*4096)==(True,False,False,False),'erased sector')
    require(run('selector-erased',0x12000,b'\xff'*4096)==(True,True,False,False),'erased selector')
