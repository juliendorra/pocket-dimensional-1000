"""Measure registration independently of the shutter gate on the local lab set."""
import ctypes as c
import json
from pathlib import Path
import tempfile
import subprocess
from PIL import Image, ImageOps

lab = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    so = Path(tmp) / 'hunt.so'
    subprocess.run(['cc','-O2','-fPIC','-shared',lab.parent/'core/hunt.c','-o',so],check=True)
    lib = c.CDLL(str(so))

def take(im,band=2):
    buf = c.create_string_buffer(im.tobytes())
    ok = lib.encounter(buf,1,160,120,band)
    return bool(ok),lib.matched(),lib.morphology(),buf.raw

cases = [(1,0,0,0),(1,23,-13,9),(1.17,-10,6,-5),(.86,9,7,5),(1.5,0,0,0)]
scores = [[0,0] for _ in cases]
frames = [ImageOps.fit(Image.open(p).convert('L'),(480,360))
          for p in sorted(lab/'photos'/f"{r['id']}.jpg" for r in json.loads((lab/'credits.json').read_text()))]
assert len(frames)==100
def view(pic,z=1,x=0,y=0,bias=0):
    out = pic.transform((320,240),Image.Transform.AFFINE,
        (1/z,0,240-(160+x)/z,0,1/z,180-(120+y)/z),Image.Resampling.BILINEAR)
    return out.point(lambda v:v+bias)
for pic in frames:
    lib.forget()
    ok,_,form,original=take(view(pic))
    if not ok:continue
    for i,params in enumerate(cases):
        ok,match,f,result=take(view(pic,*params),3)
        if ok:
            scores[i][1]+=1
            if match:
                assert form==f
                scores[i][0]+=1
                if i:assert result!=original
                else:assert result==original
        lib.forget()
        take(view(pic))
for params,score in zip(cases,scores):print(params,*score)
lib.forget()
false=total=0
for pic in frames[::2]+frames[1::2]:
    ok,match,_,_=take(view(pic))
    if match:print("revisit",total)
    false+=match
    total+=ok
print("matches on first visits",false,total)
assert scores[0][0]==scores[0][1]>=90
assert all(m>=.9*t and t>=85 for m,t in scores[1:4])
assert scores[4][0]>=.70*scores[4][1]
assert not false
