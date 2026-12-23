"""Inject APXD frames at dispatch. Run the exact updater binary, including physical buttons and SDK SPI."""
from firmware import *
import bench, tempfile, subprocess, zlib, os
from check_extended import ROM, check
from extended import BANKS, CAPACITY
from concurrent.futures import ThreadPoolExecutor

def instrument(src):
    nm=subprocess.check_output([str(prefix/'bin/or1k-appotech-elf-nm'),BUILD/'pd1000.elf'],text=True)
    symbols={row.split()[2]:int(row.split()[0],16) for row in nm.splitlines() if len(row.split())==3}
    # Substitute one poll with dispatch of one already framed message. Both
    # functions take no arguments and return void. No changes to application code.
    hook="""
            if pc==POLL {
                extern crate std;
                static FRAMES: std::sync::OnceLock<std::vec::Vec<u8>>=std::sync::OnceLock::new();
                static INDEX: core::sync::atomic::AtomicUsize=core::sync::atomic::AtomicUsize::new(0);
                let bytes=FRAMES.get_or_init(|| std::fs::read("packets").unwrap_or_default());
                let off=INDEX.load(core::sync::atomic::Ordering::Relaxed);
                if off<bytes.len() {
                    let len=u32::from_le_bytes(bytes[off+16..off+20].try_into().unwrap()) as usize+24;
                    assert!(len<=4120);
                    self.ddr[REQUEST..REQUEST+len].copy_from_slice(&bytes[off..off+len]);
                    reborrow!();
                    INDEX.store(off+len,core::sync::atomic::Ordering::Relaxed);
                    pc=DISPATCH;
                    continue 'run;
                }
            }
    """.replace('POLL',str(symbols['apx_debug_poll'])).replace('REQUEST',str(symbols['request']-0x2000000)).replace('DISPATCH',str(symbols['dispatch']))
    p=src/'cpu.rs'
    p.write_text(p.read_text().replace('let o = pc.wrapping_sub(DDR_BASE);',hook+'let o = pc.wrapping_sub(DDR_BASE);'))
    require(hook in p.read_text(),'hook')
    p=src/'lib.rs'
    p.write_text(p.read_text().replace('pub(crate) flash: Option','pub flash: Option'))
    p=src.parent.parent/'cli/src/main.rs'
    p.write_text(p.read_text().replace('    e.lab_finish();','''    if let Some(b)=&e.flash { fs::write("after.bin",b).unwrap(); }
    e.lab_finish();'''))
    p=src/'soc.rs'
    p.write_text(p.read_text().replace('self.flash_mut()[a] &= out as u8;', '''extern crate std;
                    if a!=0x27001 || std::env::var_os("BAD_NOR").is_none(){
                        self.flash_mut()[a] &= out as u8;
                    }'''))

def packets(blob):
    w=lambda *n:struct.pack('<%dI'%len(n),*n)
    token=7321
    frames=[(1,w(token)),(2,w(token,211646,len(blob),zlib.crc32(blob)))]
    frames+=[(3,w(token,i)+blob[i:i+4088]) for i in range(0,len(blob),4088)]
    frames.append((4,w(token)))
    return b''.join(b'APXD\x01\x10\0\x01'+w(seq,cmd,len(p),0)+p for seq,(cmd,p) in enumerate(frames,1))

def run(name,start,blob=None,keys=(),seconds=7,fail=False,*,shots=(),partial=False):
    with tempfile.TemporaryDirectory(dir=work) as td:
        d=Path(td)
        (d/'source.bin').write_bytes(start)
        if blob:
            frames=packets(blob)
            # Omit the final 24-byte header and four-byte token to stay in RECEIVING.
            (d/'packets').write_bytes(frames[:-28] if partial else frames)
        cmd=[str(work/'bench'),'stock','--root',str(work),'--flash','source.bin',
             '--bootrom',str(rom),'--trace','--sensors','--dvp','--timer3','--scene',str(scene),
             '--te-ms','16.7','--adc1','812','--paper-sensor','present','--head-log','head',
             '--seconds',str(seconds)]
        for t,label in shots or [(seconds-.2,name)]:
            path=work/(label+'.png')
            path.unlink(missing_ok=True)
            cmd+=['--shot',str(t)+':'+str(path)]
        for k in keys:cmd+=['--key',k]
        env=dict(os.environ)
        if fail:env['BAD_NOR']='1'
        result=subprocess.run(cmd,cwd=d,capture_output=True,timeout=240,env=env)
        log=result.stderr.decode(errors='replace')
        (work/(name+'.log')).write_text(log)
        require(not result.returncode and 'EXCEPTION' not in log and 'SD command' not in log and
                'entry 02010418' in log and not (d/'head').read_bytes(),name+' boot')
        after=(d/'after.bin').read_bytes()
        require(start[:META]==after[:META] and start[SAVE:]==after[SAVE:],name+' protected bytes')
        print(name,[l.split('] ')[-1] for l in log.splitlines() if any(t in l for t in
              ('CONFIRM ','COMMIT ','first frame','PD1000 UPDATER','entry 0010385c'))],flush=True)
        return log,bytearray(after)

def installed(before,blob):
    out=before.copy()
    out[META:APP]=blob[:56].ljust(4096,b'\xff')
    n=(len(blob)-56+4095)//4096*4096
    out[APP:APP+n]=blob[56:].ljust(n,b'\xff')
    return out

