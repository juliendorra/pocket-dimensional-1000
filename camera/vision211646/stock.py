"""Experimental, offline JPEG path. Does not connect to a camera or write an SD card."""
from pathlib import Path
import argparse
import ctypes
import io
import subprocess
import tempfile
from PIL import Image, ImageOps
from board import CORE, HERE


def build(path):
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',
                    '-I',CORE,HERE/'receipt.c',CORE/'hunt.c','-o',path],check=True)
    lib=ctypes.CDLL(str(path))
    lib.receipt.argtypes=[ctypes.c_void_p]*3+[ctypes.c_int]*3
    return lib


def develop(lib,image,fr=False):
    frame=ImageOps.fit(ImageOps.exif_transpose(image).convert('L'),(320,240))
    dots=ctypes.create_string_buffer(384*672)
    scratch=ctypes.create_string_buffer(320*240)
    source=frame.tobytes()
    links=lib.receipt(dots,scratch,source,160,120,fr)
    if not links:
        raise ValueError('No resonance at the center. Try a more detailed subject.')
    return Image.frombytes('L',(384,672),dots.raw).point(lambda n:255-n*255//32)


def encode(paper):
    # Stock print traversal uses successive image columns as paper lines.
    photo=paper.transpose(Image.Transpose.ROTATE_90).convert('RGB')
    stream=io.BytesIO()
    photo.save(stream,format='JPEG',quality=92,progressive=False,subsampling=2)
    if not 512<=stream.tell()<=204800:
        raise ValueError('Outside the conservative JPEG playback size range')
    return stream.getvalue()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--fr',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        with Image.open(args.input) as im:
            data=encode(develop(build(Path(tmp)/'libhunt.so'),im,args.fr))
    with args.output.open('xb') as f:
        f.write(data)
    print('Experimental stock playback JPEG',len(data),'bytes')
