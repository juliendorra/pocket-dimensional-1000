"""Pack a standard SDK game and optional flash assets for offline cold boot."""
import argparse
import json
from pathlib import Path
import re
import struct
import zlib
from stage import CAM, digest, require
from webusb import WORK, APP, META

SAVE = 0x1f8000
CAPACITY = SAVE - APP
HEADER = struct.Struct('<7I16s2I')
BANKS = [(0x2180000, 0x20000), (0x2220000, 0xc0000), (0x22e0000, 0x120000)]
WINDOWS = BANKS + [(0x2200000, 0x4000), (0x2210000, 0x10000), (0x2080000, 0x80000)]
GAME = CAM/'out/rehearsal/printer5/build/pd1000.manifest.json'


def manifest(path):
    m = json.loads(path.read_text())
    require(m['board']=='vision-211646' and m['entry']==BANKS[0][0] and
            m['clock_policy']=='sdk-pll1-144' and m['layout']=='standard', 'target')
    require(sorted(map(tuple, m['reservations'])) in (sorted(WINDOWS), sorted(WINDOWS[:-1])), 'RAM windows')
    require(len(m['segments']) in (2, 3), 'segment count')
    parts = []
    for row, (address, limit) in zip(m['segments'], BANKS):
        require(row['address']==address and 0<row['bytes']<=row['memory_bytes']<=limit,
                'unexpected segment')
        require(Path(row['file']).name==row['file'], 'segment path')
        data = (path.parent/row['file']).read_bytes()
        require(len(data)==row['bytes'] and digest(data)==row['sha256'], 'segment hash')
        parts.append(data)
    if len(parts)==2:
        parts.append(b'')
    return m['build_id'], parts


def compose(base, build, parts, resources=b''):
    require(len(base)==0x200000 and len(parts)==3, 'layout')
    require(re.fullmatch('[a-f0-9]{16}', build) and build.encode() in parts[0], 'build ID')
    require(b'PD1000-USB-RAM1\0' in parts[0], 'missing receiver')
    a, b, c = map(len, parts)
    require(a and b and all(len(p)<=bank[1] for p,bank in zip(parts,BANKS)), 'RAM limits')
    require(a+b+c+len(resources)<=CAPACITY, 'flash capacity')
    body = b''.join(parts) + resources
    record = HEADER.pack(0x31434450,211646,2,3,a,b,zlib.crc32(body),build.encode(),c,len(resources))
    record += struct.pack('<I', zlib.crc32(record))
    image = bytearray(base)
    image[META:APP] = record.ljust(APP-META,b'\xff')
    image[APP:APP+len(body)] = body
    require(len(image)==len(base) and image[:META]==base[:META] and
            image[SAVE:]==base[SAVE:], 'preserved regions')
    return image


if __name__=='__main__':
    from review_install import fixtures
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,default=GAME)
    parser.add_argument('--resources',type=Path)
    args = parser.parse_args()
    base = fixtures()[1]
    build, parts = manifest(args.manifest)
    resources = args.resources.read_bytes() if args.resources else b''
    image = compose(base,build,parts,resources)
    (WORK/'EXTENDED-EMU-ONLY.bin').write_bytes(image)
    print(build, sum(map(len,parts)), 'RAM bytes,', len(resources), 'flash asset bytes,',
          CAPACITY, 'total capacity')
