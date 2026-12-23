"""One-time installer on a throwaway in-memory copy of the public stock flash."""
from firmware import *
from check_extended import ROM
import bench, tempfile, subprocess, os
from concurrent.futures import ThreadPoolExecutor

def observe(src):
    p=src/'lib.rs'
    p.write_text(p.read_text().replace('pub(crate) flash: Option','pub flash: Option'))
    p=src.parent.parent/'cli/src/main.rs'
    p.write_text(p.read_text().replace('    e.lab_finish();','''    if let Some(b)=&e.flash { fs::write("after.bin",b).unwrap(); }
    e.lab_finish();'''))
    p=src/'soc.rs'
    s=p.read_text().replace('self.flash_mut()[a] &= out as u8;', '''extern crate std;
                    static ONCE: core::sync::atomic::AtomicBool=core::sync::atomic::AtomicBool::new(false);
                    if (a==0x12618 || a==0x2618) &&
                       std::env::var("DROP").unwrap_or_default()==std::format!("{:x}",a) &&
                       !ONCE.swap(true,core::sync::atomic::Ordering::Relaxed) {
                        crate::elog!(self,"omitted byte at {:06x}",a);
                    } else {self.flash_mut()[a] &= out as u8;}''')
    s=s.replace('0x9f => input = JEDEC[((n - 1) % 3) as usize] as u32,','''0x9f => {
                extern crate std;
                input=if std::env::var_os("WRONG_CHIP").is_some(){0x11}
                      else {JEDEC[((n-1)%3) as usize] as u32};
            },''')
    p.write_text(s)

root,rom=[Path(p).resolve() for p in sys.argv[1:]]
require(digest(rom.read_bytes())==ROM,'rom')
work=CAM/'out/first-bench'
work.mkdir(exist_ok=True)
bench.build(root,work,inspect=True,instrument=observe)
bid,base=base_image()
manifest=CAM/'out/first/printer5/build/pd1000.manifest.json'
stock=(WORK/'dumps/stock-flash.bin').read_bytes()

def trial(spec):
    name,expected=spec
    with tempfile.TemporaryDirectory(dir=work) as folder:
        d=Path(folder)
        initial=bytearray(stock)
        if name=='different':initial[0x12001]^=1
        initial[-17]^=0x5a # synthetic per-device tail, never load a private image
        (d/'source.bin').write_bytes(initial)
        env=dict(os.environ)
        if name=='different-id':env['WRONG_CHIP']='yes'
        if name=='rollback':env['DROP']='12618'
        if name=='partial':env['DROP']='2618'
        second='BACK' if name=='cancel' else 'SHUTTER'
        cmd=[str(work/'bench'),'run',str(manifest),'--root',str(root),'--bootrom',str(rom),
             '--flash','source.bin','--trace','--no-wad','--timer3','--te-ms','16.7','--seconds','9',
             '--key','4:PRINT:0.25','--key',f'5.5:{second}:0.25','--head-log','head',
             '--shot','8.6:'+str(work/(name+'.png'))]
        if name=='partial':
            cmd[cmd.index('--seconds')+1]='12'
            cmd+=['--key','7.5:BACK:3.5']
        res=subprocess.run(cmd,cwd=d,env=env,capture_output=True,timeout=140,check=True)
        s=res.stderr.decode(errors='replace')
        (work/(name+'.log')).write_text(s)
        require('FIRST '+expected in s and 'EXCEPTION' not in s and 'SD command' not in s and
                not (d/'head').read_bytes(),name)
        if name=='partial':require('entry 0010385c' in s,'live ROM recovery')
        after=(d/'after.bin').read_bytes()
        target=initial.copy()
        if name in ('complete','partial'):
            target[:META]=base[:META]
            if name=='partial':target[ENTRY]=initial[ENTRY]
        require(after==target,name+' bytes')
        if name in ('cancel','different','different-id'):
            require('flash write attempt' not in s,name+' touched flash')
        if name=='complete':
            log=subprocess.run([str(work/'bench'),'stock','--root',str(root),'--bootrom',str(rom),
                '--flash','after.bin','--trace','--timer3','--te-ms','16.7','--seconds','4'],
                cwd=d,capture_output=True,timeout=70,check=True).stderr.decode(errors='replace')
            require('PD1000 UPDATER '+bid in log and 'SD command' not in log,'first restart')
        print(name,expected,'passed',flush=True)

with ThreadPoolExecutor(3) as pool:
    list(pool.map(trial,[('complete','INSTALLED'),('cancel','CANCELLED'),
                        ('different','BLOCKED'),('different-id','BLOCKED'),
                        ('rollback','STOCK RESTORED'),('partial','ENTRY ERROR')]))
