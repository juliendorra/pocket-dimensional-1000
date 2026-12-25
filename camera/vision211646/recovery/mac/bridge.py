"""Camera-only mount handling. No USB transfer or privileged disk operation."""
import plistlib
import re
import subprocess
import sys

STOCK, WEBCAM, OTHER = (0x219, 0x3280), (0x1908, 0x3282), (0x1908, 0x3319)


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
        print('Démontage de la carte de la caméra / Unmounting camera disk', identity.split(':')[1], flush=True)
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


PROBLEMS = {
    'ABSENT': 'Connectez la caméra allumée en mode stockage USB. / Connect the powered camera in USB storage mode.',
    'MULTIPLE': 'Branchez une seule caméra. / Connect just one camera.',
    'CHECK_SCREEN': 'Vérifiez l’écran. Jeu ou READY déjà affiché ? Utilisez WebUSB. / Check the screen. For a game or READY use WebUSB.',
    'WEBCAM': 'Mode webcam. Éteignez la caméra et vérifiez la carte FAT32. / Webcam mode. Power off and check the FAT32 card.',
    'AMBIGUOUS': 'Plusieurs disques possibles. / Camera disk is ambiguous.',
    'CHANGED': 'La caméra ou le disque a changé. / Camera or disk changed.',
    'BUSY': 'Fermez les fichiers de la carte. / Close any open files on the card.',
    'MANUAL_MOUNTED': 'Démontez les volumes de la caméra sans éjecter. / Unmount the camera volumes without ejecting.',
}


def preflight():
    state, identity = snapshot()
    if state not in ('READY', 'MOUNTED', 'MANUAL'):
        print(PROBLEMS[state])
        return 1
    if state == 'MANUAL':
        print('Disque non identifié. Démontez uniquement les volumes de la caméra dans Utilitaire de disque, sans éjecter.')
        print('Disk unknown. In Disk Utility unmount only the camera volumes without ejecting.')
        if input('Volumes démontés ? / Already unmounted? [o/y, Return cancels] ').strip().lower() not in ('o','y'):
            return 1
    print('Accès USB · Mot de passe du Mac (saisie invisible) / Mac password for USB (typing is hidden)', flush=True)
    if subprocess.call(['/usr/bin/sudo', '-v']):
        return 1
    state = prepare(identity)
    if state != 'READY':
        print(PROBLEMS[state])
        return 1
    return 0


if __name__ == '__main__':
    try:
        if sys.platform != 'darwin' or not sys.stdin.isatty() or sys.argv[1:]:
            sys.exit(1)
        sys.exit(preflight())
    except (KeyboardInterrupt, EOFError):
        sys.exit('Interrompu / Interrupted. Vérifiez la caméra. / Check the camera screen.')
    except READ_ERRORS as error:
        sys.exit(f'Erreur Mac / Mac error · {error}')
