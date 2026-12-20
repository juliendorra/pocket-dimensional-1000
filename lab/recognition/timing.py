"""Measure both matchers via the pinned OpenRISC SDK and headless preview emulator."""
import argparse, json, os, re, shutil, subprocess, sys
from bench import HERE, LAB, frames, view, CASES
from pathlib import Path
sys.path.insert(0,str(LAB.parent/'camera/vision211646'))
import survey
BASE=survey.HERE/'out'/'recognition'

def fixture():
    # Lab #2, combined motion, the same base again, 11 other views and a miss.
    CASES["wide"]=(0,0,1.08,44,0,0)
    images=list(frames())
    a=images[1]
    return b''.join([view(a)[0].tobytes(),view(a,'combined')[0].tobytes(),
                     view(a)[0].tobytes()]+[view(pic)[0].tobytes() for pic in images[2:14]]+[view(a,"wide")[0].tobytes()])

def run(root,variant,data):
    dest=BASE/variant
    survey.OUT=dest
    survey.stage(root)
    if variant=='local':shutil.copyfile(HERE/'local.h',dest/'place.h')
    shutil.copyfile(HERE/'probe.c',dest/'probe.c')
    shutil.copyfile(HERE/'timing.c',dest/'main.c')
    recipe=dest/'Makefile'
    s=recipe.read_text()
    s=re.sub(r'^APP_SRCS := .*$', 'APP_SRCS := main.c stubs.c',s,flags=re.M)
    s=s.replace(' $(BUILD)/app/stock_loops.o','')
    recipe.write_text(s)
    build=dest/'build'
    with (dest/'make.log').open('w') as log:
        subprocess.run(['make','-j3','PREFIX='+str(survey.prefix(root)),
                        'EXTRA_CFLAGS=-DPD_COOPERATIVE -fstack-usage'],cwd=dest,stdout=log,check=True)
    src=root/'preview/emu-copy/src'
    subprocess.run(['cc','-O3','-I',src,*(src/(n+'.c') for n in ('main','cpu','panel','soc','png')),
                    '-lz','-o',build/'emu'],check=True)
    manifest=json.loads((build/'pd.manifest.json').read_text())
    manifest['segments'].append(dict(address=0x02000000,bytes=len(data),file='frames.y8'))
    (build/'frames.y8').write_bytes(data)
    (build/'fixture.json').write_text(json.dumps(manifest))
    env={k:v for k,v in os.environ.items() if not k.startswith('VPCEMU_')}
    proc=subprocess.run([build/'emu','doom','--manifest',build/'fixture.json','--no-wad','--no-flash',
                        '--headless','--seconds','9'],cwd=build,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=True)
    (dest/'run.log').write_text(proc.stdout)
    print(variant)
    for line in proc.stdout.splitlines():
        if '[uart' in line:print(line)
    assert 'end benchmark' in proc.stdout,proc.stdout[-400:]
    results=re.findall(r'test (\d+) key (\d+)',proc.stdout)
    assert [int(r[0]) for r in results]==[0,1,1,15,14],results
    assert results[-1][1]=='101'
    if variant=='local':assert all(key=='1' for frame,key in results[:-1]),results
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=survey.DEFAULT)
    parser.add_argument('variant',choices=['old','local'])
    args=parser.parse_args()
    run(args.root.resolve(),args.variant,fixture())
