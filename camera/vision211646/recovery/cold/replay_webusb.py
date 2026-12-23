"""End-to-end emulator test only. Separate dock harness substitutes USB input."""
from pathlib import Path
import json,struct,subprocess,sys,zlib
import bench,stage,webusb
from stage import CAM,require,digest
root,prefix,rom,scene=(Path(p).resolve() for p in sys.argv[1:5])
work=CAM/'out/cold-replay'
work.mkdir(exist_ok=True)
mock=CAM/'out/dock-emulator/printer5/build'
m=json.loads((mock/'pd1000.manifest.json').read_text())
require(m['build_id']!=webusb.ID and [s['address'] for s in m['segments']]==[0x2180000,0x2220000],'expected replay build')
parts=[(mock/s['file']).read_bytes() for s in m['segments']]
require(all(digest(b)==s['sha256'] for s,b in zip(m['segments'],parts)),'replay hash')
dock=b''.join(parts)
require(b'VERIFY BEGIN' in dock and len(dock)<=webusb.META-webusb.DOCK,'replay bounds')
require(digest(rom.read_bytes())=='f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39','ROM')
code=stage.compile_stage(root,prefix,web=parts,work=work)
image=stage.image((root/'dumps/stock-flash.bin').read_bytes(),code,meta=webusb.META)
image[webusb.DOCK:webusb.DOCK+len(dock)]=dock
(work/'test.fixture').write_bytes(image)
bench.build(root,work,replay=True)
for name in ['hunt','audio','corrupt']:
    app='audio' if name=='corrupt' else name
    data=bytearray((CAM/'out/dock/catalog'/(app+'.pd1')).read_bytes())
    if name=='corrupt':data[-1]^=1
    (work/'browser.raw').write_bytes(struct.pack('<II',len(data),zlib.crc32(data))+data)
    cmd=['./bench','stock','--root','.', '--flash','test.fixture','--bootrom',str(rom),'--trace','--sensors','--dvp','--timer3',
         '--te-ms','16.7','--adc1','812','--paper-sensor','present','--scene',str(scene),'--head-log',name+'.head',
         '--seconds','12','--key','0.9:SHUTTER:0.23','--key','7:SHUTTER:0.25','--shot','6.7:'+name+'-ready.png','--shot','11.7:'+name+'.png']
    s=subprocess.run(cmd,cwd=work,capture_output=True,timeout=140,check=True).stderr.decode(errors='replace')
    (work/(name+'.log')).write_text(s)
    require('EXCEPTION' not in s and 'SD command' not in s and s.count('browser fixture')==1,name)
    require(not (work/(name+'.head')).read_bytes(),name+' unexpected print')
    require('PD1000 RAM DOCK '+m['build_id'] in s,name+' dock')
    if name=='corrupt':
        require('VERIFY END 1' in s and s.count('entry 02180000')==1,name)
    else:
        require('VERIFY END 0' in s and s.count('entry 02180000')==2,name+' handoff')
        if name!='audio':require('first frame' in s,name+' sensor')
        if name=='hunt':require('6426507d7f1e20f1' in s,'hunt')
    print(name,'passed',flush=True)
