"""Cold-boot a test image in vpcemu-rs, force rollover, then recapture."""
import argparse
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib

BASE = 0x1fa000
END = 0x1fc000


def page(bank, slot, bits):
    head = b'PDID' + bytes([1, bank, slot, 237])
    record = head + bits.to_bytes(30, 'little')
    record += struct.pack('<I', zlib.crc32(record))
    return record.ljust(248, b'\xff') + head


def capture(args, original, label, late_shutter=False):
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d)/'before.bin', Path(d)/'after.bin'
        src.write_bytes(original)
        scene = Path(d)/'texture.pgm'
        # High-frequency patch under the reticle, low-contrast surroundings.
        scene.write_bytes(b'P5\n640 480\n255\n' + bytes(
            (220 if (x//7+y//7)%2 else 32) if abs(x-320)<65 and abs(y-240)<65
            else 100+x//8 for y in range(480) for x in range(640)))
        cmd = [args.emu, 'stock', '--sensors', '--dvp', '--adc1', '668',
               '--paper-sensor', 'present', '--root', args.root, '--bootrom', args.rom,
               '--trace', '--flash', src, '--flash-id', '856015', '--flash-out', dst,
               '--timer3', '--te-ms', '16.7', '--scene', scene,
               '--key', '6.5:M:0.23', '--key', '8.3:SHUTTER:0.23', '--seconds', '12']
        if late_shutter:
            # This gesture used to trap the player in the RAM rehearsal.
            cmd.extend(['--key','3.2:SHUTTER:0.55'])
        log = subprocess.run(cmd, check=True, capture_output=True, timeout=160).stderr
        assert b'USB rehearsal' not in log and b'PD1000 UPDATER' not in log
        assert log.index(b'LCD control a800 = 00000033') < log.index(b'backlight ON') < log.index(b'first frame')
        outcome = re.search(rb'PD1000 family (\d+) (\w+)', log)
        assert outcome and outcome[2].decode() == label and b'EXCEPTION' not in log, log[-1200:]
        if label == 'KNOWN':
            assert not dst.exists() and b'flash program' not in log and b'flash erase' not in log
        after = dst.read_bytes() if dst.exists() else original
        assert after[:BASE] == original[:BASE] and after[END:] == original[END:]
        return int(outcome[1]), after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emu', 'root', 'rom', 'fixture', 'pd2'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    image = bytearray(args.fixture.read_bytes())
    pkg = args.pd2.read_bytes()
    assert len(image) == 0x200000 and image[BASE:END] == b'\xff' * 8192
    assert 56 < len(pkg) <= 56 + 0x1f8000 - 0x27000
    code = pkg[56:56+struct.unpack_from('<I', pkg, 16)[0]]
    assert b'PD1000-USB-RAM1\0' in code and b'USB TEST' not in pkg
    image[0x26000:0x26038] = pkg[:56]
    image[0x27000:0x27000+len(pkg)-56] = pkg[56:]
    did, first = capture(args, image, 'NEW')
    assert 1 <= did <= 237
    mask = 1 << (did-1)
    for bank in range(2):
        offset = BASE + bank*4096
        assert first[offset:offset+4096] == page(bank, 0, mask) + b'\xff'*3840
    # Fill both journals with 16 other discoveries. Require both sectors to
    # be recycled on the next find, with every prior bit carried forward.
    prior = [n for n in range(17) if n != did-1][:16]
    for bank in range(2):
        bits = 0
        for slot, n in enumerate(prior):
            bits |= 1 << n
            offset = BASE + bank*4096 + slot*256
            image[offset:offset+256] = page(bank, slot, bits)
    same, rolled = capture(args, image, 'NEW')
    assert same == did
    for bank in range(2):
        offset = BASE + bank*4096
        assert rolled[offset:offset+4096] == page(bank, 0, bits | mask) + b'\xff'*3840
    assert capture(args, rolled, 'KNOWN', late_shutter=True) == (did, rolled)
    print(f'PASS DID {did}, first capture, double rollover, cold repeat with no write')


if __name__ == '__main__':
    main()
