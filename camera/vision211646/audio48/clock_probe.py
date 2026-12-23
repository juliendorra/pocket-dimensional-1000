"""Experimental rates only in the isolated 211646 RAM clock probe."""
from pathlib import Path

def edit(path, old, new):
    s=path.read_text()
    if s.count(old)!=1:
        raise RuntimeError(f'Unexpected {path} at {old}')
    path.write_text(s.replace(old,new))

def prepare(app):
    sdk=app.parent/'appotech-sdk'
    main=app/'main.c'
    before=main.read_text().split('/* RAM rehearsal for a missing game.')[0]
    main.write_text(before+Path(__file__).with_name('probe.c').read_text())
    edit(app/'Makefile','SDK_C   := adc.c ', 'SDK_C   := adc.c audio.c microphone.c ')
    edit(app/'Makefile','LTO_PLACED_OBJS := $(BUILD)/sdk/uart.o ', 'LTO_PLACED_OBJS := $(BUILD)/sdk/uart.o $(BUILD)/sdk/audio.o ')
    edit(app/'Makefile','CPU_MHZ  ?= 144','override CPU_MHZ := 144')
    # The 96 MHz combinations are each verified at 32 kHz. Testing these two
    # at 144 MHz requires no changes to PLL, shared divider or pin routing.
    edit(sdk/'src/audio.c',' if(rate==32000)return APX_AUDIO_SELECTOR_32000;', ''' if(rate==32000)return APX_AUDIO_SELECTOR_32000;
#if APX_CPU_MHZ != 144 || APX_AUDIO_SELECTOR_32000 != 2
#error unexpected audio clock
#endif
 if(rate==48000)return 0;''')
    edit(sdk/'src/microphone.c',' else if(rate==32000)control=APX_MIC_CONTROL_32000;', ''' else if(rate==32000)control=APX_MIC_CONTROL_32000;
#if APX_CPU_MHZ != 144 || APX_MIC_CONTROL_32000 != 0x000b4000u
#error unexpected microphone clock
#endif
 else if(rate==48000)control=0x00074000u;''')
    # Board capabilities, not active peripherals.
    edit(sdk/'tools/manifest.py',"'cameras':2 if args.board=='silvergear-3222882' else 1,'printer':args.board=='silvergear-3222882'",
         "'cameras':2,'printer':True")
