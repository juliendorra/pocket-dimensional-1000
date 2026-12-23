"""Model the game-only update boundary, in memory. No USB or physical I/O.
Uses the two reviewed RAM payloads as test data. This is not a package
authorization scheme or a model of interrupted operations inside the NOR.
"""
import json
import struct
import zlib
from review_install import SECTOR, fixtures
from stage import CAM, digest, require
from webusb import APP, END, META

PAGE = 256
MAGIC = 0x31434450
TAG = b'PD1000-USB-RAM1\0'
HEADER = struct.Struct('<7I16s')
CAT = CAM/'out/dock/catalog'


def payload(row):
    raw = (CAT/(row['id']+'.pd1')).read_bytes()
    require(digest(raw) == row['sha'] and len(raw) == row['size'], 'fixture integrity')
    magic, board, version, bid, a, b = struct.unpack_from('<8sII16sII', raw)
    body = raw[40:]
    require((magic, board, version) == (b'PD1TRIAL', 211646, 1), 'fixture type')
    require(0 < a <= 0x20000 and b > 0 and a+b == len(body) <= END-APP, 'slot')
    require(bid == row['build'].encode() and bid in body and TAG in body, 'receiver')
    head = HEADER.pack(MAGIC, board, version, 3, a, b, zlib.crc32(body), bid)
    return head + struct.pack('<I', zlib.crc32(head)), body


def selected(image):
    # Mirror cold.c valid() for this offline model.
    head = image[META:META+44]
    magic, board, version, state, a, b, crc, bid = HEADER.unpack(head)
    if (magic, board, version, state) != (MAGIC, 211646, 1, 3):
        return None
    if zlib.crc32(head) != struct.unpack_from('<I', image, META+44)[0]:
        return None
    if not (0 < a <= 0x20000 and b > 0 and a+b <= END-APP):
        return None
    body = image[APP:APP+a+b]
    if zlib.crc32(body) == crc and TAG in body:
        return bid


def trial(before, row):
    record, body = payload(row)
    buf = bytearray(before)
    count = 0

    def change(offset, data, erase=False):
        nonlocal count
        length = len(data)
        require(META <= offset and offset+length <= END, 'protected region')
        if erase:
            require(offset % SECTOR == 0 and length == SECTOR, 'sector alignment')
        else:
            require(offset % PAGE == 0 and 0 < length <= PAGE, 'page size')
            require(buf[offset:offset+length] == b'\xff'*length, 'page not blank')
        buf[offset:offset+length] = data
        count += 1
        require(selected(buf) is None, 'incomplete game selected')

    change(META, b'\xff'*SECTOR, True)
    for pos in range(0, len(body), SECTOR):
        change(APP+pos, b'\xff'*SECTOR, True)
        for i in range(pos, min(pos+SECTOR, len(body)), PAGE):
            change(APP+i, body[i:i+PAGE])
    require(buf[APP:APP+len(body)] == body, 'payload comparison')
    for n in range(1, len(record)):
        buf[META:META+len(record)] = record[:n] + b'\xff'*(len(record)-n)
        require(selected(buf) is None, 'prefix published a game')
    # Each prefix above represents a separate hypothetical interruption.
    buf[META:META+len(record)] = record
    require(selected(buf) == row['build'].encode(), 'wrong committed build')
    require(buf[:META] == before[:META] and buf[END:] == before[END:], 'guard')
    print(row['id'], count, 'precommit boundaries,', len(record)-1, 'record prefixes')
    return buf


if __name__ == '__main__':
    _, first, installed, _ = fixtures()
    apps = {row['id']: row for row in json.loads((CAT/'catalog.json').read_text())}
    hunt = trial(first, apps['hunt'])
    require(hunt == installed,
            'model disagrees with emulator fixture')
    audio = trial(hunt, apps['audio'])
    require(trial(audio, apps['hunt']) == hunt, 'round trip')
    print('Model passed. Only descriptor and game sectors changed.')