root,prefix,rom,scene=[Path(p).resolve() for p in sys.argv[1:5]]
require(digest(rom.read_bytes())==ROM,'rom')
work=CAM/'out/update-bench'
work.mkdir(exist_ok=True)
bid,base=base_image()
require((WORK/'recovery.fixture').read_bytes()==base,'rebuild selector')
if '--cached' not in sys.argv:bench.build(root,work,inspect=True,instrument=instrument)
hunt=(WORK/'hunt.pd2').read_bytes()
audio=(WORK/'audio.pd2').read_bytes()
tap='0.8:SHUTTER:0.25'
confirm='5:SHUTTER:0.25'
def shutdown_tests():
    off='main power domain released'
    def frame(name):return (work/(name+'.png')).read_bytes()
    log,res=run('power-ready',base,keys=['5:POWER:1.55','8:POWER:3.85'],seconds=13,
                shots=[(4,'ready'),(6.4,'holding'),(7.3,'cancelled'),(11.45,'release')])
    require(res==base and log.count(off)==1 and frame('ready')==frame('cancelled')
            and len({frame(n) for n in ('ready','holding','release')})==3,'cancel and restart hold')
    # Dispatch injection skips the USB packet timestamp. The five-second
    # receive timeout therefore runs from SDK startup. Keep holding into RETRY.
    log,res=run('power-receive',base,hunt,['3.8:POWER:5.1'],9.6,partial=True,
                shots=[(3.65,'receiving'),(7.1,'busy'),(8.6,'retry-held'),(9.4,'retry-idle')])
    require(res==base and off not in log and 'CONFIRM ' not in log and
            frame('receiving')==frame('busy')!=frame('retry-held')==frame('retry-idle'),
            'no shutdown during transfer or carried POWER hold into retry')
    log,res=run('power-install',base,hunt,['4.4:POWER:1.5','7:SHUTTER:0.25','9:POWER:3.85'],14,
                shots=[(4.2,'review'),(5.6,'review-hold'),(6.6,'review-back'),
                       (7.7,'writing'),(8.8,'verified'),(10.6,'verified-hold'),(12.5,'verified-release')])
    require(res==installed(base,hunt) and log.count('COMMIT VERIFIED')==1 and
            log.count(off)==1 and log.index(off)>log.index('COMMIT VERIFIED') and
            frame('review')==frame('review-back')!=frame('review-hold') and
            len({frame(n) for n in ('verified','verified-hold','verified-release')})==3,
            'review cancellation, shutter approval and post-verify shutdown')
    print('Updater POWER tests passed',flush=True)

if '--power' in sys.argv:
    shutdown_tests()
    sys.exit(0)

log,after=run('install',base,hunt,[confirm],9)
require('COMMIT VERIFIED' in log and digest(hunt)[:16].upper() in log and after==installed(base,hunt),'install')

def cycle():
    log,res=run('boot-hunt',after,seconds=6)
    require(res==after and 'first frame' in log,'hunt')
    log,other=run('switch-audio',after,audio,[tap,confirm],7)
    require(other==installed(after,audio) and 'COMMIT VERIFIED' in log,'audio')
    log,res=run('boot-audio',other,seconds=5)
    require(res==other and 'UPDATER' not in log and 'entry 02180000' in log,'audio boot')
    log,restored=run('back-hunt',other,hunt,[tap,confirm],8)
    require(restored==after and 'COMMIT VERIFIED' in log,'round trip')

def negative():
    for name in ('bad-crc','wrong-board','no-receiver','too-large','cancel'):
        bad=bytearray(hunt)
        if name=='bad-crc':bad[-1]^=1
        if name=='wrong-board':bad[4]^=1
        if name=='too-large':struct.pack_into('<I',bad,48,0xffffffff)
        if name=='no-receiver':
            bad[bad.index(b'PD1000-USB-RAM1')]^=1
            struct.pack_into('<I',bad,24,zlib.crc32(bad[56:]))
        struct.pack_into('<I',bad,52,zlib.crc32(bad[:52]))
        log,res=run(name,base,bad,[] if name=='cancel' else [confirm],6)
        require(res==base and 'flash write attempt' not in log and
                ('CONFIRM ' in log)==(name=='cancel'),name)
    broken=after.copy()
    broken[DOCK+24]^=1
    for name,b,keys in [('back',after,['0.5:BACK:0.25']),('broken',broken,[tap])]:
        log,res=run(name,b,keys=keys,seconds=3)
        require(res==b and 'entry 0010385c' in log,name)

def fault():
    log,failed=run('readback-fault',after,hunt,[tap,confirm],8,True)
    require('COMMIT FAILED' in log and failed[META:APP]==b'\xff'*4096,'failure')
    log,res=run('return-to-updater',failed,seconds=4)
    require('PD1000 UPDATER '+bid in log and res==failed,'recovery')
    log,res=run('retry',failed,hunt,[confirm],8)
    require(res==after and 'COMMIT VERIFIED' in log,'retry')

def interrupted():
    log,torn=run('stop-mid-write',after,hunt,[tap,confirm],5.94)
    require(torn[META:APP]==b'\xff'*4096 and 'COMMIT VERIFIED' not in log and
            'SPI flash program' in log,'interruption')
    log,res=run('cold-after-stop',torn,seconds=4)
    require('PD1000 UPDATER '+bid in log and res==torn,'interrupted boot')

def large():
    title,parts=manifest(GAME)
    img=compose(base,title,parts,(bytes(range(251))*8000)[:CAPACITY-sum(map(len,parts))])
    data=img[META:META+56]+img[APP:SAVE]
    log,res=run('max',base,data,['15:SHUTTER:0.3'],34)
    require(res==img and digest(data)[:16].upper() in log and 'COMMIT VERIFIED' in log,'max slot')
    log,res=run('max-boot',img,seconds=7)
    require('first frame' in log and res==img,'max boot')

with ThreadPoolExecutor(3) as pool:
    for task in [pool.submit(fn) for fn in (large,cycle,fault,negative,interrupted)]:
        task.result()
check(work/'bench',rom,scene,work,base,'UPDATER '+bid)
print('All permanent update tests passed')
