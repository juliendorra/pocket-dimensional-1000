"""Reproduce the 211646 RAM build using the original printer5 C drivers."""
import argparse, shutil, subprocess
from pathlib import Path
from tarfile import open as taropen
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
OUT=HERE.parent/'out/landscape'
VPC='9dde1701fa7e144fde5254ec4388d080da4fa6c8'
SDK='a396dfd4a62efc006aa660777f4d748faaa67876'
USB='801a93b179978d8b2c8442c2482237bbf9710613'
def export(repo,commit,target,*paths):
    target.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(['git','-C',repo,'archive',commit,*paths],stdout=subprocess.PIPE) as p:
        with taropen(mode='r|',fileobj=p.stdout) as t:
            t.extractall(target,filter='data')
        if p.wait():raise RuntimeError('Missing upstream revision '+commit)
def read_only_spi(driver):
    # The second chip was observed on a physical 211646. Only the
    # read-only translation unit may accept this alternate ID.
    reader=(driver[:driver.index('static int ready(')]+
            driver[driver.index('void apx_spi_get_info'):driver.index('static uint32_t get32')])
    guard='info.jedec!=APX_SPI_JEDEC'
    if reader.count(guard)!=1 or any(x in reader for x in
            ('apx_spi_program','apx_spi_erase','write_enable','apx_spi_command')):
        raise RuntimeError('Unexpected SPI reader layout')
    return reader.replace(guard,guard+'&&info.jedec!=0x856015u')

