"""Generate the experimental 856015-only WebUSB game updater from our limited receiver."""
from pathlib import Path
from dock.build import edit
import shutil
here=Path(__file__).resolve().parent

def prepare(app,s):
    src=app.parent/'appotech-sdk/src'
    spi=src/'spi.c'
    # No generic flash or debug command handlers. Only the game transaction.
    body=spi.read_text().split('static uint32_t get32')[0]
    spi.write_text(edit(body,'info.jedec!=APX_SPI_JEDEC','info.jedec!=0x856015u'))
    shutil.copyfile(here.parent/'cold/resources.h',src/'resources.h')
    sha=(here.parent/'dock/verify.h').read_text()
    sha=sha[sha.index('static uint32_t rotr32'):sha.index('    for(unsigned i=0;i<32;i++)if')]
    sha=edit(sha,'static int matches(const uint8_t *src,unsigned n,const uint8_t digest[32])',
             'static void package_hash(unsigned n,uint32_t *hash)')
    sha=edit(sha,'src[l]','*at(l)').replace('DOCK_FEED()', 'apx_maintenance()')
    (src/'fingerprint.h').write_text(sha+'    hash[0]=z[0];hash[1]=z[1];\n}\n')
    s=edit(s,'#define PD_MAX (1024u*1024u)','')
    s=edit(s,'__attribute__((noinline,used))', (here/'update.h').read_text()+'\n__attribute__((noinline,used))')
    s=edit(s,'capability[]="PD1000-USB-RAM1','capability[]="PD1000-USB-NOR2')
    s=edit(s,'#define PD_VERSION 1u','#define PD_VERSION 2u')
    s=edit(s,'if(n<4||n>4096)goto fail;','if(locked)return 1;\n    if(n<4||n>4096)goto fail;')
    s=edit(s,'checksum=pd_feed','move_chunk(cursor,(void *)(p+8),n-8,1);checksum=pd_feed')
    s=edit(s,'pd_cancel();report=2;', 'locked=1;staged=total;pd_cancel();report=2;')
    s=edit(s,'void apx_debug_reset(void) { pd_cancel();','void apx_debug_reset(void) { if(!locked)pd_cancel();')
    mk=app/'Makefile'
    mk.write_text(edit(mk.read_text(),'SDK_C   := adc.c','SDK_C   := spi.c adc.c').replace(
        '$(APP_SRCS) font.inc printer5.ld Makefile;', '$(APP_SRCS) $(SDK)/src/resources.h $(SDK)/src/fingerprint.h font.inc printer5.ld Makefile;'))
    main=app/'main.c'
    panel=main.read_text().split('/* RAM rehearsal')[0]
    panel=edit(panel,'static void screen_show(void) {',
               'static void power_bar(unsigned);\nstatic void screen_show(unsigned gauge) {')
    panel=edit(panel,'(void)display_send(text_frame);','power_bar(gauge);\n    (void)display_send(text_frame);')
    main.write_text(panel+(here/'main.c').read_text())
    return s

def first(app,s):
    import zlib
    from .firmware import base_image, WORK, SELECTOR, DOCK, BUILD, MANIFEST, manifest, require
    _,image=base_image()
    require(image==(WORK/'recovery.fixture').read_bytes(),'cold build changed')
    stock=(WORK/'dumps/stock-flash.bin').read_bytes()
    chunks=[(SELECTOR,(WORK/'printer5/cold.bin').read_bytes()),(DOCK,b''.join(manifest(MANIFEST)[1]))]
    def crc(data):
        return ','.join(str(zlib.crc32(data[i:i+4096]))+'u' for i in range(0,len(data),4096))
    with (app/'bundle.h').open('w') as f:
        f.write('#define ENTRY_CRC '+crc(image[0x2000:0x3000])+'\n')
        f.write('static const uint32_t stock_crc[]={'+crc(stock[:0x1f8000])+'};\n')
        f.write('static const uint32_t target_crc[]={'+crc(image[0x12000:0x26000])+'};\n')
        for i,(_,chunk) in enumerate(chunks):
            f.write(f'static const uint8_t bytes{i}[] __attribute__((section(".bundle")))={{')
            f.write(','.join(map(str,chunk))+'};\n')
        f.write('static const struct {unsigned start,len;const uint8_t *bytes;} patches[]={')
        for i,(start,chunk) in enumerate(chunks):
            f.write('{%d,%d,bytes%d},'%(start,len(chunk),i))
        f.write('};\n')
    src=app.parent/'appotech-sdk/src'
    spi=src/'spi.c'
    body=spi.read_text().split('static uint32_t get32')[0]
    spi.write_text(edit(body,'info.jedec!=APX_SPI_JEDEC','info.jedec!=0x856015u'))
    mk=app/'Makefile'
    mk.write_text(edit(mk.read_text(),'SDK_C   := adc.c','SDK_C   := spi.c adc.c').replace(
        '$(APP_SRCS) font.inc printer5.ld Makefile;', '$(APP_SRCS) bundle.h font.inc printer5.ld Makefile;'))
    ld=app/'printer5.ld'
    ld.write_text(edit(ld.read_text(),' .peripheral_code :',' .bundle : ALIGN(4) { *(.bundle) } > EXTRA_RAM\n .peripheral_code :'))
    main=app/'main.c'
    main.write_text(main.read_text().split('/* RAM rehearsal')[0]+(here/'first.c').read_text())
    # USB INFO only. No browser dispatch, raw SPI, or write instruction over USB.
    start=s.index('else if(operation==16')
    end=s.index('else status=APXD_UNSUPPORTED;',start)
    return s[:start]+s[end:]
