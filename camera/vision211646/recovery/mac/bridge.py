"""Embedded in the Mac app. All arguments except the resource location are fixed."""
import hashlib
import io
import os
from pathlib import Path
import plistlib
import re
import shlex
import subprocess
import sys
import tempfile
import zipfile

ARCHIVE = 'c1aea07ab496bfa3e9a83d0bd8968dd04948a0d0a23d38b2194419b67ce829c2'
ROOT = 'PD1000-497-WebUSB-Mac'
BUILD = 'c9d650f3ea2dc15b'
STOCK, WEBCAM, OTHER = (0x219, 0x3280), (0x1908, 0x3282), (0x1908, 0x3319)
SAFE_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'


def nodes(obj):
    if isinstance(obj, dict):
        yield obj
        yield from nodes(obj.get('IORegistryEntryChildren', []))
    elif isinstance(obj, list):
        for child in obj:
            yield from nodes(child)


def mode(tree):
    ids = [(n.get('idVendor'), n.get('idProduct')) for n in nodes(tree)]
    matches = [ident for ident in ids if ident in (STOCK, WEBCAM, OTHER)]
    if not matches:
        return 'ABSENT'
    if len(matches) != 1:
        return 'MULTIPLE'
    return {STOCK: 'STORAGE', WEBCAM: 'WEBCAM', OTHER: 'CHECK_SCREEN'}[matches[0]]


def mount_state(tree, mounts):
    # Inspect only media descended from the selected USB storage device.
    disks = set()
    for dev in nodes(tree):
        if (dev.get('idVendor'), dev.get('idProduct')) != STOCK:
            continue
        for child in nodes(dev):
            name = child.get('BSD Name', '')
            match = re.fullmatch(r'(disk[0-9]+)(?:s[0-9]+)*', name)
            if match:
                disks.add(match[1])
    if not disks:
        return 'MANUAL'
    if len(disks) != 1:
        return 'MULTIPLE'
    mounted = set(re.findall(r'^/dev/(disk[0-9]+)(?:s[0-9]+)* on ', mounts, re.M))
    return 'MOUNTED' if disks & mounted else 'READY'


def state():
    def read(*args):
        return plistlib.loads(subprocess.check_output(
            ['/usr/sbin/ioreg', '-a', '-l', *args], timeout=15))
    result = mode(read('-p', 'IOUSB'))
    if result != 'STORAGE':
        return result
    tree = read('-r', '-c', 'IOUSBHostDevice')
    mounts = subprocess.check_output(['/sbin/mount'], timeout=8).decode(errors='replace')
    return mount_state(tree, mounts)


def checked(path):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('kit size')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE:
        raise ValueError('kit integrity')
    return data


def execute(path, write):
    # Both processes check the exact archive *before* extracting the same bytes.
    data = checked(path)
    with tempfile.TemporaryDirectory(dir='/private/tmp' if sys.platform == 'darwin' else None) as tmp:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            archive.extractall(tmp)
        folder = Path(tmp) / ROOT
        args = [sys.executable, '-I', '-B', '-S', str(folder / 'launch.py')]
        if write:
            if sys.platform != 'darwin' or os.geteuid() != 0:
                return 'AUTH'
            ready = state()
            if ready not in ('READY', 'MANUAL'):
                return ready
        result = subprocess.run(args + ['--ram' if write else '--dry-run'], cwd=folder,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env={'PATH': SAFE_PATH, 'LANG': 'en_US.UTF-8'})
        log = result.stdout.decode(errors='replace')
        if not write:
            return 'CHECKED' if result.returncode == 0 and 'dry run:' in log else 'CHECK_FAILED'
        if result.returncode == 0 and ('VERIFIED: First installer in RAM, build ' + BUILD) in log:
            return 'RAM_OK'
        if 'stock USB descriptors differ' in log or 'not a Buildwin' in log:
            return 'WRONG'
        if 'libusb' in log and 'not found' in log:
            return 'LIBUSB'
        return 'UNCONFIRMED'


def authorize(path, source):
    # Apple owns the password prompt. Pass arguments to osascript, never script fragments.
    cmd = shlex.join(['/usr/bin/env', '-i', 'PATH=' + SAFE_PATH, 'LANG=en_US.UTF-8',
                      sys.executable, '-I', '-S', '-B', '-c', source, 'authorized', str(path)])
    prompt = '''on run argv
    try
        return do shell script (item 1 of argv) with administrator privileges
    on error errText number errNumber
        if errNumber is -128 then return "CANCELLED"
        return "UNCONFIRMED"
    end try
end run'''
    result = subprocess.run(['/usr/bin/osascript', '-e', prompt, cmd], capture_output=True)
    return result.stdout.decode(errors='replace').strip() if result.returncode == 0 else 'UNCONFIRMED'


def main():
    if sys.version_info < (3, 9):
        return 'PYTHON'
    action, path = sys.argv[1:3]
    path = Path(path).resolve()
    if action == 'authorized':
        return execute(path, True)
    if action not in ('check', 'load'):
        return 'CHECK_FAILED'
    result = execute(path, False)
    if result != 'CHECKED':
        return result
    result = state()
    if result not in ('READY', 'MANUAL'):
        return result
    if not any(Path(p, 'lib/libusb-1.0.dylib').is_file() for p in ('/opt/homebrew', '/usr/local')):
        return 'LIBUSB'
    if action == 'check':
        return result
    return authorize(path, sys.argv[3])


if __name__ == '__main__':
    try:
        print(main())
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile,
            plistlib.InvalidFileException, TypeError):
        print('UNCONFIRMED' if sys.argv[1] in ('authorized', 'load') else 'CHECK_FAILED')
