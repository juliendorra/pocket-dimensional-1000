"""Measure cold-start resemblance. No matcher or cache in the candidate."""
import argparse, tempfile, subprocess, json, ctypes as C
from pathlib import Path
from collections import Counter, defaultdict
from bench import np, LAB, CORE, frames, view, CASES
from field import load

def engine(tmp,zone):
    # Read actual Bézier paths just before printing. Sample with weights for
    # opacity and width, in a coordinate system centered on the creature.
    src=tmp/('zone.c' if zone else 'control.c')
    src.write_text("""
#include "hunt.c"
int paths(uint8_t *p,int *out,int s,int x,int y,int band){
    forget();
    if(!encounter(p,s,x,y,band))return 0;
    for(int i=0;i<field.n;i++){
        Arc a=field.arc[i];
        for(int k=0;k<16;k++){
            Pt q=cubic(a,8+16*k);
            *out++=(q.x-field.origin.x)/(16*s);
            *out++=(q.y-field.origin.y)/(16*s);
            *out++=a.width*a.opacity;
        }
    }
    return field.n;
}
""")
    so=src.with_suffix('.so')
    subprocess.run(['cc','-O2','-fPIC','-shared','-Wall','-Wextra','-Werror','-I',CORE,
                    *(['-DPD_ZONE'] if zone else []),src,'-o',so],check=True)
    lib=C.CDLL(str(so))
    def take(frame,aim=(160,120),band=2):
        data=np.ascontiguousarray(frame).copy()
        pts=np.empty((144*16,3),np.int32)
        n=lib.paths(C.c_void_p(data.ctypes.data),C.c_void_p(pts.ctypes.data),data.shape[1]//320,*aim,band)
        if not n:return None
        x,y,w=pts[:n*16].T
        ix,iy=np.clip(np.array([x,y])/16+12,0,23.99)
        a,b=ix.astype(int),iy.astype(int)
        h=np.zeros(25*25)
        for u,v in [(0,0),(1,0),(0,1),(1,1)]:
            h+=np.bincount((b+v)*25+a+u,weights=w*(1-abs(ix-a-u))*(1-abs(iy-b-v)),minlength=len(h))
        return lib.morphology(),h/np.linalg.norm(h)
    return take

def score(label,pairs):
    eligible=[(a,b) for a,b in pairs if a and b]
    similarities=[a[1]@b[1] for a,b in eligible]
    print(f'{label:14s} {sum(a[0]==b[0] for a,b in eligible):4d}/{len(eligible):4d}   cosine {np.mean(similarities):.3f}',flush=True)

def evaluate(take,extra):
    moves=defaultdict(list)
    for i,photo in enumerate(frames()):
        if i%2==0:continue
        ref=take(view(photo)[0])
        for case in CASES:
            moves[case].append((ref,take(view(photo,case)[0])))
        moves['aim'].append((ref,take(view(photo)[0],(172,113),3)))
    for k,v in moves.items():score(k,v)
    score('synthetic',[pair for k,v in moves.items() if k!='aim' for pair in v])
    groups=defaultdict(list)
    for row in json.loads((LAB/'places.json').read_text()):
        result=take(load(row))
        groups[row['subject']].append((row['overlap'],result))
    real=[(g[0][1],g[1][1]) for g in groups.values() if g[0][0]]
    first=[g[0][1] for g in groups.values()]
    score('35 subjects',real)
    score('different',[(a,b) for i,a in enumerate(first) for b in first[:i]])
    print('Families for distinct places',sorted(Counter(a[0] for a in first if a).items()),flush=True)
    if extra:
        import oxford,stereo
        ox=[]
        for name in oxford.sources:
            seq=[take(im) for im,h in oxford.sequence(extra,name)]
            ox.extend(zip(seq,seq[1:]))
        score('Oxford',ox)
        score('Middlebury',[[take(stereo.image(extra/'stereo',name,i,False)) for i in [0,1]] for name in stereo.NAMES])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--views',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        for zone in (False,True):
            print('ZONE' if zone else 'COLD CONTROL')
            evaluate(engine(Path(tmp),zone),args.views)
