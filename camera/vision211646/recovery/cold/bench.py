"""Offline stock SPI boot with printer5 sensor model and PC probes."""
from pathlib import Path
import subprocess,sys
import stage

def build(root,work,replay=False,inspect=False,instrument=None):
    stage.game.export(root,stage.game.VPC,work,'emu-rs/core/src','emu-rs/cli/src')
    src=work/'emu-rs/core/src'
    p=src/'soc.rs'
    s=p.read_text().replace('[0x5e, 0x40, 0x15]', '[0x85, 0x60, 0x15]')
    stage.require('[0x85, 0x60, 0x15]' in s,'JEDEC model')
    if inspect:
        s=s.replace('self.flash_command = out;', """self.flash_command = out;
            if matches!(out, 0x06|0x02|0x20|0xd8|0xc7|0x60) {
                crate::elog!(self,"flash write attempt {:02x}",out);
            }
            if out==3 && (0x02010418..0x02015e00).contains(&self.pc) {
                crate::elog!(self,"stage read");
            }""")
        stage.require('flash write attempt' in s,'inspect SPI')
    p.write_text(s)
    # Stock I2C intercepts the sensor commands before the DVP bench
    # sees them. Use the existing bench handler for this one register.
    p=src/'stock.rs'
    s=p.read_text().replace('0x90a0 => {','0x90a0 if self.lab.is_none() => {')
    stage.require('0x90a0 if self.lab.is_none()' in s,'I2C handler')
    p.write_text(s)
    p=src/'cpu.rs'
    s=p.read_text()
    i=s.index('let ins',s.index('pub fn run('))
    s=s[:i]+'''if matches!(pc,0x02000418|0x02010418|0x0010385c|0x02180000) {
                crate::elog!(self,"entry {:08x} stack {:08x}",pc,r[1]);
            }
            '''+s[i:]
    if inspect:
        s=s.replace('let insn: u32 = if o < DDR_SIZE', """if pc==0x02180000 {
                extern crate std;
                std::fs::write("entry.ddr", &self.ddr[..]).unwrap();
                reborrow!();
            }
            let insn: u32 = if o < DDR_SIZE""")
        stage.require('entry.ddr' in s,'inspect handoff')
    if replay:
        # The stock emulator lacks a USB host. Supply the replay dock's
        # input fixture once, after the cold selector finishes its handoff.
        s=s.replace('let insn: u32 = if o < DDR_SIZE','''if pc == 0x02180000 {
                extern crate std;
                static DONE: core::sync::atomic::AtomicBool=core::sync::atomic::AtomicBool::new(false);
                if !DONE.swap(true,core::sync::atomic::Ordering::Relaxed) {
                    let bytes=std::fs::read("browser.raw").unwrap();
                    assert!(bytes.len()<=1048584);
                    self.ddr[..bytes.len()].copy_from_slice(&bytes);
                    reborrow!();
                    crate::elog!(self,"browser fixture {} bytes",bytes.len());
                }
            }
            let insn: u32 = if o < DDR_SIZE''')
        stage.require('browser fixture' in s,'replay hook')
    p.write_text(s)
    if instrument:instrument(src)
    rust=['rustc','--edition','2021','-O']
    subprocess.run(rust+['--crate-name','vpc_core','--crate-type','rlib',str(src/'lib.rs'),'-o','libvpc_core.rlib'],cwd=work,check=True)
    subprocess.run(rust+['emu-rs/cli/src/main.rs','--extern','vpc_core=libvpc_core.rlib','-o','bench'],cwd=work,check=True)

if __name__=='__main__':
    build(Path(sys.argv[1]).resolve(),stage.CAM/'out/cold')
