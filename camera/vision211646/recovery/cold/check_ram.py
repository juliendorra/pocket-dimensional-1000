"""Require both RAM-only recovery paths in the instrumented emulator."""
import struct,sys,subprocess
from pathlib import Path
from stage import CAM,require
work=CAM/'out/stage-ram'
for name,route,keys in [('missing',2,[]),('held',1,['--key','0.3:SHUTTER:1'])]:
    args=[str(CAM/'out/cold/bench'),'run','printer5/build/pd1000.manifest.json',
          '--root',str(Path(sys.argv[1]).resolve()),'--timer3','--trace','--seconds','3.2',
          '--dump','2220000:10:'+name+'.bin','--head-log',name+'.head',*keys]
    run=subprocess.run(args,cwd=work,capture_output=True,timeout=60,check=True)
    s=run.stderr.decode()
    require('entry 0010385c stack 00004f00' in s and 'CPU clock 96000000 Hz' in s and 'EXCEPTION' not in s,name)
    require('0 bytes exchanged with the SPI flash' in s and not (work/(name+'.head')).read_bytes(),name)
    require((work/(name+'.bin')).read_bytes()==struct.pack('<4I',0x32524450,route,route^0xffffffff,211646),name)
    print(name,'passed')
