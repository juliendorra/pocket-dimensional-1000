"""Boot the integrated WebUSB selector on the pinned SPI bench without any SD."""
from pathlib import Path
import struct,sys,subprocess,zlib
from stage import CAM,require,digest
from webusb import WORK,DOCK,META,APP,END,ID
from review_install import fixtures
rom,scene=(Path(p).resolve() for p in sys.argv[1:3])
require(digest(rom.read_bytes())=='f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39','ROM')
_,first,installed,original=fixtures()

def repair(b):
    n=sum(struct.unpack_from('<II',b,META+16))
    struct.pack_into('<I',b,META+24,zlib.crc32(b[APP:APP+n]))
    struct.pack_into('<I',b,META+44,zlib.crc32(b[META:META+44]))

def run(name,route='browser',key=None,base=original):
    b=bytearray(base)
    if name=='blank':b[META:END]=b'\xff'*(END-META)
    if name=='torn':b[META+19:META+48]=b'\xff'*29
    if name=='damaged':b[APP+100]^=1
    if name=='attempted':
        struct.pack_into('<I',b,META+12,2)
        repair(b)
    if name=='bad-size':
        struct.pack_into('<I',b,META+20,0xffffffff)
        repair(b)
    if name=='missing-receiver':
        n=b.index(b'PD1000-USB-RAM1',APP,END)
        b[n]^=1
        repair(b)
    if name=='manual-skip':
        # Valid descriptor and marker but an application that hangs at entry.
        struct.pack_into('<I',b,APP,0)
        repair(b)
    if name=='bad-launcher':
        b[DOCK+24]^=1
        b[META]=0
    f=WORK/'test.fixture'
    f.write_bytes(b)
    secs={'browser':'5','game':'8','rom':'3.8'}[route]
    cmd=[str(CAM/'out/cold/bench'),'stock','--root','.', '--flash',f.name,'--bootrom',str(rom),'--trace','--sensors','--dvp','--timer3',
         '--te-ms','16.7','--adc1','812','--paper-sensor','present','--scene',str(scene),'--head-log',name+'.head','--seconds',secs]
    if route!='rom':cmd+=['--shot',str(float(secs)-.25)+':'+name+'.png']
    if key:cmd+=['--key',key]
    r=subprocess.run(cmd,cwd=WORK,capture_output=True,timeout=100,check=True)
    s=r.stderr.decode(errors='replace')
    (WORK/(name+'.log')).write_text(s)
    require('EXCEPTION' not in s and 'entry 02010418' in s and 'SD command' not in s,name)
    require(not (WORK/(name+'.head')).read_bytes(),name+' unexpected print')
    require(('entry 0010385c stack 00004f38' in s)==(route=='rom'),name+' ROM')
    require(('entry 02180000 stack 00004f38' in s)==(route!='rom'),name+' entry')
    require(('PD1000 RAM DOCK '+ID in s)==(route=='browser'),name+' USB')
    if route=='game':
        require('6426507d7f1e20f1' in s and 'first frame' in s and 'printer not ready' not in s,name+' game')
    else:require('sensor 0 0, sensor 1 0' in s,name+' unexpected sensor')
    print(name,route,'passed',flush=True)

run('tap',key='1:SHUTTER:0.23')
run('normal','game')
run('exit','rom','0.5:BACK:0.25')
run('bad-launcher','rom')
run('manual-skip',key='1.8:SHUTTER:0.25')
for case in ['blank','damaged','torn','attempted','bad-size','missing-receiver']:run(case)


# Leave the stock game/descriptor sectors untouched until recovery starts.
run('recovery-only',base=first)
run('recovery-back','rom','0.5:BACK:0.25',base=first)
# During a single-slot replacement the descriptor is invalid until last.
pending=installed.copy()
pending[META:APP]=b'\xff'*(APP-META)
run('pending-game',base=pending)
run('unpadded','game',base=installed)
run('unpadded-tap',key='1:SHUTTER:0.23',base=installed)
