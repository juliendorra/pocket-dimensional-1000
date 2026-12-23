"""Extract only panel and poll helpers from the pinned upstream main."""
from pathlib import Path
import re
def prepare(app):
    s=(app/'main.c').read_text()
    def part(a,b):return s[s.index(a):s.index(b,s.index(a))]
    main=(part('#include <stdarg.h>','#include "printer_stock.h"')+
          '#define TICKS_PER_S 32768u\n'+part('#define W 320u','static uint8_t frame[')+
          part('static uint8_t text_frame','#define PHOTO_BYTES')+
          part('static void poll(void)', 'static uint32_t ms_now').replace('    lamp_check();','').replace('static void poll','__attribute__((noinline)) static void poll')+
          part('static const uint8_t font[','/* The print buffer on the screen')+
          Path(__file__).with_name('standalone.c').read_text())
    (app/'main.c').write_text(main)
    mk=app/'Makefile'
    m=mk.read_text()
    m=re.sub('^APP_SRCS := .*$', 'APP_SRCS := main.c stubs.c',m,flags=re.M)
    m=m.replace(' $(BUILD)/app/stock_loops.o','').replace(' audio.c','').replace(' $(BUILD)/sdk/audio.o','')
    m=re.sub('^    .+font.inc gen_tables.py printer5.ld Makefile .+?; printf', '    $(APP_SRCS) font.inc printer5.ld Makefile; printf',m,flags=re.M)
    m=m.replace('printer_stock.h sensor_stock.h capture_stock.h photo.h font.inc $(BUILD)/stock_tables.inc','font.inc')
    mk.write_text(m)
