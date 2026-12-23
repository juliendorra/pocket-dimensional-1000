extern int pd_review(uint32_t *,char *);
extern int pd_commit(const uint32_t *);
extern uint32_t pd_report(void);
/* Zero is idle. Steps 1..31 represent 0..30 filled segments. Draw directly
 * into the unused footer row of the updater's existing luma plane. */
static void power_bar(unsigned gauge){
    if(!gauge)return;
    for(unsigned i=0;i<30;i++){
        for(unsigned y=0;y<12;y++){
            uint8_t *row=text_frame+(13*16+2+y)*PITCH+41+8*i;
            memset(row,255,6);
            if(i>=gauge-1 && y>0 && y<11)memset(row+1,16,4);
        }
    }
}

static int busy(unsigned state){
    return state==1 || state==2 || state==5;
}

int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();
    printf("PD1000 UPDATER %s\n",APX_BUILD_ID);
    apx_buttons_init();apx_display_init();
    uint32_t end=apx_ticks()+3u*TICKS_PER_S;
    while(apx_display_status()!=APX_DISPLAY_READY && !apx_deadline_expired(end))poll();
    int lcd=apx_display_status()==APX_DISPLAY_READY &&
            !apx_display_set_rotation(APX_DISPLAY_ROTATE_0) && !apx_display_set_te_sync(1);
    unsigned arm=0,last=~0u,state=0,gauge=0;
    uint32_t since=0;
    int released=0;
    uint32_t hash[2]={0};
    char id[17]={0};
    for(;;){
        poll();
        if(state<2 || state==3)state=pd_report();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        /* A hold must start on this screen. Never count transfer time,
         * or a POWER key still down from startup or a previous screen. */
        if(last!=state || busy(state))released=0;
        if(!busy(state) && !keys.state)released=1;
        unsigned next=0;
        if(released && keys.state==APX_BUTTON_POWER){
            uint32_t now=apx_ticks();
            if(!gauge)since=now;
            uint32_t elapsed=now-since;
            next=elapsed>=3u*TICKS_PER_S?31u:1u+elapsed*10u/TICKS_PER_S;
        }
        int redraw=last!=state || next!=gauge;
        gauge=next;
        if(!lcd || apx_display_status()!=APX_DISPLAY_READY){
            /* The review and write calls below require a working LCD.
             * If their prompt failed, neither call is running. Abort to
             * the stopped state so POWER still works without the panel. */
            lcd=0;
            if(state==2 || state==5)state=7;
            last=state;
            if(gauge==31)apx_power_off();
            continue;
        }
        if(redraw){
            last=state;
            screen_clear();
            screen_line(0,"PD1000  WEBUSB UPDATE");
            screen_line(1,"%.16s",APX_BUILD_ID);
            screen_line(4,"%s",state==0?"READY":state==1?"RECEIVING":
                state==2?"CHECKING":state==3?"RETRY":state==4?"REPLACE GAME":
                state==5?"WRITING  KEEP POWER ON":state==6?"VERIFIED  RESTART":"STOP  RESTART TO RETRY");
            if(state==4){
                screen_line(6,"BUILD %s",id);
                screen_line(8,"SHA %08lX%08lX",(unsigned long)hash[0],(unsigned long)hash[1]);
                if(!gauge){
                    screen_line(10,"CHECK BOTH ON MAC");
                    screen_line(11,"SHUTTER TO INSTALL");
                }
            }
            if(gauge){
                if(gauge==31)screen_line(12,"      RELEASE POWER");
                else{
                    screen_line(12,"     HOLD POWER  %u S",3u-(gauge-1)/10);
                    screen_line(14,"    RELEASE TO CANCEL");
                }
            }else if(!busy(state))screen_line(13,"POWER 3S TO EXIT");
            else if(state!=5)screen_line(13,"KEEP POWER ON");
            unsigned frames=apx_display_dma_transfers();
            screen_show(gauge);
            if(apx_display_status()!=APX_DISPLAY_READY ||
               apx_display_dma_transfers()==frames || apx_display_timeouts()){
                lcd=0;
                continue;
            }
            if(state==2){
                state=pd_review(hash,id)?4:7;
                if(state==4)printf("CONFIRM %s %08lX%08lX\n",id,(unsigned long)hash[0],(unsigned long)hash[1]);
                continue;
            }
            if(state==5){
                int ok=pd_commit(hash);
                printf("COMMIT %s\n",ok?"VERIFIED":"FAILED");
                state=ok?6:7;
                continue;
            }
        }
        /* Display DMA waits poll USB too. A transfer that started during
         * the final frame takes precedence over shutting down. */
        if((state==0 || state==3) && pd_report()!=state)continue;
        if(gauge==31){apx_power_off();continue;}
        apx_buttons_get_info(&keys);
        if(state==4){
            if(!keys.state && arm==0)arm=1;
            else if(keys.state==APX_BUTTON_SHUTTER && arm==1)arm=2;
            else if(!keys.state && arm==2){state=5;continue;}
            else if(keys.state && keys.state!=APX_BUTTON_SHUTTER)arm=0;
        }
    }
}
