"""Apply to an exported 211646 printer5 tree only, before compilation."""
from pathlib import Path
from shutil import copyfile
from dock.build import edit

def prepare(app):
    for header in ('splash.h','splash_art.h'):
        copyfile(Path(__file__).with_name(header),app/header)
    # Keep the compressed art alongside the game tables in the large bank.
    linker=app/'printer5.ld'
    linker.write_text(edit(linker.read_text(),' .extra_bss (NOLOAD)',
        ' .splash : ALIGN(4) { *(.splash) } > EXTRA_RAM\n .extra_bss (NOLOAD)'))
    # The pinned SDK lights the empty panel after reset. In Hunt, light it
    # after the first completed DMA frame, including a startup error screen.
    display=app.parent/'appotech-sdk/src/display_st7789.c'
    source=edit(display.read_text(),'state=APX_DISPLAY_READY;apx_display_backlight(1);',
                'state=APX_DISPLAY_READY;')
    source=edit(source,'void apx_display_init(void) {',
                'static int unlit;\nvoid apx_display_init(void) {\n    unlit=1;')
    display.write_text(edit(source,'source=NULL;state=APX_DISPLAY_READY;\n                    last_transfer_ticks',
        'source=NULL;state=APX_DISPLAY_READY;\n                    if(unlit){unlit=0;apx_display_backlight(1);}\n                    last_transfer_ticks'))
    usb = app.parent/'appotech-sdk/src/tusb/usb_tusb.c'
    source = usb.read_text()
    assert source.count('"JT5295 SDK Debug"') == 2 and 'string[40]' in source
    usb.write_text(source.replace('"JT5295 SDK Debug"', '"PD1000 - Hunt"'))
    sensor = app/'sensor_stock.c'
    text = sensor.read_text()
    start = 'void stk_select(unsigned index) {'
    assert text.count(start) == 1
    sensor.write_text(text.replace(start, start + """
    /* 211646 factory cold start, PC 020276f0. Before the first probe
     * stock sets selector 0 = 0x30, then uses 0x2e only after ID 39.
     * Leave an already powered sensor alone, including on lens changes.
     * The caller has stopped capture and checked the print head supply. */
    const uint32_t rail = apx_spr_read(0x8868);
    if (!(rail & 0x20u)) {
        apx_spr_write(0x8868, (rail & ~0x3fu) | 0x30u);
        delay_ms(525);
    }"""))
    main = app/'main.c'
    text = edit(main.read_text(), '#include "game.h"', '#include "game.h"\n#include "splash.h"')
    text = edit(text,'        game_init();','        game_init();\n        hunt_splash();')
    a = text.index('    screen_line(0, "PRINTER5', text.index('static void fail('))
    b = text.index('    screen_line(10,', a)
    text = text[:a] + '''    screen_line(0, "BUILD %.16s", APX_BUILD_ID);
    screen_line(2, "SENSOR %u: NO PICTURE", sensor_index);
    screen_line(4, "%s", line1);
    screen_line(5, "%s", line2);
    screen_line(7, "RAIL %02X  CLK %04X", (unsigned)(apx_spr_read(0x8868) & 63u),
                (unsigned)(apx_spr_read(0x884c) & 0xffffu));
    screen_line(9, "SHUTTER: RETRY");
''' + text[b:]
    old = '        fail("NO SENSOR ANSWERS", any_timeout ? "(I2C TIMEOUTS)" : "(NO ID MATCH)");'
    assert text.count(old) == 1
    main.write_text(text.replace(old, '''        const struct stk_id_read *q = &reads[STK_PROFILES - 1];
        char report[32];
        snprintf(report, sizeof report, "42 W%u R%u D%u ID %02X/39",
                 (unsigned)q->address_w.result, (unsigned)q->address_r.result,
                 (unsigned)q->data.result, (unsigned)q->value);
        fail(any_timeout ? "I2C TIMEOUT" : "NO ID MATCH", report);'''))
