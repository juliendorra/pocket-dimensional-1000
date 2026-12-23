"""Reproduce the 211646 stock settings erase on public fixtures, entirely offline."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

REV = '6794f87633f2f5d293760a389e58fc9121cf2080'
FLASH = '10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c'
ROM = 'f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39'


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def fixture(path, digest):
    data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == digest, f'Unexpected public fixture {path}')
    return data


def build(repo, tmp):
    # Instrument a scratch copy to read the final in-memory flash, without changing SPI behavior.
    for crate in ('core', 'cli'):
        shutil.copytree(repo / 'emu-rs' / crate / 'src', tmp / crate)
    with (tmp / 'core/lib.rs').open('a') as f:
        f.write('\nimpl<H: Host> Emu<H> {pub fn flash_copy(&self)->&[u8]{self.flash.as_deref().unwrap()}}\n')
    cli = tmp / 'cli/main.rs'
    point = '        eprintln!("vpcemu-rs: interrupts by line'
    code = cli.read_text()
    check(code.count(point) == 1, 'Unexpected CLI, check the pinned revision')
    cli.write_text(code.replace(point, '        fs::write("after.bin",run.emu.flash_copy()).unwrap();\n' + point))
    rust = ['rustc', '--edition', '2021', '-O']
    subprocess.run(rust + ['--crate-name', 'vpc_core', '--crate-type', 'rlib',
                           'core/lib.rs', '-o', 'libvpc_core.rlib'], cwd=tmp, check=True)
    subprocess.run(rust + ['cli/main.rs', '--extern', 'vpc_core=libvpc_core.rlib',
                           '-o', 'vpc'], cwd=tmp, check=True)


def run(repo, tmp):
    stock = fixture(repo / 'dumps/stock-flash.bin', FLASH)
    rom = fixture(repo / 'dumps/bootrom.bin', ROM)
    (tmp / 'rom.bin').write_bytes(rom)
    check(stock[0x1f8200:0x1f9000] == b'\xff' * 3584, 'Expected a blank tail')
    marker = stock[:0x1f8200] + b'\xa5' + stock[0x1f8201:]
    build(repo, tmp)

    def simulate(image, *args):
        (tmp / 'input.bin').write_bytes(image)
        cmd = [str(tmp / 'vpc'), 'stock', '--root', '.', '--flash', 'input.bin', '--bootrom', 'rom.bin']
        result = subprocess.run(cmd + list(args), cwd=tmp, capture_output=True, text=True)
        return result.stderr, result.returncode

    def menu(image):
        log, rc = simulate(image, '--seconds', '3', '--shot', '2.8:menu.png', '--trace')
        match = re.search(r'\[trace\].*fb=\w+ ram=\w+ regs=\w+', log)
        check(rc == 0 and match and (tmp / 'after.bin').read_bytes() == image, log[-800:])
        return match.group(), (tmp / 'menu.png').read_bytes()

    check(menu(stock) == menu(marker), 'Menu or machine trace changed')
    print('Identical menu, RAM and register trace at 2.8 s with marker present')
    keys = ['DOWN'] * 3 + ['SHUTTER'] * 2 + ['DOWN', 'SHUTTER', 'BACK']
    events = [arg for t, key in enumerate(keys, 3) for arg in ('--key', f'{t}:{key}:0.23')]
    log, rc = simulate(marker, '--seconds', '12', *events)
    check(rc == 0 and 'sector 1f8000 erased' in log and log.count('SPI flash program: 256 bytes') == 2, log[-900:])
    after = (tmp / 'after.bin').read_bytes()
    changes = [(i, a, b) for i, (a, b) in enumerate(zip(marker, after)) if a != b]
    expected = [(0x1f8090, 0x16, 0x15), (0x1f81fc, 0xec, 0xeb), (0x1f8200, 0xa5, 0xff)]
    check(len(after) == len(stock) and changes == expected, f'Unexpected diff {changes[:5]}')
    for addr, old, new in changes:
        print(f'{addr:06X}  {old:02X} -> {new:02X}')
    for image in (b'\xff' * len(stock), bytes(4) + stock[4:]):
        log, _ = simulate(image, '--seconds', '1')
        check('pc=fffffff0' in log.lower(), log[-800:])
    print('Erased and invalid headers both reach the emulator stop sentinel. Real fallback unknown.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Pass the path to vision-print-cam at ' + REV)
    repo = Path(sys.argv[1]).resolve()
    check(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip() == REV,
          'Expected vision-print-cam at ' + REV)
    with tempfile.TemporaryDirectory() as work:
        run(repo, Path(work))
