"""Read macOS registry snapshots. Open no USB handles and send no commands."""
from collections import Counter
import plistlib
import subprocess
import sys
import time

USB = ['/usr/sbin/ioreg', '-a', '-l', '-p', 'IOUSB']
SERVICE = ['/usr/sbin/ioreg', '-a', '-l', '-r', '-c', 'IOUSBHostDevice']
ERRORS = (OSError, ValueError, plistlib.InvalidFileException, subprocess.SubprocessError)


def number(value):
    if isinstance(value, bytes) and 1 <= len(value) <= 4:
        return int.from_bytes(value, 'little')
    if isinstance(value, str):
        try:
            return int(value, 0)
        except ValueError:
            return None
    return value if type(value) is int else None


def children(node):
    return [n for n in node.get('IORegistryEntryChildren', []) if isinstance(n, dict)]


def video(node):
    if number(node.get('bInterfaceClass')) == 14:
        return True
    return any(video(c) for c in children(node)
               if 'idVendor' not in c and c.get('IOObjectClass') != 'IOUSBHostDevice')


def classify(node):
    vid, pid = number(node.get('idVendor')), number(node.get('idProduct'))
    if vid is None or pid is None or not (0 <= vid <= 65535 and 0 <= pid <= 65535):
        return None
    label = f'{vid:04x}:{pid:04x}'
    if (vid, pid) == (0x0219, 0x3280):
        label += ' stock storage'
    elif (vid, pid) == (0x1908, 0x3319):
        name = str(node.get('USB Product Name', '')).strip().lower()
        kind = {'bldr v1.00': 'BLDR descriptor only', 'jt5295 sdk debug': 'SDK debug'}
        label += ' ' + kind.get(name, 'unknown loader or SDK')
    elif (vid, pid) == (0x1908, 0x3282):
        label += ' possible webcam ID'
    if number(node.get('bDeviceClass')) == 14 or video(node):
        label += ' USB Video class'
    return label


def snapshot(raw, roots_only=False):
    # IOService -r already returns all matching roots, including downstream
    # devices. IOUSB returns the entire bus hierarchy and needs traversal.
    result = {}
    def visit(node):
        if not isinstance(node, dict):
            return
        label = classify(node)
        if label:
            # Distinguish two identical devices without printing identifiers.
            key = number(node.get('IORegistryEntryID'))
            if key is None:
                key = number(node.get('locationID'))
            token = (label, key)
            result[token] = result.get(token, 0) + 1
        if not roots_only:
            for child in children(node):
                visit(child)
    root = plistlib.loads(raw)
    for node in root if isinstance(root, list) else [root]:
        visit(node)
    return Counter(result)


def poll(cmd):
    return snapshot(subprocess.check_output(cmd, timeout=4), cmd == SERVICE)


def delta(previous, current):
    for action, changes in [('removed', previous-current), ('added', current-previous)]:
        for label, _ in changes.elements():
            yield action + ' ' + label


def main():
    if sys.platform != 'darwin':
        print('Requires macOS.')
        return 2
    print('PD1000 USB observation v2. Start disconnected. Reading baseline...', flush=True)
    views = {}
    for name, cmd in [('USB', USB), ('Service', SERVICE)]:
        try:
            before = poll(cmd)
        except ERRORS:
            print(name, 'baseline unavailable')
            continue
        print(name, 'baseline device count', sum(before.values()))
        views[name] = [cmd, before, 0, 0]
    if not views:
        print('No registry access. Inconclusive.')
        return 2
    print('CONNECT NOW. No card. Let the camera enter webcam mode. Watch for 30 s.', flush=True)
    start = time.monotonic()
    events = 0
    while time.monotonic()-start < 30:
        for name, state in views.items():
            cmd, previous, count, errors = state[:4]
            if cmd == SERVICE and count > 0 and time.monotonic()-state[4] < 1:
                continue
            try:
                now = poll(cmd)
            except ERRORS:
                state[3] += 1
                continue
            t = time.monotonic()
            for item in delta(previous, now):
                print(f'{t-start:5.2f} s  {name}  {item}', flush=True)
                events += 1
            state[:] = [cmd, now, count+1, errors, t]
        time.sleep(0.06)
    for name, state in views.items():
        print(f'{name}: {state[2]} samples, {state[3]} errors, {sum(state[1].values())} devices at end')
    if not events:
        print('No visible registry changes. Inconclusive even if camera displayed webcam mode.')
    print('Done. The two views may show the same device. Brief events can be missed.')
    print('A descriptor alone does not establish independent recovery.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
