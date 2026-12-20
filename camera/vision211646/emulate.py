"""Run an emulated session using a fixture and inspect virtual paper."""
import argparse
import json
import os
import subprocess
import tempfile
from stock import build as host_library, develop
from pathlib import Path
from PIL import Image, ImageOps
from board import HERE, SDK

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sensor',action='store_true',help='test the board sensor image against a mock bus')
parser.add_argument('photo',nargs='?',type=Path)
parser.add_argument('--root',type=Path,default=HERE.parents[2]/'vision-print-cam')
args=parser.parse_args()
root=args.root.resolve()
src=root/'emu/src'
build=HERE/'out'/('sensor' if args.sensor else 'emu')/'build'
nm=root/SDK/'toolchain/install/bin/or1k-appotech-elf-nm'
syms={}
for line in subprocess.check_output([nm,build/'pd.elf'],text=True).splitlines():
    fields=line.split()
    if len(fields)==3:syms[fields[2]]='0x'+fields[0]
if args.photo:
    im=ImageOps.fit(ImageOps.exif_transpose(Image.open(args.photo)).convert('L'),(320,240))
else:
    # Deterministic two-axis high-contrast field, no external files required.
    im=Image.frombytes('L',(320,240),bytes(42+132*((x//6+y//9)&1)+(x//5)
                                          for y in range(240) for x in range(320)))
(build/'input.y8').write_bytes(im.tobytes())
manifest=json.loads((build/'pd.manifest.json').read_text())
manifest['segments'].append(dict(address=0x02000000,bytes=320*240,file='input.y8'))
(build/'fixture.json').write_text(json.dumps(manifest))
soc=['-DMOCK_SENSOR',HERE/'mock-sensor.c'] if args.sensor else [src/'soc.c']
subprocess.run(['cc','-O3',*soc,'-I',src,HERE/'runner.c',*(src/(n+'.c') for n in ('cpu','panel','png')),
                '-lz','-o',build/'runner'],check=True)
def run(*options,**fault):
    env=dict(os.environ,PD_READY=syms['paper_ready'],PD_PAPER=syms['paper'])
    for name in ['PD_UNKNOWN','PD_SUPPLY']:env.pop(name,None)
    env.update(fault)
    subprocess.run([build/'runner','doom','--manifest',build/'fixture.json','--no-wad','--no-flash',
                    '--headless','--scale','1',*options],cwd=build,env=env,check=True)
if args.sensor:
    for why in ['PD_UNKNOWN','PD_SUPPLY']:
        run('--seconds','2','--key','1.4:SHUTTER:0.25',**{why:'1'})
run('--seconds','6','--key','2:SHUTTER:0.35','--key','4.5:M:0.25',
                '--shot','1.8:panel.png','--shot','4:after.png','--shot','5.9:french.png')
before=Image.open(build/'panel.png')
after=Image.open(build/'after.png')
french=Image.open(build/'french.png')
assert before.size==(320,240)
assert len(before.getcolors(65536))>3
assert before.tobytes()==after.tobytes(),'LCD changed on shutter'
assert french.tobytes()!=after.tobytes(),'Language key had no effect'
paper=Image.open(build/'receipt.pgm')
assert paper.size==(384,672) and paper.getextrema()==(0,255)
for name,screen in [('panel',before),('after',after),('french',french)]:
    (build/(name+'.rgb')).write_bytes(screen.convert('RGB').tobytes())
with tempfile.TemporaryDirectory() as tmp:
    reference=develop(host_library(Path(tmp)/'host.so'),im)
    assert reference.tobytes()==paper.tobytes(),'Host and OpenRISC receipts differ'
paper.save(build/'receipt.png')
print('LCD and virtual print passed in',build)