def stage(root,mode):
    if mode in ('landscape','collection'):
        import sys
        sys.path.insert(0,str(PROJECT/'lib/printer-cam/tools'))
        import camera
        app=camera.stage(root,OUT,HERE.glob('*.h'),core=PROJECT/'core')
        if mode=='collection':
            mk=app/'Makefile'
            mk.write_text(mk.read_text().replace('adc.c audio.c','adc.c audio.c spi.c'))
            spi=OUT/'appotech-sdk/src/spi.c'
            driver=spi.read_text()
            spi.write_text(driver[:driver.index('int apx_spi_erase_sector')]+
                           driver[driver.index('void apx_spi_shutdown'):driver.index('static uint32_t get32')])
        return app
    # Retain the original diagnostic and independent recovery inputs.

    sdk=root/'appotech-sdk'
    export(root,VPC,OUT,'printer5','dumps/stock-flash.bin','rust-sdk/pd1000/pd1000.ld')
    export(sdk,SDK,OUT/'appotech-sdk','boards','src','include','tools','third_party/fatfs')
    export(sdk/'third_party/tinyusb',USB,OUT/'appotech-sdk/third_party/tinyusb','src')
    app=OUT/'printer5'
    # Apply only to the clean export. Never edit the user's upstream checkout.
    subprocess.run(['patch','-p1','-F0','-f','-i',str(HERE/'continuous.patch')],cwd=app,check=True)
    for f in [*(PROJECT/'core').glob('*.h'),PROJECT/'core/hunt.c',*HERE.glob('*.h')]:
        shutil.copyfile(f,app/f.name)
    # Retain the sensor startup, frame scheduling, capture and guarded boot
    # directly from printer5. Cut the demo menu and its photograph preview.
    s=(app/'main.c').read_text()
    boot=s[s.index('int main(void)'):s.index('    pst_snapshot(&ready);')]
    s=s[:s.index('    const uint32_t t0 = apx_ticks();\n    photo_make_print_buffer')]
    s+='    photo_ok = 1; state = FROZEN;\n}\n'
    s=s.replace('    apx_buttons_poll();','    uint32_t t = apx_ticks(); do { apx_buttons_poll(); } while (apx_ticks()-t<4);')
    s=s[:s.index('            char line[64];',s.index('static void preview_poll'))]+s[s.index('            pending = (int)done;'):]
    s=s.replace('static void preview_poll(void)', 'static int game_frame(const uint8_t *);\nstatic void preview_poll(void)')
    s=s.replace('!display_send(frame[pending])','!game_frame(frame[pending])')
    s=s.replace('PRINTER5: main','PD1000: main')
    s=s.replace('static unsigned photo_lo, photo_hi;','')
    s=s.replace('static void poll(void) {', '#include "lamp.h"\nstatic void poll(void) {\n    lamp_check();')
    # Preserve the SDK and printer budgets. Place image data in the same
    # reserved codec bank that the Rust port uses.
    s=s.replace('print_buffer[PST_DOTS * PHOTO_PRINT_W] __attribute__((section(".screen_buffer")','print_buffer[PST_DOTS * PST_PRINT_LINES_MAX] __attribute__((section(".jpeg_buffer")')
    boot=boot.replace('PRINTER5: main','PD1000: main').replace('print_buffer, PHOTO_PRINT_W, PHOTO_PRINT_H','print_buffer, (unsigned)SLIP_WIDTH, PHOTO_PRINT_H')
    boot=boot.replace('        sensor_start(0);','        game_init();\n        sensor_start(0);')
    (app/'main.c').write_text(s+'\n#include "game.h"\n'+boot+'    game_loop(!bad && !aborted);\n}\n')
    if mode in ('probe','diagnose'):
        boot=boot[boot.index('int main(void)'):boot.index('    pst_snapshot(&started);')]
        boot=boot.replace('    pst_snapshot(&found);','').replace('    apx_usb_init();','')
        s=s[:s.index('static void photo_show')].replace('    apx_debug_poll();','').replace('    lamp_check();','')
        (app/'main.c').write_text(s+'\n#include "'+mode+'.h"\n'+boot+'    probe();\n}\n')
    if mode not in ('landscape','standalone'):
        spi=OUT/'appotech-sdk/src/spi.c'
        driver=spi.read_text()
        # Omit the SDK erase and USB flash command handlers entirely.
        spi.write_text(driver[:driver.index('int apx_spi_erase_sector')]+
                       driver[driver.index('void apx_spi_shutdown'):driver.index('static uint32_t get32')])
        if mode=='diagnose':
            spi.write_text(read_only_spi(driver))
    ld=(OUT/'rust-sdk/pd1000/pd1000.ld').read_text()
    ld=ld.replace('*libvpc_pd1000.a:*','*hunt.o').replace('*usb_all.o(.bss', '*hunt.o(.bss .bss.* COMMON) *usb_all.o(.bss')
    (app/'printer5.ld').write_text(ld)
    m=(app/'Makefile').read_text().replace('printer5.','pd1000.').replace('pd1000.ld','printer5.ld')
    m=m.replace('adc.c boot_marks.c','adc.c audio.c boot_marks.c').replace('$(BUILD)/sdk/adc.o\n','$(BUILD)/sdk/adc.o $(BUILD)/sdk/audio.o\n')
    m=m.replace('photo.c stubs.c','photo.c stubs.c hunt.c').replace('stock_loops.S printer_stock.h','stock_loops.S $(sort $(wildcard *.h)) printer_stock.h')
    m+='\n$(BUILD)/app/main.o: EXTRA_FILE_CFLAGS := -Wno-unused-function -Wno-unused-variable\n'
    if mode not in ('landscape','standalone'):m=m.replace('adc.c audio.c','adc.c audio.c spi.c')
    (app/'Makefile').write_text(m)
    return app
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=PROJECT.parent/'vision-print-cam')
    p.add_argument('--prefix',type=Path)
    p.add_argument('--mode',choices=('landscape','probe','collection','diagnose'),default='landscape')
    args=p.parse_args()
    OUT=OUT.parent/args.mode
    flags=' -DPD_SAVE' if args.mode=='collection' else ''
    app=stage(args.root.resolve(),args.mode)
    prefix=args.prefix or args.root/'appotech-sdk/toolchain/install'
    subprocess.run(['make','-j4','PREFIX='+str(prefix.resolve()),'EXTRA_CFLAGS=-DPD_ZONE -DPD_COOPERATIVE'+flags],cwd=app,check=True)
