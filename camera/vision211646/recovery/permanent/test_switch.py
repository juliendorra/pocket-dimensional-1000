"""Cold-boot a release game and model USB at its SDK receive/send boundary.

The Rust emulator has no browser host. Leave all game instructions unchanged,
including APXD framing, the SHA check, teardown and the final RAM copy.
"""
from pathlib import Path
import argparse
import struct
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from firmware import CAM, WORK, require
import bench


def instrument(src, symbols):
    hook = """
            if matches!(pc, RECV | SEND) {
                extern crate std;
                static DONE: core::sync::atomic::AtomicBool=core::sync::atomic::AtomicBool::new(false);
                use core::sync::atomic::Ordering::Relaxed;
                if pc==RECV && self.ddr[WINDOW]==1 && !DONE.swap(true,Relaxed) {
                    let bytes=std::fs::read("cmd").unwrap();
                    let pos=(r[3]-DDR_BASE) as usize;
                    assert!(bytes.len()<=r[4] as usize);
                    self.ddr[pos..pos+bytes.len()].copy_from_slice(&bytes);
                    if std::path::Path::new("damage").exists(){self.ddr[0x15600]^=1;}
                    reborrow!();
                    r[11]=bytes.len() as u32;pc=r[9];continue 'run;
                }
                if pc==SEND && self.ddr[WINDOW]==1 && DONE.load(Relaxed)
                    && !std::path::Path::new("ack").exists() {
                    let pos=(r[3]-DDR_BASE) as usize;
                    std::fs::write("ack",&self.ddr[pos..pos+r[4] as usize]).unwrap();
                    r[11]=if std::path::Path::new("failtx").exists(){0xffffffff}else{0};
                    pc=r[9];continue 'run;
                }
            }
    """
    hook = hook.replace('RECV', str(symbols['apx_usb_receive']))
    hook = hook.replace('SEND', str(symbols['apx_usb_send']))
    hook = hook.replace('WINDOW', str(symbols['pd_switch_open']-0x2000000))
    p = src/'cpu.rs'
    target = 'let o = pc.wrapping_sub(DDR_BASE);'
    require(p.read_text().count(target) == 1, 'emulator hook')
    p.write_text(p.read_text().replace(target, hook+target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vpc','prefix','rom','scene','package'):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument('--elf',type=Path,default=CAM/'out/sensor/printer5/build/pd1000.elf')
    args = parser.parse_args()
    nm = subprocess.check_output([args.prefix/'bin/or1k-appotech-elf-nm',args.elf],text=True)
    symbols = {row[2]:int(row[0],16) for line in nm.splitlines() if len(row:=line.split())==3}
    pkg = args.package.read_bytes()
    image = bytearray((WORK/'recovery.fixture').read_bytes())
    require(len(image)==0x200000 and 56<len(pkg)<=56+0x1f8000-0x27000, 'size')
    image[0x26000:0x26038] = pkg[:56]
    image[0x27000:0x27000+len(pkg)-56] = pkg[56:]
    work = CAM/'out/switch-test'
    bench.build(args.vpc,work,inspect=True,instrument=lambda src: instrument(src,symbols))
    (work/'test.bin').write_bytes(image)

    def test(mode):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/mode).touch()
            ident = pkg[28:44] if mode!='stale' else b'X'*16
            request = b'APXD\x01\x10\0\x01'+struct.pack('<5I',2,5,20,0,23456)+ident
            (d/'cmd').write_bytes(request)
            cmd = [work/'bench','stock','--sensors','--dvp','--adc1','668','--paper-sensor','present',
                   '--root',args.vpc,'--bootrom',args.rom,'--trace','--flash',work/'test.bin',
                   '--timer3','--te-ms','16.7','--scene',args.scene,'--seconds','8','--head-log','head',
                   '--shot',f'7.8:{work}/{mode}.png']
            log = subprocess.run(cmd,cwd=d,capture_output=True,check=True,timeout=180).stderr
            ack = (d/'ack').read_bytes()
            require(ack[:16]==request[:16] and b'EXCEPTION' not in log, mode)
            if mode in ('damage','stale'):
                require(ack[16:]==struct.pack('<II',0,1), mode)
            else:
                require(ack[16:]==struct.pack('<II',40,0)+b'PD1000-USB-RAM1\0'+
                        struct.pack('<6I',211646,1,23456,0,0xffffffff,5), mode)
            require((b'PD1000 UPDATER 51bd03acc6aec954' in log)==(mode=='warm'),mode)
            require(b'flash write attempt' not in log and not (d/'head').read_bytes(),mode)
            print('PASS',mode)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(test,('warm','damage','stale','failtx')))


if __name__=='__main__':
    main()
