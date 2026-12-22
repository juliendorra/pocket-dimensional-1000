"""Report capture stability and check native vs WebAssembly on the corpus."""
from colour import planes,cases,LAB,CORE
from pathlib import Path
from PIL import Image,ImageOps
import subprocess,ctypes as C,tempfile
import numpy as np
with tempfile.TemporaryDirectory() as tmp:
    so=Path(tmp)/'engine.so'
    subprocess.run(['cc','-DPD_ZONE','-shared','-fPIC','-O2',CORE/'hunt.c','-o',so],check=True)
    lib=C.CDLL(str(so))
    lib.encounter_color.argtypes=[C.c_void_p,C.c_int,C.c_void_p]
    data=Path(tmp)/'frames'
    rows=[]
    with open(data,'wb') as out:
        for path in sorted((LAB/'photos').glob('*.jpg')):
            with Image.open(path) as raw:
                im=ImageOps.fit(ImageOps.exif_transpose(raw).convert('RGB'),(800,600))
                row=[]
                for i,(y,vu) in enumerate(cases(im)):
                    if i==0:out.write(y.tobytes()+vu.tobytes())
                    links=lib.encounter_color(y.ctypes.data,2,vu.ctypes.data)
                    row.append([lib.morphology(),lib.species()] if links else [0,0])
                    if i==0:out.write(y.tobytes()+bytes(row[-1]))
                rows.append(row)
    assert rows,'Restore lab/photos first'
    result=np.array(rows)
    for k,label in enumerate(['body plan','ID']):
        a=result[:,:,k]
        print(label,'distinct baseline',len(set(a[:,0])-{0}),'all',len(set(a.flat)-{0}),
              'repeat (missing counts as failure)',np.mean((a[:,:1]==a[:,1:])&(a[:,1:]!=0)))
    subprocess.run(['node','-e',"""
const fs=require('node:fs');
const w=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync('web/zone.wasm'))).exports;
const y=Buffer.from(w.memory.buffer,w.buffer(),307200),vu=Buffer.from(w.memory.buffer,w.chroma_buffer(),2400);
const b=Buffer.alloc(616802),file=fs.openSync(process.argv[1],'r');
let n=0;
while(fs.readSync(file,b,0,b.length,null)===b.length){
 y.set(b.subarray(0,y.length));vu.set(b.subarray(307200,309600));
 w.encounter_color(w.buffer(),2,w.chroma_buffer());
 if(!y.equals(b.subarray(309600,616800))||w.morphology()!==b[616800]||w.species()!==b[616801])throw Error('mismatch '+n);
 n++;
}
console.log(n,'native and wasm exposures agree');
""",data],cwd=LAB.parent,check=True)
