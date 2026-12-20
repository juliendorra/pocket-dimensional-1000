"""Real multi-view test. Input is a directory of original Oxford VGG archives."""
import hashlib,io,sys,tarfile
from bench import np,build,Image,tempfile,Path,phash

sources={
    'graf':'999871b945ee968a00a0d5f9af957d1382fb9dae1511cdee9553366817b53b5b',
    'wall':'3cb3df75f40471f093adf6647d13df6a9f4312f7a222fc591d03f6c08e086344',
    'boat':'6e5721f37fbf9c3e974fd05935a42c1670f3e71aa3e5b218807ea046a068c603',
    'bark':'f631c09a0f43fc1e092203f32f8f27e2e43e59b524918255d45474c50c91ea4f',
}
def sequence(folder,name):
    path=folder/(name+'.tar.gz')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sources[name]:
        raise ValueError(f'Unexpected file {path}')
    images=[]
    with tarfile.open(path,'r:gz') as f:
        for i in range(1,7):
            h=np.eye(3) if i==1 else np.loadtxt(f.extractfile(f'H1to{i}p'))
            ext='pgm' if name=='boat' else 'ppm'
            im=Image.open(io.BytesIO(f.extractfile(f'img{i}.{ext}').read())).convert('L')
            s=max(320/im.width,240/im.height)
            resize=np.array([[s,0,160-im.width*s/2],[0,s,120-im.height*s/2],[0,0,1]])
            small=im.transform((320,240),Image.Transform.AFFINE,
                               np.linalg.inv(resize).flatten()[:6],Image.Resampling.BILINEAR)
            images.append((np.array(small),resize@h))
    return images

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        methods={v:build(tmp,v) for v in ['old','local']}
        for name in sources:
            images=sequence(Path(sys.argv[1]),name)
            for i in range(5):
                for a,b in [(i,i+1),(i+1,i)]:
                    ref,u=images[a]
                    query,v=images[b]
                    output=[]
                    for lib,take in methods.values():
                        lib.forget()
                        p=take(ref,1)
                        q=take(query,2)
                        if not p or not q:
                            output.append('no-edge')
                            continue
                        pt=v@np.linalg.inv(u)@[p[1],p[2],1]
                        x,y=pt[:2]/pt[2]
                        e=np.hypot(x-q[1],y-q[2])
                        output.append(f'{e:.1f}' if q[4] else 'miss')
                    d=int(np.count_nonzero(phash(ref)!=phash(query)))
                    print(name,a+1,b+1,*output,d)
