"""Offline footprint review. No USB, output images or private bytes in logs.
Only the pinned public stock file can be used to construct simulator inputs.
Optional owner reads are compared separately and never passed to the emulator.
"""
import json
from pathlib import Path
import sys
import stage
from stage import CAM, digest, require
from webusb import WORK, DOCK, META, APP, END, read_dock

SECTOR = 4096
ENTRY = 0x2618
SELECTOR = 0x12618
PUBLIC = '10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c'


def diff(a, b):
    require(len(a) == len(b) == 2**21, 'expected two 2 MiB images')
    changed, erase = [], []
    for pos in range(0, len(a), SECTOR):
        x, y = a[pos:pos+SECTOR], b[pos:pos+SECTOR]
        if x != y:
            changed.append(pos)
            if any(old & new != new for old, new in zip(x, y)):
                erase.append(pos)
    return changed, erase


def fixtures():
    stock = (WORK/'dumps/stock-flash.bin').read_bytes()
    require(digest(stock) == PUBLIC, 'public stock fixture only')
    original = (WORK/'EMU-ONLY.bin').read_bytes()
    selector = (WORK/'printer5/cold.bin').read_bytes()
    dock = b''.join(read_dock())
    full = stage.image(stock, selector, meta=META)
    full[DOCK:META] = dock.ljust(META-DOCK, b'\xff')
    require(full == original, 'rebuild the cold fixture and paired binaries')
    require(stock[META:META+4] != b'PDC1', 'unexpected stock descriptor')
    # Preserve the original unused bytes, including the last dock sector.
    first = bytearray(stock)
    for start, n in [(ENTRY, 4), (SELECTOR, len(selector)), (DOCK, len(dock))]:
        first[start:start+n] = full[start:start+n]
    require(first[:ENTRY] == stock[:ENTRY] and first[META:] == stock[META:], 'unexpected overlap')
    # Remaining game-slot bytes are outside the length covered by the descriptor.
    build = CAM/'out/rehearsal/printer5/build'
    m = json.loads((build/'pd1000.manifest.json').read_text())
    size = sum(s['bytes'] for s in m['segments'])
    require(m['build_id'] == '6426507d7f1e20f1' and size <= END-APP, 'review game release')
    installed = first.copy()
    limit = APP + ((size + SECTOR - 1) // SECTOR) * SECTOR
    installed[META:limit] = full[META:limit]
    return stock, first, installed, original


def main(args):
    require(len(args) in (0, 2), 'optional arguments: flash-1.bin flash-2.bin')
    stock, first, installed, full = fixtures()
    if args:
        left, right = (Path(f).read_bytes() for f in args)
        require(left == right, 'owner reads differ')
        changes, _ = diff(stock, left)
        require(left[:0x7e600] == stock[:0x7e600], 'different boot/application window')
        print('Matching owner reads. Public stock differs only in sectors:',
              ' '.join(hex(n) for n in changes) or 'none')
    for label, src, dst in [('padded fixture', stock, full),
                            ('recovery alone', stock, first),
                            ('then game', first, installed),
                            ('combined unpadded', stock, installed)]:
        changes, erases = diff(src, dst)
        require(all(0x2000 <= a < END for a in changes), 'outside boot window')
        if src is first:
            require(min(changes) >= META, 'game overlaps recovery')
        else:
            require(set(changes) - set(erases) == {0x2000}, 'unexpected entry sector')
        print(label, len(changes), 'sectors differ,', len(erases), 'include 0 to 1 changes')
    print('Offline model only. No physical programming or restoration verified.')


if __name__ == '__main__':
    main(sys.argv[1:])
