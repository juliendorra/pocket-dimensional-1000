extern int pd_review(uint32_t *,char *);
extern int pd_commit(const uint32_t *);
extern uint32_t pd_report(void);
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();
    printf("PD1000 UPDATER %s\n",APX_BUILD_ID);
    apx_buttons_init();apx_display_init();
    uint32_t end=apx_ticks()+3u*TICKS_PER_S;
    while(apx_display_status()!=APX_DISPLAY_READY && !apx_deadline_expired(end))poll();
    int lcd=apx_display_status()==APX_DISPLAY_READY &&
            !apx_display_set_rotation(APX_DISPLAY_ROTATE_0) && !apx_display_set_te_sync(1);
    unsigned arm=0,last=~0u,since=apx_ticks(),state=0;
    uint32_t hash[2]={0};
    char id[17]={0};
    for(;;){
        poll();
        if(!lcd || apx_display_status()!=APX_DISPLAY_READY){
            struct apx_buttons_info k;
            apx_buttons_get_info(&k);
            if(k.state!=APX_BUTTON_POWER)since=apx_ticks();
            else if(apx_ticks()-since>=3u*TICKS_PER_S)apx_power_off();
            continue;
        }
        if(state<2)state=pd_report();
        if(state==3 && pd_report()!=3)state=pd_report();
        if(last!=state){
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
                screen_line(10,"CHECK BOTH ON MAC");
                screen_line(11,"SHUTTER TO INSTALL");
            }
            if(state!=5)screen_line(13,"POWER 3S TO EXIT");
            unsigned frames=apx_display_dma_transfers();
            screen_show();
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
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if(state==4){
            if(!keys.state && arm==0)arm=1;
            else if(keys.state==APX_BUTTON_SHUTTER && arm==1)arm=2;
            else if(!keys.state && arm==2){state=5;continue;}
            else if(keys.state && keys.state!=APX_BUTTON_SHUTTER)arm=0;
        }
        if(keys.state!=APX_BUTTON_POWER || state==1)since=apx_ticks();
        else if(apx_ticks()-since>=3u*TICKS_PER_S)apx_power_off();
    }
}
