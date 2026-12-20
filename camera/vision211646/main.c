/* RAM application, Vision Print Camera 211646. No storage or heater driver. */
#include <stdio.h>
#include <string.h>
#include <appotech/soc.h>
#include <appotech/usb.h>
#include <appotech/debug.h>
#include <appotech/buttons.h>
#include <appotech/display.h>
#include <appotech/power.h>
#include <appotech/uart.h>
#include "lcd.h"
#include "receipt.h"
#ifdef LIVE
#include <appotech/camera.h>
#include "sensor_stock.h"
/* The image links no audio DMA users. */
int apx_audio_buffer_busy(const void *p,size_t n){(void)p;(void)n;return 0;}
int apx_mic_buffer_busy(const void *p,size_t n){(void)p;(void)n;return 0;}
#endif
#define EXT __attribute__((section(".screen_buffer"),aligned(32)))
static uint16_t panel[320*240] EXT;
static uint8_t frame[320*240*3/2] EXT,scratch[320*240] EXT;
uint8_t paper[DOTS] EXT;
volatile unsigned paper_ready;

void pd_service(void){
    (void)apx_ticks();
    apx_debug_poll();apx_buttons_poll();apx_display_poll();apx_maintenance();
}
static int acquire(void){
#ifdef LIVE
    struct apx_camera_info cam;
    if(stk_printer_supply_high())return -1;
    if(apx_camera_scaled_start(frame,sizeof frame,320,240,320))return -1;
    do{
        pd_service();apx_camera_poll();apx_camera_get_info(&cam);
    }while(cam.state==APX_CAMERA_CAPTURING);
    return cam.state==APX_CAMERA_DONE?0:-1;
#else
    /* Only the emulator loads a Y8 fixture at the unused base of DDR. */
    memcpy(frame,(const void *)0x02000000u,320*240);
    return 0;
#endif
}
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();apx_buttons_init();apx_display_init();
    uint32_t end=apx_ticks()+3*32768;
    while(apx_display_status()!=APX_DISPLAY_READY){
        pd_service();
        if(apx_deadline_expired(end)){printf("LCD timeout\n");for(;;)pd_service();}
    }
    int fr=0,y=120,dirty=1,failed=0,armed=0,acquired=0;
    uint32_t prev=0,held=0,expiry=0;
    paper_ready=0;
    for(;;){
        pd_service();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        unsigned pressed=keys.state&~prev;
        prev=keys.state;
        if(!(prev&APX_BUTTON_POWER)){armed=1;held=apx_ticks();}
        else if(armed&&apx_ticks()-held>3*32768u){armed=0;apx_power_off();}
        if(pressed&APX_BUTTON_MODE){fr=!fr;dirty=1;}
        if(pressed&APX_BUTTON_UP){if(y>48)y-=16;dirty=1;}
        if(pressed&APX_BUTTON_DOWN){if(y<192)y+=16;dirty=1;}
        if(pressed&APX_BUTTON_EXIT){y=120;dirty=1;}
        if(paper_ready&&apx_deadline_expired(expiry)){
            paper_ready=0;
            memset(paper,0,sizeof paper);
        }
        if(acquired&&!failed&&(pressed&(APX_BUTTON_SHUTTER|APX_BUTTON_PRINT))){
            paper_ready=0;
            unsigned n=receipt(paper,scratch,frame,160,y,fr);
            memset(scratch,0,sizeof scratch);
            if(n){
                expiry=apx_ticks()+60u*32768u;
                paper_ready=1;
                printf("PD1000 receipt %u links, return %d\n",n,matched());
            }else printf("PD1000 no signal\n");
        }
        if(!dirty||apx_display_status()!=APX_DISPLAY_READY)continue;
        dirty=0;
        if(!failed&&acquire()){
            failed=1;
#ifdef LIVE
            apx_camera_shutdown();
#endif
        }
        if(failed){
            memset(panel,0,sizeof panel);
            label(panel,16,112,fr?"CAPTEUR INDISPONIBLE":"SENSOR UNAVAILABLE",0xffff);
        }else{
            acquired=1;
            unsigned code=scan(frame,320,160,y);
            lcd_draw(panel,frame,160,y,code,fr);
#ifdef LIVE
            dirty=1;
#else
            printf("PD1000 LCD %u%%\n",code&255);
#endif
        }
        if(apx_display_blit(0,0,320,240,panel,320))printf("LCD rejected\n");
    }
}
