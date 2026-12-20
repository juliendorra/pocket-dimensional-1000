"""Real left/right views. Use Middlebury's quarter-resolution training set."""
import argparse, tempfile
from urllib.request import Request, urlopen
from bench import Path, build, Image, ImageOps, np, phash
NAMES='Adirondack ArtL Jadeplant Motorcycle MotorcycleE Piano PianoL Pipes Playroom Playtable PlaytableP Recycle Shelves Teddy Vintage'.split()
BASE='https://vision.middlebury.edu/stereo/submit3/datasets/trainingQ/'
def image(folder,name,side,fetch):
    path=folder/name/f'im{side}.png'
    if fetch and not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        req=Request(BASE+name+'/'+path.name,headers={'User-Agent':'PocketDimensionalTest/1.0 (https://github.com/juliendorra/pocket-dimensional-1000)'})
        with urlopen(req,timeout=30) as f:data=f.read(3000000)
        if not data.startswith(b'\x89PNG') or len(data)==3000000:raise ValueError(path)
        path.write_bytes(data)
    with Image.open(path) as im:return np.array(ImageOps.fit(im.convert('L'),(320,240)))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--fetch',action='store_true')
    args=parser.parse_args()
    pairs={name:[image(args.folder,name,s,args.fetch) for s in (0,1)] for name in NAMES}
    with tempfile.TemporaryDirectory() as tmp:
        methods={v:build(tmp,v) for v in ['old','local']}
        for name,(left,right) in pairs.items():
            for a,b,side in [(left,right,'L'),(right,left,'R')]:
                hits=[]
                for lib,take in methods.values():
                    lib.forget()
                    p=take(a,1)
                    q=take(b,2)
                    hits.append('no-edge' if not p or not q else 'hit' if q[4] else 'miss')
                print(name,side,*hits,int(np.count_nonzero(phash(a)!=phash(b))))
