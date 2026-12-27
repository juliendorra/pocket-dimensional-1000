"""Build the RAM game or an explicit test, updater or first-install target."""
from pathlib import Path
import sys,subprocess,shutil
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'landscape'))
import build as game
print_check=sys.argv[3:]==["--print-check"]
sensor=print_check or sys.argv[3:]==["--sensor"]
link=sys.argv[3:]==['--audio-link']
audio=link or sys.argv[3:]==['--audio-clock']
dock=sys.argv[3:]==["--dock"]
first=sys.argv[3:]==["--first"]
permanent=sys.argv[3:]==["--permanent"]
solo=first or permanent or dock or audio or sys.argv[3:]==['--standalone']
if sys.argv[3:] and not (solo or sensor):raise ValueError('Unknown build mode')
game.OUT=here.parent/'out'/('standalone' if solo else 'rehearsal')
if sensor:game.OUT=here.parent/"out/sensor"
if print_check:game.OUT=here.parent/"out/print-check"
if dock:
    game.OUT=here.parent/'out/dock'
    subprocess.run([sys.executable,here/'dock/catalog.py'],check=True)
if permanent:game.OUT=here.parent/'out/updater'
if first:game.OUT=here.parent/"out/first"
if audio:game.OUT=here.parent/('out/audio-link' if link else 'out/audio48')
app=game.stage(Path(sys.argv[1]).resolve(),'standalone' if solo else 'landscape')
if sensor:
    import sensor_boot,release_game
    from permanent.sensor_boot import prepare_splash
    sensor_boot.prepare(app,'Hunt')
    prepare_splash(app)
if sensor and not print_check:
    # Only the installed Hunt build gets the two-sector discovery driver.
    from dock.build import edit
    shutil.copyfile(here/'permanent/discovery.h',app/'discovery.h')
    shutil.copyfile(here/'cold/resources.h',app/'resources.h')
    spi=app.parent/'appotech-sdk/src/spi.c'
    body=spi.read_text()
    body=body[:body.index('static uint32_t get32')]  # omit generic debug commands
    body=edit(body,'info.jedec!=APX_SPI_JEDEC','info.jedec!=0x856015u')
    for signature,guard in [
        ('int apx_spi_program(uint32_t address,const void *buffer,size_t length){',
         'address<0x1fa000u||address>=0x1fc000u||address%256||length!=256'),
        ('int apx_spi_erase_sector(uint32_t address){',
         'address!=0x1fa000u&&address!=0x1fb000u')]:
        body=edit(body,signature,signature+'\n if('+guard+')return APX_SPI_INVALID;')
    spi.write_text(body)
    mk=app/'Makefile'
    mk.write_text(edit(mk.read_text(),'SDK_C   := adc.c','SDK_C   := spi.c adc.c'))
    main=app/'main.c'
    main.write_text(edit(main.read_text(),'#include "game.h"',
                         '#define PD_PERMANENT_DISCOVERIES 1\n#include "game.h"'))
if solo:
    import standalone
    standalone.prepare(app)
    if audio:
        sys.path.insert(0,str(here.parent/'audio48'))
        import clock_probe
        clock_probe.prepare(app)
        if link:
            import acoustic
            acoustic.prepare(app)
elif not sensor:
    # The standalone selector owns SHUTTER on installed cameras. Keep the
    # actual receiver below for RC1 compatibility, without a second UI.
    for name in ['boot.h','gate.h']:
        shutil.copyfile(here/name,app/name)
    main=app/'main.c'
    m=main.read_text().replace('#include "game.h"', '#include "game.h"\n#include "gate.h"')
    m=m.replace('        bad = pst_check(&why);','        usb_gate();\n        bad = pst_check(&why);')
    assert m.count('usb_gate();')==1
    main.write_text(m)
if sensor:
    release_game.usb(app,'ticket.h',switch=not print_check)
    subprocess.run(['make','-j4','PREFIX='+str(Path(sys.argv[2]).resolve()),'EXTRA_CFLAGS=-DPD_ZONE -DPD_COOPERATIVE'+(' -DPD_PRINT_CHECK' if print_check else '')],cwd=app,check=True)
    if not print_check:
        release_game.package(app/'build/pd1000.manifest.json',game.OUT/'hunt.pd2')
    sys.exit()
sdk=app.parent/'appotech-sdk'
debug=sdk/'src/debug.c'
s=debug.read_text()
def replace(a,b):
    global s
    if s.count(a)!=1: raise RuntimeError(a)
    s=s.replace(a,b)
replace('void apx_debug_reset(void) { received', (here/'receiver.h').read_text()+'\nvoid apx_debug_reset(void) { pd_cancel();received')
# Keep launcher identification, logging and return to BLDR. No debug memory or peripheral access.
start=s.index('    else if(operation==APXD_STORAGE',s.index('static void dispatch('))
end=s.index('    put32(response+16,output)',start)
s=s[:start]+'''    else if(operation==16 && space==APXD_MEMORY && width==1){
        status=pd_receiver(address,request+24,length,response+24);
        output=status?0:PD_REPLY;
    }else status=APXD_UNSUPPORTED;
'''+s[end:]
a=s.index('expected=24+((')
b=s.index(';',a)
s=s[:a]+'expected=24+(request[5]==16?length:0)'+s[b:]
replace("static int protected_range(", "static int __attribute__((unused)) protected_range(")
replace("    apx_usb_poll();", """    apx_usb_poll();
    if(pd_report()==1 && apx_ticks()-request_start>5u*32768u){pd_cancel();report=3;}""")
if solo:
    # Expose only INFO and the bounded trial. No SDK action, log or return command.
    s=s[:s.index('} else if(operation==APXD_LOG)')]+'}'+s[s.index('else if(operation==16'):]
    s=s[:s.index('    if(pending_action &&')]+s[s.index('    if(!apx_usb_tx_idle())return;'):]
    replace('static void dispatch(void)', '__attribute__((noinline)) static void dispatch(void)')
if dock:
    from dock.build import prepare
    s=prepare(app,s)
if permanent:
    from permanent.prepare import prepare
    s=prepare(app,s)
if first:
    from permanent.prepare import first as prepare_first
    s=prepare_first(app,s)
debug.write_text(s)
subprocess.run(['make','-j4','PREFIX='+str(Path(sys.argv[2]).resolve()),'EXTRA_CFLAGS=-DPD_ZONE -DPD_COOPERATIVE'+(' -DPD_PRINT_CHECK' if print_check else '')],cwd=app,check=True)
