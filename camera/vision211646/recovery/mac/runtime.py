"""Reproducible, relocatable CPython + libusb for the first-install helper."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

PBS='https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%2B20261215-'
WHEELS='https://files.pythonhosted.org/packages/'
SOURCES={
    'pd-arm64.tar.gz':(PBS+'aarch64-apple-darwin-install_only_stripped.tar.gz','608715a9847420a9928bdf8d2fb8138b85fdd688880a5f957c25513160597255'),
    'pd-x86_64.tar.gz':(PBS+'x86_64-apple-darwin-install_only_stripped.tar.gz','c6383b7e07bfda82bde259e716b1a66b57e794601bc883c4a60a14d5685fa995'),
    'pd-arm64.whl':(WHEELS+'52/39/9da61be368c2d4b72a281e134783500282f723bb706adfe8b608976c5b6c/libusb_package-1.0.30.1-py3-none-macosx_11_0_arm64.whl','46c7ca9931c46cd63ff89ce17c947653c3c5dec46a441c6bc103f1fda86d52df'),
    'pd-x86_64.whl':(WHEELS+'fa/96/9a8ee916d1503b4137a5684faacf02c3452c8c3d66959ebceb85ea54ad0b/libusb_package-1.0.30.1-py3-none-macosx_10_9_x86_64.whl','7ee86d9e1092f22239be28ae45e12cd47d65f4fa19f71e83f1f1036b97295cdc'),
    'pd-libusb-source.tar.bz2':('https://github.com/libusb/libusb/releases/download/v1.0.30/libusb-1.0.30.tar.bz2','fea36f34f9156400209595e300840767ab1a385ede1dc7ee893015aea9c6dbaf'),
}
PYTHON='bin/python3.12'
USB='lib/libusb-1.0.dylib'
STDLIB='lib/python3.12/'
ARCHS=('arm64','x86_64')

def dependencies(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for name,(url,digest) in SOURCES.items():
        path=cache/name
        if not path.exists():
            with urllib.request.urlopen(url,timeout=120) as response:
                data=response.read()
            if hashlib.sha256(data).hexdigest()!=digest:
                raise ValueError(name)
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(name)

def bundle(work,res):
    cache=Path(os.environ.get('PD_RUNTIME_CACHE',Path.home()/'.cache'/'pd1000'))
    dependencies(cache)
    target=res/'Runtime'
    slices={}
    for arch in ARCHS:
        with tarfile.open(cache/f'pd-{arch}.tar.gz') as t:
            for f in t:
                if not f.isfile() or not f.name.startswith('python/') or '..' in Path(f.name).parts:
                    continue
                rel=f.name[7:]
                if rel.startswith(STDLIB):
                    part=rel[len(STDLIB):].split('/')[0]
                    if part in ('test','site-packages','ensurepip','tkinter','idlelib','turtledemo','venv','lib2to3','config-3.12-darwin'):
                        continue
                    if part=='lib-dynload':
                        if not rel.endswith('.so') or Path(rel).name.startswith(('_tkinter.','_test','_xx','xxsubtype.')):
                            continue
                    elif arch==ARCHS[0] and (rel.endswith('.py') or rel.endswith('LICENSE.txt')):
                        dst=target/rel
                        dst.parent.mkdir(parents=True,exist_ok=True)
                        dst.write_bytes(t.extractfile(f).read())
                        continue
                    else:
                        continue
                elif rel!=PYTHON:
                    continue
                slices.setdefault(rel,[]).append(t.extractfile(f).read())
        with zipfile.ZipFile(cache/f'pd-{arch}.whl') as z:
            slices.setdefault(USB,[]).append(z.read('libusb_package/libusb-1.0.dylib'))
    for rel,parts in slices.items():
        assert len(parts)==2,rel
        dest=target/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        for arch,part in zip(ARCHS,parts):
            (work/arch).write_bytes(part)
        binaries=[work/a for a in ARCHS]
        if sys.platform=='darwin':
            subprocess.run(['lipo','-create',*binaries,'-output',dest],check=True)
            subprocess.run(['codesign','--force','--sign','-',dest],check=True)
        else:
            subprocess.run([os.environ['RCODESIGN'],'macho-universal-create','--output',dest,*binaries],check=True,stdout=subprocess.DEVNULL)
        dest.chmod(0o755)
    source=cache/'pd-libusb-source.tar.bz2'
    shutil.copyfile(source,target/'libusb-1.0.30.tar.bz2')
    with tarfile.open(source) as tar:
        (target/'libusb-COPYING.txt').write_bytes(tar.extractfile('libusb-1.0.30/COPYING').read())
    (target/'NOTICE.txt').write_text(
        'CPython 3.12.16 via python-build-standalone (20261215). Subset of standard library, combined macOS slices. See lib/python3.12/LICENSE.txt.\n'
        'libusb 1.0.30 via libusb-package 1.0.30.1. Dynamically loaded. LGPL 2.1 or later. See libusb-COPYING.txt and included source.\n'
        +''.join(url+'\n'+digest+'\n' for url,digest in SOURCES.values()))
