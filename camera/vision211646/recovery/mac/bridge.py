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


def read_tree(*args):
    return plistlib.loads(subprocess.check_output(
        ['/usr/sbin/ioreg', '-a', '-l', *args], timeout=15))


def snapshot():
    """Only trust media under the one USB camera, across both IORegistry planes."""
    tree = read_tree('-p', 'IOUSB')
    result = mode(tree)
    if result != 'STORAGE':
        return result, None
    device = next(n for n in nodes(tree) if (n.get('idVendor'), n.get('idProduct')) == STOCK)
    entry = device.get('IORegistryEntryID')
    if not isinstance(entry, int) or entry <= 0:
        return 'UNKNOWN_DISK', None
    service = read_tree('-r', '-c', 'IOUSBHostDevice')
    disks = set()
    for dev in nodes(service):
        if dev.get('IORegistryEntryID') != entry or (dev.get('idVendor'), dev.get('idProduct')) != STOCK:
            continue
        for child in nodes(dev):
            match = re.fullmatch(r'(disk[0-9]+)(?:s[0-9]+)*', child.get('BSD Name', ''))
            if match:
                disks.add(match[1])
    if len(disks) != 1:
        return 'UNKNOWN_DISK', None
    disk = disks.pop()
    info = plistlib.loads(subprocess.check_output(
        ['/usr/sbin/diskutil', 'info', '-plist', '/dev/'+disk], timeout=15))
    if (info.get('DeviceIdentifier') != disk or info.get('Whole') is not True
            or info.get('Internal') is not False or info.get('BusProtocol') != 'USB'
            or info.get('VirtualOrPhysical', 'Physical') != 'Physical'):
        return 'UNKNOWN_DISK', None
    mounts = subprocess.check_output(['/sbin/mount'], timeout=8).decode(errors='replace')
    if not mounts.strip():
        return 'UNKNOWN_DISK', None
    mounted = re.search(r'^/dev/'+disk+r'(?:s[0-9]+)* on ', mounts, re.M)
    return ('MOUNTED' if mounted else 'READY'), f'{entry}:{disk}'


def prepare(expected):
    # Re-identify after macOS authorization. Never force, eject or format.
    status, identity = snapshot()
    if not expected or identity != expected:
        return 'CHANGED'
    if status == 'MOUNTED':
        disk = identity.split(':')[1]
        try:
            subprocess.run(['/usr/sbin/diskutil', 'unmountDisk', '/dev/'+disk],
                           check=True, capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return 'BUSY'
    status, identity = snapshot()
    if identity != expected:
        return 'CHANGED'
    return 'READY' if status == 'READY' else 'BUSY'


def localize_library(folder):
    # Only the temporary copy of the hash-pinned host script is adapted.
    launcher = folder / 'launch.py'
    source = launcher.read_text()
    old = "lib=next((str(Path(p)/'libusb-1.0.dylib') for p in ['/opt/homebrew/lib','/usr/local/lib'] if (Path(p)/'libusb-1.0.dylib').is_file()),None)"
    if source.count(old) != 1:
        raise ValueError('unexpected host launcher')
    launcher.write_text(source.replace(old, "lib=os.environ['KDC_LIBUSB']"))


def load_result(code, log):
    if code == 0 and 'VERIFIED: First installer in RAM, build ' + BUILD in log:
        return 'RAM_OK'
    if 'starting the image' in log or 'Launch sent' in log:
        return 'UNCONFIRMED'
    if 'stock USB descriptors differ' in log or 'not a Buildwin' in log:
        return 'WRONG'
    if 'libusb not found' in log or 'No backend available' in log:
        return 'LIBUSB'
    if 'loader did not become usable' in log:
        return 'LOADER_FAILED'
    if 'read-back mismatch' in log:
        return 'VERIFY_FAILED'
    if ('No launch attempted' in log or 'nothing was changed on the camera' in log
            or 'Access denied' in log or 'Resource busy' in log):
        return 'USB_FAILED'
    return 'UNCONFIRMED'


def checked(path):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('kit size')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE:
        raise ValueError('kit integrity')
    return data


def execute(path, write, expected=None):
    data = checked(path)
    lib = path.parent / 'Runtime/lib/libusb-1.0.dylib'
    if sys.platform == 'darwin' and (lib.exists() or write):
        import ctypes
        try:
            ctypes.CDLL(str(lib)).libusb_init
        except (OSError, AttributeError):
            return 'LIBUSB'
    with tempfile.TemporaryDirectory(dir='/private/tmp' if sys.platform == 'darwin' else None) as tmp:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            archive.extractall(tmp)
        folder = Path(tmp) / ROOT
        localize_library(folder)
        args = [sys.executable, '-I', '-B', '-S', str(folder / 'launch.py')]
        if write:
            if sys.platform != 'darwin' or os.geteuid() != 0:
                return 'AUTH'
            try:
                ready = prepare(expected)
            except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
                return 'UNKNOWN_DISK'
            if ready != 'READY':
                return ready
        result = subprocess.run(args + ['--ram' if write else '--dry-run'], cwd=folder,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env={'PATH': SAFE_PATH, 'LANG': 'en_US.UTF-8', 'KDC_LIBUSB': str(lib)})
        log = result.stdout.decode(errors='replace')
        if not write:
            return 'CHECKED' if result.returncode == 0 and 'dry run:' in log else 'CHECK_FAILED'
        return load_result(result.returncode, log)


def authorize(path, source, expected):
    cmd = shlex.join(['/usr/bin/env', '-i', 'PATH=' + SAFE_PATH, 'LANG=en_US.UTF-8',
                      sys.executable, '-I', '-S', '-B', '-c', source, 'authorized', str(path), expected])
    prompt = '''on run argv
    try
        return do shell script (item 1 of argv) with administrator privileges
    on error errText number errNumber
        if errNumber is -128 then return "CANCELLED"
        if errNumber is -60005 then return "AUTH"
        return "UNCONFIRMED"
    end try
end run'''
    result = subprocess.run(['/usr/bin/osascript', '-e', prompt, cmd], capture_output=True)
    return result.stdout.decode(errors='replace').strip() if result.returncode == 0 else 'UNCONFIRMED'


def main():
    action, path = sys.argv[1:3]
    path = Path(path).resolve()
    if action == 'authorized':
        return execute(path, True, sys.argv[3])
    if action not in ('check', 'load'):
        return 'CHECK_FAILED'
    if not (path.parent / 'Runtime/lib/libusb-1.0.dylib').is_file():
        return 'LIBUSB'
    result = execute(path, False)
    if result != 'CHECKED':
        return result
    try:
        result, identity = snapshot()
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return 'UNKNOWN_DISK'
    if result not in ('READY', 'MOUNTED') or action == 'check':
        return result
    return authorize(path, sys.argv[3], identity)


if __name__ == '__main__':
    try:
        print(main())
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile,
            plistlib.InvalidFileException, TypeError):
        print('UNCONFIRMED' if sys.argv[1] in ('authorized', 'load') else 'CHECK_FAILED')
