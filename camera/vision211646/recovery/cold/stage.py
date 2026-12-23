"""Build an offline 211646 SPI candidate for vpcemu-rs. No hardware I/O."""
import hashlib, json, shutil, struct, subprocess, sys, zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
CAM=HERE.parents[1]
sys.path.insert(0,str(CAM/'landscape'))
import build as game
def require(ok,why):
    if not ok: raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()

def compile_stage(root,prefix,ram=False,web=None,work=None,dock_at=None):
    require(not (web and ram),"select one boot path")
    game.OUT=CAM/'out'/('stage-ram' if ram else 'cold')
    if web:
        import webusb
        game.OUT=work or webusb.WORK
    app=game.stage(root,'landscape')
    src=app.parent/'appotech-sdk/src'
    for f in [HERE/'cold.ld',HERE/'cold.c',HERE.parent/'boot.h']:
        shutil.copyfile(f,app/f.name)
    if web:
        webusb.prepare(app,web,dock_at or webusb.DOCK)
        spi = src/'spi.c'
        spi.write_text(game.read_only_spi(spi.read_text()))
        for name in ('extended.h', 'resources.h'):
            shutil.copyfile(HERE/name, app/name)
    # Enter the SPI path with BLDR's register state. No RAM-only startup stub.
    p=src/'startup.S'
    s=p.read_text()
    if ram:
        # Keep the loader-provided stack and put the probe entirely inside
        # the same two DDR windows used by the RAM game's segments.
        ld=app/'cold.ld'
        ld.write_text(ld.read_text().replace('ENTRY(apx_spi_entry)','ENTRY(_start)')
            .replace('0x02010418, LENGTH = 0xc9e8','0x02180000, LENGTH = 0x10000')
            .replace('0x02001000, LENGTH = 0xf000','0x02190000, LENGTH = 0x10000')
            .replace('ASSERT(apx_spi_entry','ASSERT(_start'))
        code=app/'cold.c'
        c=code.read_text().split('/* Stock 0204a9dc')[0]
        c=c[:c.index('static const uint32_t jobs')]+c[c.index('static uint32_t crc32'):]
        c=c.replace('MAP(0x1f000u)','((const uint8_t *)0x02221000u)').replace('MAP(0x20000u)','((const uint8_t *)0x02222000u)')
        code.write_text(c+(HERE/'rehearsal.c').read_text())
    else:
        p.write_text(s[:s.index('_start:')]+'_start:\n'+s[s.index('    .type apx_spi_entry'):])
    p=src/'spi_boot.c'
    s=p.read_text().replace('apx_ticks()+8192;', 'apx_ticks()+2u*32768u;')
    require('2u*32768u;' in s,'recovery window')
    if ram:
        require(s.count('apx_bootrom();')==1,'recovery branch')
        # Only the second RAM test gets the long window. The cold stage is unchanged.
        s=s.replace('apx_ticks()+2u*32768u;', '''apx_ticks()+
            ((*(volatile uint32_t *)0x02220010u==0x32504154u)?20u:2u)*32768u;''')
        s='extern _Noreturn void pd_stage_exit(unsigned);\n'+s.replace('apx_bootrom();','''
    uint32_t release=apx_ticks()+5u*32768u;
    while(!apx_deadline_expired(release)){
        apx_buttons_poll();apx_maintenance();
        apx_buttons_get_info(&buttons);
        if(!buttons.state){apx_buttons_shutdown();pd_stage_exit(1);}
    }
    apx_buttons_shutdown();pd_stage_exit(4);''')
    if web:s=webusb.buttons(s)
    p.write_text(s)
    p=app/'Makefile'
    s=p.read_text()
    s=s[:s.index('SDK_C   :=')]+'''SDK_C := adc.c boot_marks.c buttons.c clock.c exception.c gpio.c power.c runtime.c trace.c watchdog.c spi_boot.c
SDK_S := clock_pair.S hwmuldiv.S startup.S app_launch_tramp.S
'''+s[s.index('SDK_OBJS :='):]
    s=s[:s.index('$(BUILD)/tusb/%.o:')]+'''
cold.elf: $(SDK_OBJS) cold.c boot.h cold.ld
\t$(CC) $(SDK_LTO_CFLAGS) -I. -nostartfiles -Tcold.ld -Wl,-u,stdout,-u,sbrk,--gc-sections,--build-id=none,-Map,cold.map -o $@ cold.c $(SDK_OBJS)
\t$(CROSS)objcopy -O binary $@ cold.bin
\t$(OBJDUMP) -d $@ > cold.dis
\t$(SIZE) $@
'''
    if web:
        s=s.replace('watchdog.c spi_boot.c', 'watchdog.c spi_boot.c spi.c')
    p.write_text(s)
    subprocess.run(['make','-j4','cold.elf','PREFIX='+str(prefix)],cwd=app,check=True)
    subprocess.run([sys.executable,str(src.parent/'tools/check_clock_elf.py'),'cold.elf','--output','cold-clock.json'],cwd=app,check=True)
    return (app/'cold.bin').read_bytes()

