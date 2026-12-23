"""Run cold-start, recovery and corrupt-slot checks with a public ROM and synthetic camera scene."""
import json,struct,subprocess,sys,zlib
from pathlib import Path
from stage import CAM,require,digest
work=CAM/'out/cold'
rom=Path(sys.argv[1]).resolve()
scene=Path(sys.argv[2]).resolve()
require(digest(rom.read_bytes())=='f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39','ROM')
original=(work/'EMU-ONLY.bin').read_bytes()
m=json.loads((CAM/'out/rehearsal/printer5/build/pd1000.manifest.json').read_text())
def run(name,image,*keys,game=False):
    f=work/(name+'.fixture')
    f.write_bytes(image)
    cmd=['./bench','stock','--root','.', '--flash',f.name,'--bootrom',str(rom),'--trace','--sensors','--dvp','--timer3',
         '--te-ms','16.7','--adc1','812','--paper-sensor','present','--scene',str(scene),'--head-log',name+'.head',
         '--seconds','29' if game else '3.2',*keys]
    result=subprocess.run(cmd,cwd=work,capture_output=True,timeout=140,check=True)
    s=result.stderr.decode(errors='replace')
    (work/(name+'.log')).write_text(s)
    require('EXCEPTION' not in s and 'entry 02010418' in s and 'SD command' not in s,name)
    if game:
        require('entry 02180000 stack 00004f38' in s and 'entry 0010385c' not in s,'game route')
        require(m['build_id'] in s and 'printer not ready' not in s,'game identity or printer')
        require('print done lines 736 feed 120 strobes 47104' in s and 'therm 736 paper 1472 cap_ms 16192' in s,'print')
        subprocess.run([sys.executable,str(CAM/'landscape/check_continuous.py'),name+'.head'],cwd=work,check=True)
    else:
        require('entry 0010385c stack 00004f38' in s and 'entry 02180000' not in s and 'CPU clock 96000000 Hz' in s,name)
        require('sensor 0 0, sensor 1 0' in s and not (work/(name+'.head')).read_bytes(),'recovery peripherals')
    print(name,'passed',flush=True)
run('held',original,'--key','0.3:SHUTTER:1')
off=0x1f000
for case in ['blank','torn','badcrc','attempted','unconfirmed','size','board','receiver']:
    b=bytearray(original)
    if case=='blank':b[off:0x7e000]=b'\xff'*(0x7e000-off)
    elif case=='torn':b[off+19:off+48]=b'\xff'*29
    elif case=='badcrc':b[0x20100]^=1
    else:
        if case=='receiver':
            n=sum(struct.unpack_from('<II',b,off+16))
            part=b[0x20000:0x20000+n].replace(b'PD1000-USB-RAM1',b'PD1000-USB-VOID')
            require(len(part)==n,'marker length')
            b[0x20000:0x20000+n]=part
            struct.pack_into('<I',b,off+24,zlib.crc32(part))
        else:
            k,v={'attempted':(12,2),'unconfirmed':(12,1),'size':(20,0xffffffff),'board':(4,211645)}[case]
            struct.pack_into('<I',b,off+k,v)
        struct.pack_into('<I',b,off+44,zlib.crc32(b[off:off+44]))
    run(case,b)
run('game',original,'--key','7.3:SHUTTER:0.23','--key','11.5:PRINT:0.25','--paper','game.png','--shot','7.1:live.png',game=True)
