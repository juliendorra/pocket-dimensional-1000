/* Vision Print Camera 211646. RAM only. Uses Jonathan Perret's preview
 * and printer4 drivers. No other board's camera or printer code is linked. */
#include <stdio.h>
#include <string.h>
#include <appotech/soc.h>
#include <appotech/usb.h>
#include <appotech/debug.h>
#include <appotech/buttons.h>
#include <appotech/display.h>
#include <appotech/power.h>
#include <appotech/uart.h>
#include "capture_stock.h"
#include "sensor_stock.h"
#include "printer_stock.h"
#include "strip.h"
#include "lcd.h"

_Static_assert(HEAD==PST_DOTS && LINES==PST_PRINT_LINES,"printer geometry");
#define EXT __attribute__((section(".screen_buffer"),aligned(32)))
enum { SECOND=32768, N=320*240, PITCH=256, PLANE=PITCH*320 };
static uint8_t frame[2][N*3/2] EXT,scene[N] EXT,work[N] EXT,panel[PLANE*3/2] EXT;
static uint16_t rgb[N] EXT;
static struct pst_job job EXT;
static unsigned lens,fr,have_frame,armed;
static uint32_t since;
static int row=120;
#define LANG(a,b) (fr?(a):(b))

void pd_service(void){
    (void)apx_ticks();apx_debug_poll();apx_display_poll();apx_buttons_poll();apx_maintenance();
}
static int idle(void){
    uint32_t until=apx_ticks()+SECOND;
    while(apx_display_status()==APX_DISPLAY_BUSY&&!apx_deadline_expired(until))pd_service();
    return apx_display_status()==APX_DISPLAY_READY;
}
/* Convert the shared 320x240 LCD to one contiguous, upright NV21 transfer.
 * Display order (y,319-x) and 256-byte pitch match upstream preview. */