def image(stock,stage,meta=0x1f000):
    require(meta%4096==0 and 0x1f000<=meta<0x7d000,'descriptor bounds')
    capacity=0x7e000-meta-4096
    require(digest(stock)=='10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c','public emulator fixture only')
    out=bytearray(stock)
    require(struct.unpack_from('<III',stock,32)==(0x2000000,17,994),'unexpected boot layout')
    require(struct.unpack_from('<II',stock,0x2618)==(0xd7e14ffc,0xd7e117f8),'unexpected entry')
    require(0<len(stage)<=0xc9e8,'stage bounds')
    # Replace the first application instruction with a PC-relative branch to the stage.
    # This is an offline image transformation, not a sector write recipe.
    struct.pack_into('<I',out,0x2618,0x4000)
    out[0x12618:0x12618+len(stage)]=stage
    folder=CAM/'out/rehearsal/printer5/build'
    m=json.loads((folder/'pd1000.manifest.json').read_text())
    require(m['board']=='vision-211646' and m['entry']==0x2180000 and m['clock_policy']=='sdk-pll1-144','board')
    require(m['reservations']==[[0x2180000,0x20000],[0x2200000,0x4000],[0x2210000,0x10000],
        [0x2220000,0xc0000],[0x2080000,0x80000],[0x22e0000,0x120000]],'windows')
    require([a['address'] for a in m['segments']]==[0x2180000,0x2220000],'segments')
    data=[]
    for seg in m['segments']:
        b=(folder/seg['file']).read_bytes()
        require(len(b)==seg['bytes'] and digest(b)==seg['sha256'],'segment')
        data.append(b)
    body=b''.join(data)
    require(0<len(data[0])<=0x20000 and data[1] and len(body)<=capacity and b'PD1000-USB-RAM1\0' in body,'size or USB')
    # Simulate a confirmed descriptor only in the public emulator fixture.
    h=struct.pack('<7I16s',0x31434450,211646,1,3,*map(len,data),zlib.crc32(body),m['build_id'].encode())
    out[meta:0x7e000]=(h+struct.pack('<I',zlib.crc32(h))).ljust(4096,b'\xff')+body.ljust(capacity,b'\xff')
    require(out[:0x2200]==stock[:0x2200] and out[0x7e000:]==stock[0x7e000:],'preserved ranges')
    return out

if __name__=='__main__':
    root,prefix=map(lambda s:Path(s).resolve(),sys.argv[1:3])
    stage=compile_stage(root,prefix)
    out=image((root/'dumps/stock-flash.bin').read_bytes(),stage)
    (game.OUT/'EMU-ONLY.bin').write_bytes(out)
    print('Emulator fixture',digest(out))
