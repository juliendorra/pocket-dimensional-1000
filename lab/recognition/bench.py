"""Reproducible registration test. Run with the 100 local lab photos and NumPy."""
import argparse, ctypes as C, json, math, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

HERE=Path(__file__).resolve().parent
LAB=HERE.parent
CORE=LAB.parent/'core'
CASES={
    # horizontal/vertical displacement, scale, roll, projective tilt, light
    'small':(23,-13,1,0,0,9),
    'pan':(66,4,1,0,0,0),
    'tilt':(5,-41,1,0,.115,7),
    'roll':(0,0,1,10,0,-12),
    'near':(-8,4,1.48,0,0,0),
    'far':(8,-6,.73,0,0,0),
    'combined':(-32,14,1.22,-7,-.08,14),
    'occluded':(20,-12,1.08,4,.07,-15),
    'parallax':(-31,12,1.14,6,.06,0),
}
def frames():
    files=json.loads((LAB/'credits.json').read_text())
    for item in files:
        with Image.open(LAB/'photos'/(str(item['id'])+'.jpg')) as p:
            yield ImageOps.fit(ImageOps.exif_transpose(p).convert('L'),(640,480),Image.Resampling.LANCZOS)

def view(im,case=None):
    tx,ty,z,angle,k,light=CASES[case] if case else (0,0,1,0,0,0)
    a=math.cos(math.radians(angle))*z
    b=math.sin(math.radians(angle))*z
    # Forward homography from reference pixels to query. Tilt changes scale
    # across the frame. Project actual anchor locations for evaluation only.
    h=np.array([[1,0,160+tx],[0,1,120+ty],[0,0,1]])@np.array(
        [[a,-b,0],[b,a,0],[0,k/120,1]])@np.array([[1,0,-160],[0,1,-120],[0,0,1]])
    inv=np.array([[1,0,160],[0,1,120],[0,0,1]])@np.linalg.inv(h)
    out=im.transform((320,240),Image.Transform.PERSPECTIVE,(inv/inv[2,2]).flatten()[:8],Image.Resampling.BILINEAR)
    arr=np.array(out.point(lambda v:v+light))
    if case=='occluded':arr[:,:74]=96
    if case=='parallax':
        # The left foreground moves farther than the background. Keep
        # the reference anchor on the background. Simulate sensor noise.
        arr[:,:91]=arr[:,32:123].copy()
        noise=np.random.default_rng(42).normal(0,7,arr.shape)
        arr=np.uint8(np.clip((arr.astype(float)/255)**.8*255+noise,0,255))
    return arr,h

def build(tmp,variant):
    dest=Path(tmp)/variant
    dest.mkdir()
    for f in [CORE/'hunt.c',*CORE.glob('*.h')]:
        (dest/f.name).write_bytes(f.read_bytes())
    if variant.startswith('local'):(dest/'place.h').write_bytes((HERE/'local.h').read_bytes())
    so=dest/'probe.so'
    subprocess.run(['cc','-std=c11','-O3','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',dest,HERE/'probe.c','-o',so],check=True)
    lib=C.CDLL(str(so))
    info=(C.c_int*5).in_dll(lib,'result')
    def take(frame,key):
        code=lib.probe(C.c_void_p(frame.ctypes.data),1,160,120,key)
        return tuple(info) if code!=-1 else None
    return lib,take

# Conventional global baseline, 63 low-frequency DCT coefficients, DC removed.
basis=np.cos(np.pi/32*np.outer(np.arange(8),np.arange(32)+.5))
basis[0]/=math.sqrt(2)
def phash(frame):
    small=np.array(Image.fromarray(frame).resize((32,32),Image.Resampling.LANCZOS))
    low=(basis@small@basis.T).flatten()[1:]
    return low>np.median(low)

def trial(tmp,variant,data):
    lib,take=build(tmp,variant)
    rows=[]
    for i,(ref,queries) in enumerate(data):
        lib.forget()
        base=take(ref,i+1)
        if not base:continue
        for name,(frame,h) in queries.items():
            lib.forget()
            take(ref,i+1)
            r=take(frame,1001+i)
            if r:
                pt=h@[base[1],base[2],1]
                err=math.hypot(pt[0]/pt[2]-r[1],pt[1]/pt[2]-r[2])
                distance=int(np.count_nonzero(phash(ref)!=phash(frame)))
                rows.append(dict(index=i,case=name,hit=r[0]==i+1,error=round(err,2),distance=distance))
    return rows

def galleries(tmp,variant,data):
    # Evaluate each base against every other scene. Restore the gallery
    # after each query so a false positive never labels subsequent queries.
    lib,take=build(tmp,variant+'-sets')
    total,errors,wrong,returns,recalled=0,0,0,0,0
    dist=[]
    inserted=0
    for start in range(0,len(data),12):
        lib.forget()
        gallery={}
        for i in range(start,min(start+12,len(data))):
            ref=data[i][0]
            r=take(ref,i+1)
            if r and r[4]:inserted+=1
            if r and r[0]==i+1:gallery[i]=phash(ref)
        lib.snapshot()
        for i,(ref,queries) in enumerate(data):
            if i in gallery:
                for q in queries.values():
                    lib.restore()
                    r=take(q[0],1001+i)
                    if r:
                        returns+=1
                        wrong+=int(r[4] and r[0]!=i+1)
                        recalled+=int(r[0]==i+1)
            else:
                lib.restore()
                r=take(ref,1001+i)
                if r:
                    total+=1
                    errors+=int(r[4])
                    dist.append(min(int(np.count_nonzero(phash(ref)!=h)) for h in gallery.values()))
    return dict(new=total,false=errors,merged=inserted,returns=returns,correct=recalled,wrong=wrong,
                min_dct=min(dist),false_dct=sum(d<=12 for d in dist))

def report(rows,variant):
    for case in CASES:
        group=[r for r in rows if r['case']==case]
        hit=[r['error'] for r in group if r['hit']]
        print(variant,case,len(hit),'/',len(group),'median/90th',np.round(np.percentile(hit,[50,90]),1) if hit else '-',
              'DCT',sum(r['distance']<=12 for r in group),flush=True)
    print('Tot',len(rows),'hits',sum(r['hit'] for r in rows),'placed',sum(r['hit'] and r['error']<=12 for r in rows),
          'DCT',sum(r['distance']<=12 for r in rows),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('variant',choices=['old','local'])
    parser.add_argument('--split',choices=['dev','test'],default='dev')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    data=[(view(pic)[0],{case:view(pic,case) for case in CASES}) for i,pic in enumerate(frames()) if i%2==(args.split=='test')]
    with tempfile.TemporaryDirectory() as tmp:
        rows=trial(tmp,args.variant,data)
        report(rows,args.variant)
        g=galleries(tmp,args.variant,data)
        print(g,flush=True)
        if args.out:args.out.write_text(json.dumps(dict(split=args.split,variant=args.variant,rows=rows,galleries=g)))
