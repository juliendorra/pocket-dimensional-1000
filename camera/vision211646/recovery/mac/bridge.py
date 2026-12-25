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


READ_ERRORS = (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException)


def kernel_media():
    """Fallback when the ioreg plist omits the media subtree or registry ID.
    Read only IOMedia objects descended from a stock USB host device.
    """
    import ctypes as c
    io = c.CDLL('/System/Library/Frameworks/IOKit.framework/IOKit')
    cf = c.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    u, ptr, string = c.c_uint32, c.c_void_p, c.c_char_p
    def function(lib, name, result, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = result, args
        return f
    matching = function(io, 'IOServiceMatching', ptr, string)
    services = function(io, 'IOServiceGetMatchingServices', u, u, ptr, c.POINTER(u))
    advance = function(io, 'IOIteratorNext', u, u)
    release = function(io, 'IOObjectRelease', u, u)
    entry_id = function(io, 'IORegistryEntryGetRegistryEntryID', u, u, c.POINTER(c.c_uint64))
    iterate = function(io, 'IORegistryEntryCreateIterator', u, u, string, u, c.POINTER(u))
    conforms = function(io, 'IOObjectConformsTo', u, u, string)
    prop = function(io, 'IORegistryEntryCreateCFProperty', ptr, u, ptr, ptr, u)
    make_key = function(cf, 'CFStringCreateWithCString', ptr, ptr, string, u)
    typ = function(cf, 'CFGetTypeID', c.c_ulong, ptr)
    num_type = function(cf, 'CFNumberGetTypeID', c.c_ulong)
    str_type = function(cf, 'CFStringGetTypeID', c.c_ulong)
    number = function(cf, 'CFNumberGetValue', c.c_bool, ptr, c.c_int, ptr)
    text = function(cf, 'CFStringGetCString', c.c_bool, ptr, ptr, c.c_long, u)
    drop = function(cf, 'CFRelease', None, ptr)
    utf8 = 0x08000100
    def get(node, name):
        key = make_key(None, name, utf8)
        if not key:
            raise OSError('key')
        value = prop(node, key, None, 0)
        drop(key)
        if not value:
            return None
        try:
            if typ(value) == num_type():
                n = c.c_int64()
                if number(value, 4, c.byref(n)):  # kCFNumberSInt64Type
                    return n.value
            if typ(value) == str_type():
                buf = c.create_string_buffer(64)
                if text(value, buf, len(buf), utf8):
                    return buf.value.decode()
        finally:
            drop(value)
    def entries(iterator):
        try:
            while node := advance(iterator):
                try:
                    yield node
                finally:
                    release(node)
        finally:
            release(iterator)
    hosts = u()
    match = matching(b'IOUSBHostDevice')
    if not match or services(0, match, c.byref(hosts)):
        raise OSError('USB services unavailable')
    found = []
    for host in entries(hosts):
        if (get(host,b'idVendor'), get(host,b'idProduct')) != STOCK:
            continue
        key, children = c.c_uint64(), u()
        if entry_id(host, c.byref(key)) or iterate(host, b'IOService', 1, c.byref(children)):
            raise OSError('camera descendants unavailable')
        media = [{'BSD Name':get(child,b'BSD Name')} for child in entries(children)
                 if conforms(child,b'IOMedia')]
        found.append(dict(IORegistryEntryID=key.value, locationID=get(host,b'locationID'),
                          idVendor=STOCK[0], idProduct=STOCK[1], IORegistryEntryChildren=media))
    return found


def camera_disks(device, service):
    disks = set()
    for dev in nodes(service):
        if (dev.get('idVendor'), dev.get('idProduct')) != STOCK:
            continue
        if not any(device.get(k) and device[k] == dev.get(k) for k in ('IORegistryEntryID', 'locationID')):
            continue
        if any(device.get(k) and dev.get(k) and device[k] != dev[k] for k in ('IORegistryEntryID', 'locationID')):
            continue
        for child in nodes(dev):
            name = child.get('BSD Name')
            match = re.fullmatch(r'(disk[0-9]+)(?:s[0-9]+)*', name) if isinstance(name,str) else None
            if match:
                disks.add(match[1])
    return disks


def snapshot():
    try:
        tree = read_tree('-p', 'IOUSB')
    except READ_ERRORS:
        # A failed USB-plane export does not imply a missing card. Use
        # only host device roots so descendant copies aren't counted twice.
        tree = read_tree('-r', '-c', 'IOUSBHostDevice')
        tree = [{k:v for k,v in dev.items() if k != 'IORegistryEntryChildren'} for dev in tree]
    result = mode(tree)
    if result != 'STORAGE':
        return result, None
    device = next(n for n in nodes(tree) if (n.get('idVendor'), n.get('idProduct')) == STOCK)
    entry = device.get('IORegistryEntryID') or device.get('locationID')
    try:
        disks = camera_disks(device, read_tree('-r', '-c', 'IOUSBHostDevice'))
    except READ_ERRORS:
        disks = set()
    if not disks and sys.platform == 'darwin':
        try:
            native = kernel_media()
        except (OSError, AttributeError, ValueError):
            native = []
        if len(native) > 1:
            return 'MULTIPLE', None
        if native and not entry:
            # One stock device in both views. Use its live IOKit identity
            # when the serialized registry omitted both identifying keys.
            device = native[0]
            entry = device['IORegistryEntryID']
        disks = camera_disks(device, native)
    if not isinstance(entry, int) or entry <= 0:
        return 'MANUAL', 'usb:stock'
    manual = ('MANUAL', 'usb:'+str(entry))
    if not disks:
        return manual
    if len(disks) != 1:
        return 'AMBIGUOUS', None
    disk = disks.pop()
    identity = f'{entry}:{disk}'
    try:
        mounts = subprocess.check_output(['/sbin/mount'], timeout=8).decode(errors='replace')
    except READ_ERRORS:
        return manual
    if not mounts.strip():
        return manual
    if not re.search(r'^/dev/'+disk+r'(?:s[0-9]+)* on ', mounts, re.M):
        # The script never needed diskutil to load RAM. Neither do we when
        # the camera has no mounts. Only an automatic unmount needs metadata.
        return 'READY', identity
    try:
        info = plistlib.loads(subprocess.check_output(
            ['/usr/sbin/diskutil', 'info', '-plist', '/dev/'+disk], timeout=15))
    except READ_ERRORS:
        return 'MANUAL_MOUNTED', None
    if (info.get('DeviceIdentifier') != disk or info.get('Whole',info.get('WholeDisk')) is not True
            or info.get('Internal') is not False or info.get('BusProtocol',info.get('Protocol')) != 'USB'
            or info.get('VirtualOrPhysical', 'Physical') != 'Physical'):
        return 'MANUAL_MOUNTED', None
    return 'MOUNTED', identity


def prepare(expected):
    # Re-identify after macOS authorization. Never force, eject or format.
    status, identity = snapshot()
    if expected and expected.startswith('usb:'):
        # The manual route cannot unmount anything, even if a disk appears
        # while the authorization prompt is open.
        if status == 'MANUAL' and identity == expected:
            return 'READY'
        if status == 'READY' and expected == 'usb:'+identity.partition(':')[0]:
            return 'READY'
        return 'BUSY' if status in ('MOUNTED', 'MANUAL_MOUNTED') else 'CHANGED'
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


# Applied only to the verified temporary desktop helper. The installer image
# and all stock descriptor, ROM, build and read-back checks stay pinned.
def adapt_host(folder):
    def edit(path, replacements):
        source = path.read_text()
        for old, new in replacements:
            if source.count(old) != 1:
                raise ValueError(f'unexpected host code in {path.name}')
            source = source.replace(old, new)
        path.write_text(source)

    edit(folder/'launch.py', [
        ("lib=next((str(Path(p)/'libusb-1.0.dylib') for p in ['/opt/homebrew/lib','/usr/local/lib'] if (Path(p)/'libusb-1.0.dylib').is_file()),None)",
         "lib=os.environ['KDC_LIBUSB']"),
        ("seen=camusb.Direct().call('seen')",
         "print('PD_STEP ENUM',flush=True)\nseen=camusb.Direct().call('seen')"),
    ])
    edit(folder/'tools'/'camusb.py', [
        ('        device, config, strings = self.info([3])',
         "        print('PD_STEP DESCRIPTORS',flush=True)\n        device, config, strings = self.info([3])"),
        ('        self.claim()\n        ident = self.inquiry()',
         "        print('PD_STEP CLAIM',flush=True)\n        self.claim()\n        print('PD_STEP INQUIRY',flush=True)\n        ident = self.inquiry()"),
        ('                dev.detach_kernel_driver(intf.bInterfaceNumber)',
         "                print('PD_STEP DETACH',flush=True)\n                dev.detach_kernel_driver(intf.bInterfaceNumber)"),
        ('            util.claim_interface(dev, intf.bInterfaceNumber)',
         '            claim_after_unmount(dev, util, intf.bInterfaceNumber, self.usb.core.USBError)'),
        ('class Direct:', CLAIM_HELPER+'\nclass Direct:'),
        ("        print('sending 0xDA", "        print('PD_STEP HANDOFF',flush=True)\n        print('sending 0xDA"),
    ])


CLAIM_HELPER = """
def claim_after_unmount(dev, util, iface, usb_error):
    if (dev.idVendor, dev.idProduct) != IDS['stock']:
        return util.claim_interface(dev, iface)
    print('PD_STEP CLAIM', flush=True)
    for delay in (0, .15, .35, .65):
        if delay:
            time.sleep(delay)
        try:
            return util.claim_interface(dev, iface)
        except usb_error as exc:
            # Retry only LIBUSB_ERROR_BUSY on this same verified stock
            # device. No second detach, INQUIRY, loader or RAM command.
            if getattr(exc, 'backend_error_code', None) != -6 or delay == .65:
                raise
"""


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
    if 'PD_STEP HANDOFF' in log or 'sending 0xDA' in log:
        return 'UNCONFIRMED'
    if 'No launch attempted' in log:
        for hint, state in [('Multiple matching devices', 'MULTIPLE'), ('Webcam mode', 'WEBCAM'),
                            ('Loader or running application', 'CHECK_SCREEN')]:
            if hint in log:
                return state
    if 'Access denied' in log or 'Operation not permitted' in log or 'Permission denied' in log:
        return 'USB_DENIED'
    if 'Resource busy' in log or 'Device or resource busy' in log:
        return 'USB_BUSY'
    if 'No launch attempted' in log and 'no matching USB IDs' in log:
        return 'USB_MISSING'
    if 'No launch attempted' in log or 'nothing was changed on the camera' in log:
        return 'USB_FAILED'
    return 'UNCONFIRMED'


def report_load(code, log):
    status = load_result(code, log)
    if status == 'RAM_OK':
        return status
    steps = re.findall(r'^PD_STEP ([A-Z]+)$', log, re.M)
    step = steps[-1] if steps else 'USB'
    if 'PD_STEP HANDOFF' in log:
        step = 'LOADER'
    if 'starting the image' in log or 'Launch sent' in log:
        step = 'APP'
    elif 'read-back mismatch' in log or 'STOPPED before the image' in log:
        step = 'RAM'
    # Keep one relevant protocol error, never paths, traceback, USB serials,
    # registry dumps, environment or authorization output.
    lines = [line.strip() for line in log.splitlines() if line.strip()]
    message = ''
    for line in reversed(lines):
        if line.startswith(('nothing was changed', 'No launch attempted', 'PD_STEP ', 'the camera returns')):
            continue
        if '[Errno ' in line:
            line = line[line.index('[Errno '):]
        if line.startswith(('[Errno ', 'stock USB descriptors differ', 'not a Buildwin',
                            'no SCSI mass-storage interface', 'the loader did not become usable',
                            'short data', 'short command', 'bad status', 'camera not found in stock',
                            'Mac cannot see a matching camera', 'More than one camera',
                            'Multiple matching devices', 'Webcam mode', 'Loader or running application',
                            'Access denied', 'Resource busy', 'Device or resource busy',
                            'bad request for info:', 'bad request for claim:', 'bad request for cmd:',
                            'USBError:', 'libusb:', 'The device has no langid', 'Unknown USB mode', 'libusb •')):
            message = line.split(' on the bus:')[0].split('; on the bus:')[0]
            if '/' in message or '|' in message:
                message = ''
            break
    return status+'|'+step+' · '+(message[:104] or status)


def checked(path):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('kit size')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE:
        raise ValueError('kit integrity')
    return data


def execute(path, write, expected=None, verbose=False):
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
        adapt_host(folder)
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
            # Give Disk Arbitration time to settle, then recheck before opening USB.
            import time
            time.sleep(.65)
            state, current = snapshot()
            if expected.startswith('usb:'):
                if not ((state == 'MANUAL' and current == expected) or (state == 'READY' and 'usb:'+current.partition(':')[0] == expected)):
                    return 'CHANGED'
            elif state != 'READY' or current != expected:
                return 'CHANGED'
        result = subprocess.run(args + ['--ram' if write else '--dry-run'], cwd=folder,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env={'PATH': SAFE_PATH, 'LANG': 'en_US.UTF-8', 'KDC_LIBUSB': str(lib)})
        log = result.stdout.decode(errors='replace')
        if not write:
            return 'CHECKED' if result.returncode == 0 and 'dry run:' in log else 'CHECK_FAILED'
        if verbose:
            print(log.rstrip(), flush=True)
        return report_load(result.returncode, log)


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


def terminal(path):
    # Terminal is explicit, never an automatic second launch. The elevated
    # process repeats all kit, device identity and mount checks.
    if sys.platform != 'darwin' or not sys.stdin.isatty() or os.geteuid() == 0:
        return 'CHECK_FAILED'
    preflight = execute(path, False)
    if preflight != 'CHECKED':
        return preflight
    state, identity = snapshot()
    print('PD1000 • Mac 1.5 • RC1 • 211646 / 856015 •', state)
    if state not in ('READY','MOUNTED','MANUAL'):
        return state
    print('Caméra sur écran USB d’origine uniquement. Batterie chargée, deux sauvegardes identiques.')
    print('Stock USB screen only. Fully charged camera, two matching backups. Close all card files.')
    if state == 'MANUAL':
        print('Confirmez que les volumes de la caméra sont déjà démontés. Sinon, annulez.')
        print('Confirm that the camera volumes are already unmounted. If unsure, cancel.')
    elif state == 'MOUNTED':
        print('Démontage de la caméra uniquement. Only the camera disk will be unmounted.')
    print('BACK à STOCK OK annule sans écrire. PRINT puis déclencheur remplace le logiciel.')
    print('BACK at STOCK OK cancels. PRINT then SHUTTER replaces stock firmware. A power cut can brick the camera.')
    if input('Tapez RAM pour charger / Type RAM to load, Return cancels > ').strip() != 'RAM':
        return 'CANCELLED'
    code = subprocess.call(['/usr/bin/sudo', '--', '/usr/bin/env', '-i', 'PATH='+SAFE_PATH,
                            'LANG=en_US.UTF-8', sys.executable, '-I', '-B', '-S',
                            str(Path(__file__).resolve()), 'terminal-authorized', str(path), identity])
    return 'Fin du test / End of test' if code == 0 else 'Authorization or helper failed'


def main():
    action, path = sys.argv[1:3]
    path = Path(path).resolve()
    if action == 'terminal':
        return terminal(path)
    if action == 'terminal-authorized':
        return execute(path, True, sys.argv[3], verbose=True)
    if action == 'authorized':
        return execute(path, True, sys.argv[3])
    if action not in ('check', 'load', 'manual'):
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
    if action == 'manual':
        if result == 'MANUAL':
            return authorize(path, sys.argv[3], identity)
        if result == 'MOUNTED':
            return 'BUSY'
        if result == 'READY':
            return authorize(path, sys.argv[3], 'usb:'+identity.partition(':')[0])
        return result
    if result not in ('READY', 'MOUNTED') or action == 'check':
        return result
    return authorize(path, sys.argv[3], identity)


if __name__ == '__main__':
    try:
        print(main())
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile,
            plistlib.InvalidFileException, TypeError):
        print('UNCONFIRMED' if sys.argv[1] in ('authorized', 'terminal-authorized', 'load', 'manual') else 'CHECK_FAILED')
