/* RAM rehearsal for a missing game. No storage, jump or installation path.
 * Driver initialization and screen helpers come from the pinned SDK and
 * printer5 display code. USB stays available if the LCD fails. */
extern uint32_t pd_report(void);
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();
    printf("PD1000 standalone receiver %s\n",APX_BUILD_ID);
    apx_buttons_init();
    apx_display_init();
    uint32_t end=apx_ticks()+3u*TICKS_PER_S;
    while(apx_display_status()!=APX_DISPLAY_READY &&
          apx_display_status()!=APX_DISPLAY_ERROR && !apx_deadline_expired(end))poll();
    int lcd=apx_display_status()==APX_DISPLAY_READY;
    if(lcd){
        apx_display_set_rotation(APX_DISPLAY_ROTATE_0);
        apx_display_set_te_sync(1);
        screen_clear();
        screen_line(0,"PD1000   USB RECOVERY");
        screen_line(2,"STANDALONE RAM TEST");
        screen_line(3,"NO GAME / NO INSTALL");
        screen_line(5,"%.16s",APX_BUILD_ID);
        screen_line(7,"OPEN PD1000-USB.HTML");
        screen_line(13,"POWER 3S TO EXIT");
    }
    uint32_t last=~0u,since=apx_ticks();
    for(;;){
        poll();
        uint32_t state=pd_report();
        if(lcd && state!=last){
            last=state;
            screen_line(10,"%s",state==1?"RECEIVING":state==2?"CRC OK":state==3?"RETRY":"READY");
            screen_show();
        }
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if(keys.state!=APX_BUTTON_POWER||pd_report()==1)since=apx_ticks();
        else if(apx_ticks()-since>=3u*TICKS_PER_S)apx_power_off();
    }
}
