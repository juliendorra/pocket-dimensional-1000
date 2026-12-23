/* Exercise the user gesture and the bounded receiver in a RAM launch.
 * This is linked into the trial game, so it cannot survive a broken game image. */
#include "boot.h"
extern uint32_t pd_report(void);
static void usb_gate(void){
    struct apx_buttons_info keys;
    uint32_t start=apx_ticks(),since=start;
    int held=0;
    while(apx_ticks()-start<TICKS_PER_S){
        poll();
        apx_buttons_get_info(&keys);
        if(keys.state!=APX_BUTTON_SHUTTER)since=apx_ticks();
        if(apx_ticks()-since>=TICKS_PER_S/4){held=1;break;}
    }
    /* No persistent records in the RAM rehearsal. */
    if(pd_route(held,1,PD_CONFIRMED)!=PD_USB)return;
    printf("PD1000 USB rehearsal only\n");
    screen_clear();
    screen_line(0,"PD1000   USB TEST");
    screen_line(2,"RAM ONLY");
    screen_line(3,"NO FLASH WRITES");
    screen_line(6,"OPEN PD1000-USB");
    screen_line(7,"IN CHROME OR EDGE");
    screen_line(12,"POWER 3S TO EXIT");
    uint32_t previous=~0u;
    since=apx_ticks();
    for(;;){
        poll();
        apx_buttons_get_info(&keys);
        uint32_t report=pd_report();
        if(report!=previous){
            previous=report;
            screen_line(9,"%s",report==1?"RECEIVING":report==2?"CRC OK":report==3?"RETRY":"READY");
            screen_show();
        }
        if(keys.state!=APX_BUTTON_POWER||report==1)since=apx_ticks();
        else if(apx_ticks()-since>=3u*TICKS_PER_S)apx_power_off();
    }
}
