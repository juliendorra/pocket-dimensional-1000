"""Package a single Finder entry point using the verified first-install kit."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

import runtime
from check_runtime import verify_runtime

SOURCE = Path(__file__).resolve().parent
KIT_SHA = 'c1aea07ab496bfa3e9a83d0bd8968dd04948a0d0a23d38b2194419b67ce829c2'
ROOT = 'PD1000-497-WebUSB-Mac/'
NAME = 'PD1000-Mac'
LOCAL = "lib=next((str(Path(p)/'libusb-1.0.dylib') for p in ['/opt/homebrew/lib','/usr/local/lib'] if (Path(p)/'libusb-1.0.dylib').is_file()),None)"
FALLBACK = "lib=str(base/'Runtime/lib/libusb-1.0.dylib')"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(kit, output):
    if digest(kit) != KIT_SHA:
        raise ValueError('Expected the verified RC1 first-install archive')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        folder = work / NAME
        support = folder / 'Support'
        support.mkdir(parents=True)
        with zipfile.ZipFile(kit) as z:
            for name in z.namelist():
                rel = name.removeprefix(ROOT)
                if name.endswith('/') or not (rel.startswith(('tools/', 'apxtool/', 'ram/')) or
                      rel in ('LICENSE','SDK-LICENSE','Credits.txt','launch.py','usb_mode.py','pyusb-1.3.1-py3-none-any.whl')):
                    continue
                dest = support / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(name))
                dest.chmod(0o644)
        original = (support / 'launch.py').read_text()
        if original.count(LOCAL) != 1:
            raise ValueError('Unexpected library lookup')
        (support / 'launch_bundled.py').write_text(original.replace(LOCAL, FALLBACK))
        shutil.copyfile(SOURCE/'bridge.py', support/'bridge.py')
        shutil.copyfile(SOURCE/'README.md', folder/'README.txt')
        runtime.bundle(work, support)
        if sys.platform != 'darwin':
            for file in sorted((support/'Runtime').rglob('*')):
                if file.is_file() and (file.suffix in ('.dylib','.so') or file.name=='python3.12'):
                    subprocess.run([os.environ['RCODESIGN'], 'sign', file],check=True)
        manifest = support/'SHA256SUMS'
        manifest.write_text(''.join(f'{digest(f)}  {f.relative_to(support)}\n'
                                    for f in sorted(support.rglob('*')) if f.is_file()))
        shell = (SOURCE/'Install.command').read_text()
        command = folder/'Install.command'
        command.write_text(shell.replace('@HASH@', digest(manifest)))
        command.chmod(0o755)
        with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(folder.rglob('*')):
                if f.is_file():
                    z.write(f,f.relative_to(work))
    verify(output, kit)


def verify(output, kit):
    if digest(kit) != KIT_SHA:
        raise ValueError('Unexpected input')
    with zipfile.ZipFile(output) as z, zipfile.ZipFile(kit) as src:
        items = z.namelist()
        entry = NAME+'/Install.command'
        assert [f for f in items if f.endswith('.command')] == [entry]
        assert z.getinfo(entry).external_attr >> 16 & stat.S_IXUSR
        assert not any('.app/' in f or f.endswith('.pd2') for f in items)
        prefix = NAME+'/Support/'
        for name in src.namelist():
            rel = name.removeprefix(ROOT)
            if not name.endswith('/') and (rel.startswith(('tools/','ram/','apxtool/')) or rel in ('launch.py','usb_mode.py','pyusb-1.3.1-py3-none-any.whl')):
                assert z.read(prefix+rel) == src.read(name)
        assert z.read(prefix+'launch_bundled.py') == src.read(ROOT+'launch.py').replace(LOCAL.encode(),FALLBACK.encode())
        print(f'PASS {verify_runtime(z)} runtime binaries, both architectures')
        with tempfile.TemporaryDirectory(prefix='PD test ') as tmp:
            z.extractall(tmp)
            subprocess.run(['zsh',str(Path(tmp)/entry),'--dry-run'],check=True)
    print(digest(output),output)


if __name__ == '__main__':
    build(*map(Path,sys.argv[1:]))
