/* Return to the resident 211646 RC1 updater. No host-supplied code or addresses.
 * The selector leaves both updater segments in the factory DDR copy, below
 * every application window. Reject other layouts, even on a matching board. */
#include <stdint.h>
#include <string.h>
#include <appotech/soc.h>
#include <appotech/clock.h>
#include <appotech/watchdog.h>
#include <appotech/exception.h>
#include <appotech/usb.h>
#define DOCK_FEED() apx_watchdog_feed()
#include "verify.h"

extern unsigned char apx_app_trampoline_start[], apx_app_trampoline_end[];
extern uint32_t apx_boot_context[6];
extern void apx_printer_shutdown(void), apx_camera_shutdown(void), apx_mic_shutdown(void),
    apx_audio_shutdown(void), apx_jpeg_shutdown(void), apx_uart_shutdown(void),
    apx_spi_shutdown(void), apx_battery_shutdown(void), apx_buttons_shutdown(void),
    apx_display_shutdown(void), apx_sd_shutdown(void);
enum { SOURCE=0x02000000+0x17800-0x2200, CODE=36028, DATA=21520,
       TABLE=0x0207e000, TRAMP=0x0207f000, ENTRY=0x02180000 };
static const uint8_t rc1[32]={
    140,98,63,77,48,216,12,33,6,60,243,252,31,45,99,52,
    139,111,233,17,147,250,128,148,181,19,126,85,144,218,183,208
};
static const uint32_t jobs[]={
    6, ENTRY,0x20000, 0x02200000,0x4000, 0x02210000,0x10000,
    0x02220000,0xc0000, 0x02080000,0x80000, 0x022e0000,0x120000,
    2, ENTRY,SOURCE,CODE, 0x02220000,SOURCE+CODE,DATA
};
int pd_switch_open, pd_switch_pending;
static unsigned tramp_size(void){
    return (uintptr_t)apx_app_trampoline_end-(uintptr_t)apx_app_trampoline_start;
}
int pd_request_switch(void){
    if(!pd_switch_open || pd_switch_pending || !tramp_size() || tramp_size()>4096)return 0;
    if(!matches((const uint8_t *)SOURCE,CODE+DATA,rc1))return 0;
    return pd_switch_pending=1;
}
int pd_switch_ack(void){
    if(!pd_switch_pending)return 0;
    uint32_t start=apx_ticks();
    while(!apx_usb_tx_idle() && apx_ticks()-start<32768u){
        apx_watchdog_feed();
        apx_usb_poll();
    }
    if(!apx_usb_tx_idle())pd_switch_pending=0;
    return pd_switch_pending;
}
/* As in SDK app_launch.c, run the final copy outside the current game,
 * including its stack. USB must detach before the updater enumerates. */
void pd_launch_updater(void){
    apx_delay_ms(100);
    apx_watchdog_stop();
    apx_exception_restore();
    apx_printer_shutdown(); apx_camera_shutdown(); apx_mic_shutdown(); apx_audio_shutdown();
    apx_jpeg_shutdown(); apx_uart_shutdown(); apx_spi_shutdown(); apx_battery_shutdown();
    apx_buttons_shutdown(); apx_display_shutdown(); apx_sd_shutdown();
    apx_spr_write(0xa004,apx_spr_read(0xa004)&~0x40u);
    apx_delay_ms(150);
    if(apx_clock_restore())apx_watchdog_reset();
    memcpy((void *)TABLE,jobs,sizeof jobs);
    memcpy((void *)TRAMP,apx_app_trampoline_start,tramp_size());
    apx_cache_flush_range((void *)TABLE,(void *)(TRAMP+4096));
    if(apx_spr_read(0x2000)&1){
        apx_spr_write(0x2000,apx_spr_read(0x2000)&~1u);
        apx_spr_write(0x2008,0);
        apx_spr_write(0x2000,apx_spr_read(0x2000)|1u);
    }
    ((void (*)(const void *,uint32_t,uint32_t))TRAMP)((void *)TABLE,apx_boot_context[0],ENTRY);
    for(;;){}
}