static int show(void){
    if(!idle())return 0;
    for(int y=0;y<240;y+=2){
        for(int x=0;x<320;x+=2){
            int red=0,blue=0,lum=0;
            for(int j=0;j<2;j++)for(int i=0;i<2;i++){
                unsigned p=rgb[(y+j)*320+x+i];
                int r=(p>>11)*255/31,g=((p>>5)&63)*255/63,b=(p&31)*255/31;
                int v=(77*r+150*g+29*b+128)>>8;
                panel[(319-x-i)*PITCH+y+j]=v;
                red+=r;blue+=b;lum+=v;
            }
            int k=PLANE+(159-x/2)*PITCH+y;
            panel[k]=128+(red-lum)*182/1024;
            panel[k+1]=128+(blue-lum)*144/1024;
        }
        /* Button ADC conversions expire after 5 ms. */
        pd_service();
    }
    return !apx_display_blit_nv21(0,0,240,320,panel,panel+PLANE,PITCH);
}
static int message(const char *s){
    memset(rgb,0,sizeof rgb);
    label(rgb,(320-(int)strlen(s)*12)/2,112,s,0xffff);
    return show()&&idle();
}
static void prepare(unsigned i){
    apx_dma_clean(frame[i],sizeof frame[i]);apx_dma_invalidate(frame[i],sizeof frame[i]);
}
static void stop(void){
    cap_gate_on();cap_disable();cap_scaled_off();have_frame=0;
}
static int start(void){
    if(pst_supply_high()||pst_strobe_reads_high())return 0;
    stop();
    struct stk_phase first;
    struct stk_id_read id;
    stk_select(lens);stk_bus_setup(&first);
    if(first.result==STK_TIMEOUT)return 0;
    stk_id_read(&stk_profiles[3],&id);
    if(id.address_w.result!=STK_ACK||id.reg.result!=STK_ACK||id.address_r.result!=STK_ACK||
       id.data.result>STK_NACK||id.value!=0x39||id.stop1.result==STK_TIMEOUT||
       id.stop2.result==STK_TIMEOUT||pst_supply_high())return 0;
    unsigned status;
    if(stk_program_id39(&status)!=stk_id39_pairs()||status!=STK_ACK)return 0;
    stk_mclk_id39();stk_dvp_pins();cap_dvp_setup_id39();
    prepare(0);prepare(1);
    /* The parameter latch can remain set with capture off. */
    (void)cap_scaled_start(frame[0],frame[0]+N,320,240,320);
    if(stk_orientation_id39(lens)!=STK_ACK)return 0;
    apx_delay_ms(400);
    cap_enable();cap_disable();
    if(stk_effect_none_id39()!=STK_ACK)return 0;
    cap_enable();armed=0;since=apx_ticks();
    printf("PD1000 lens %u ready\n",lens);
    return 1;
}
static int preview(void){
    uint32_t status=cap_status();
    if(status&CAP_STATUS_ERRORS){
        cap_recover(status);cap_ack(status&CAP_STATUS_ERRORS);
        return apx_ticks()-since<SECOND;
    }
    if(!(status&CAP_STATUS_SCALED_DONE)||cap_armed())return apx_ticks()-since<SECOND;
    unsigned done=armed;
    cap_ack(status);armed^=1;
    cap_rearm(frame[armed],frame[armed]+N);
    since=apx_ticks();
    apx_dma_invalidate(frame[done],sizeof frame[done]);
    memcpy(scene,frame[done],N);
    prepare(done);
    unsigned code=scan(scene,320,160,row);
    lcd_draw(rgb,scene,160,row,code,fr);
    have_frame=1;
    return show();
}
static void erase(void){
    memset(pst_pattern,255,STRIP);memset(work,0,sizeof work);
}
static int print_scene(void){
    /* Both the sensor and display must have finished before the printer
     * borrows the sensor bus. Never show the developed buffer. */
    stop();
    if(!message(LANG("IMPRESSION","PRINTING")))return 0;
    if(!strip(pst_pattern,work,scene,row,fr)){erase();return 0;}
    struct pst_pattern_info check;
    pst_pattern_figures(&check);
    if(!check.ok||pst_supply_high()||pst_strobe_reads_high()||!idle()){erase();return 0;}
    struct apx_uart_info uart;
    uint32_t end=apx_ticks()+SECOND/4;
    do{
        apx_uart_poll();apx_uart_get_info(&uart);
    }while(uart.tx_queued&&!apx_deadline_expired(end));
    if(uart.tx_queued){erase();return 0;}
    pst_job(&job,1,PST_POST_FEED_LINES);
    erase();
    if(pst_supply_high()||pst_strobe_reads_high()||pst_phases_now()){
        pst_strobe_low();return 0;
    }
    printf("PD1000 %s lines %u feed %u strobes %u heat %u%%\n",pst_outcome_name[job.outcome],
           job.lines_printed,job.lines_fed,job.strobes,check.heated_percent);
    if(job.outcome==PST_DONE)return 1;
    if(job.outcome==PST_PAPER_OUT||job.outcome==PST_REFUSED_NO_PAPER)return 2;
    if(job.outcome==PST_REFUSED_HOT||job.outcome==PST_STOPPED_HOT)return 3;
    return 0;
}
int main(void){
    int unsafe=pst_supply_high();
    pst_strobe_low();
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();apx_buttons_init();apx_display_init();
    uint32_t end=apx_ticks()+3*SECOND;
    while(apx_display_status()!=APX_DISPLAY_READY&&!apx_deadline_expired(end))pd_service();
    if(apx_display_set_rotation(APX_DISPLAY_ROTATE_0)||apx_display_set_te_sync(1))
        for(;;)pd_service();
    const char *why;
    int running=!unsafe&&!pst_check(&why)&&start();
    if(!running)message("CHECK HARDWARE");
    uint32_t prev=0,held=0,power=0,cool=0,key=0;
    int released=0,power_ready=0,cooling=0;
    for(;;){
        pd_service();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        uint32_t now=apx_ticks(),state=keys.state,tap=state&~prev;
        prev=state;
        if(!state)released=1;
        if(!(state&APX_BUTTON_POWER)){power=now;power_ready=1;}
        else if(power_ready&&now-power>=3*SECOND){power_ready=0;apx_power_off();}
        if(!running)continue;
        if(pst_supply_high()||pst_strobe_reads_high()){
            pst_strobe_low();running=0;message("CHECK POWER");continue;
        }
        if(cooling&&now-cool>=5*SECOND)cooling=0;
        if(key){
            if(state!=key){key=0;continue;}
            if(now-held<SECOND)continue;
            key=0;
            int result=print_scene();
            cool=apx_ticks();cooling=1;released=0;
            if(result!=1){
                running=0;
                message(result==2?LANG("PLUS DE PAPIER","NO PAPER"):
                        result==3?LANG("TROP CHAUD","TOO HOT"):LANG("ERREUR IMPRESSION","PRINT ERROR"));
                continue;
            }
            running=message(LANG("TIRAGE TERMIN@","PRINT COMPLETE"))&&start();
        }else if(released&&tap&&(state==APX_BUTTON_PRINT||state==APX_BUTTON_SHUTTER)){
            released=0;
            if(!cooling&&have_frame&&(scan(scene,320,160,row)>>8)){
                key=state;held=now;
                box(rgb,0,0,320,30,0x44);
                label(rgb,10,8,LANG("MAINTENIR 1 S","HOLD 1 S TO PRINT"),0xffff);
                running=show();
            }else if(cooling)message(LANG("PATIENTEZ","COOLING"));
        }else if(tap&APX_BUTTON_EXIT){
            lens^=1;forget();
            running=message(lens?LANG("AUTOPORTRAIT","SELFIE"):LANG("OBJECTIF AVANT","FRONT LENS"))&&start();
        }else{
            if(tap&APX_BUTTON_MODE)fr^=1;
            if(tap&APX_BUTTON_UP&&row>48){row-=16;have_frame=0;}
            if(tap&APX_BUTTON_DOWN&&row<192){row+=16;have_frame=0;}
            running=preview();
        }
        if(!running){stop();message(LANG("ERREUR CAPTEUR","SENSOR ERROR"));}
    }
}
