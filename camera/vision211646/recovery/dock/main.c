extern uint32_t pd_report(void);
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();
    printf("PD1000 RAM DOCK %s\n",APX_BUILD_ID);
    apx_buttons_init();apx_display_init();
    uint32_t end=apx_ticks()+3u*TICKS_PER_S;
    while(apx_display_status()!=APX_DISPLAY_READY &&
          apx_display_status()!=APX_DISPLAY_ERROR && !apx_deadline_expired(end))poll();
    int lcd=apx_display_status()==APX_DISPLAY_READY;
    if(lcd){apx_display_set_rotation(APX_DISPLAY_ROTATE_0);apx_display_set_te_sync(1);}
    uint32_t last=~0u,since=apx_ticks();
    unsigned arm=0;
    for(;;){
        poll();
        uint32_t state=pd_report();
        if(lcd && state!=last){
            last=state;
            screen_clear();
            screen_line(0,"PD1000   WEBUSB");
            screen_line(1,"%.16s",APX_BUILD_ID);
            screen_line(4,"RAM ONLY");
            screen_line(6,"%s",state==1?"RECEIVING...":state==2?"HASH OK":state==3?"RETRY":"READY");
            if(state==2){
                screen_line(8,"%s",dock_name());
                screen_line(10,"SHUTTER TO START");
            }
            screen_line(13,"POWER 3S TO EXIT");
            screen_show();
        }
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if(lcd && state==2 && pd_report()==2){
            if(!keys.state && arm==0)arm=1;
            if(keys.state==APX_BUTTON_SHUTTER && arm==1)arm=2;
            if(!keys.state && arm==2)launch_game();
        }
        if(keys.state!=APX_BUTTON_POWER||pd_report()==1)since=apx_ticks();
        else if(apx_ticks()-since>=3u*TICKS_PER_S)apx_power_off();
    }
}
