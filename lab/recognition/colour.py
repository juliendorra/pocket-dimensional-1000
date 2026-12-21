"""Measure four cold-start seed policies on identical RGB crops. No saved state."""
import ctypes as C, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from bench import LAB, CORE
library='''
#include "hunt.c"
int family(const uint8_t *p,const uint8_t *vu,int mode){
    Tint c=mode<0?(Tint){0,0}:palette_tint(vu,mode);
    return zone_seed(p,2,160,120,c).form;
}
'''
def planes(im):
    rgb=np.asarray(im,dtype=np.int32)
    y=(rgb[:,:,0]*77+rgb[:,:,1]*150+rgb[:,:,2]*29)>>8
    # Mean of four 2 x 2 samples in each 16 x 16 tile.
    def tile(a):
        s=a.reshape(30,16,40,16)[:,[4,5,10,11],:,:][:,:,:,[4,5,10,11]]
        return s.sum(axis=(1,3))
    v=tile(rgb[:,:,0]-y)*182
    u=tile(rgb[:,:,2]-y)*144
    vu=np.stack((v,u),axis=2)/4096
    return y.astype('uint8'),np.clip(128+np.trunc(vu),0,255).astype('uint8')
def cases(im):
    # Reference, horizontal pan, vertical shift, step closer, step back.
    for x,y,w in [(80,60,640),(145,60,640),(80,105,640),(150,113,500),(20,15,760)]:
        yield planes(im.crop((x,y,x+w,y+3*w//4)).resize((640,480),Image.Resampling.BILINEAR))
def main():
    with tempfile.TemporaryDirectory() as tmp:
        so=Path(tmp)/'color.so'
        subprocess.run(['cc','-DPD_ZONE','-shared','-fPIC','-O2','-I',CORE,'-x','c','-','-o',so],input=library,text=True,check=True)
        fn=C.CDLL(str(so)).family
        fn.argtypes=[C.c_void_p,C.c_void_p,C.c_int]
        samples=[]
        for path in sorted((LAB/'photos').glob('*.jpg')):
            with Image.open(path) as raw:
                im=ImageOps.fit(ImageOps.exif_transpose(raw).convert('RGB'),(800,600))
            samples.append([[fn(y.ctypes.data,vu.ctypes.data,i) for i in (-1,2,1,0)] for y,vu in cases(im)])
        values=np.array(samples)
        for label,a in zip(['luma','rarest','regional','blend'],values.transpose(2,0,1)):
            bins=np.bincount(a[:,0],minlength=7)[1:]
            print(label,'families',bins,'changed',sum(a[:,0]!=values[:,0,0]),'same family by movement',np.round(np.mean(a[:,1:]==a[:,0:1],axis=0),3),'avg',round(float(np.mean(a[:,1:]==a[:,0:1])),3))
if __name__=='__main__':main()
