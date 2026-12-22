#define PD_PROBE 1
#include "discoveries.h"
static void report(const char *msg,int offer){
    screen_clear();
    screen_line(0,"PD1000   SETTINGS TEST");
    screen_line(2,"211646    NOR  1F8000");
    screen_line(4,"%s",msg);
    if(offer){
        screen_line(6,"HOLD DOWN 3S TO WRITE");
        screen_line(7,"2 MARKS IN BLANK SPACE");
        screen_line(9,"PERMANENT UNTIL ERASE");
        screen_line(10,"NO ERASE IN THIS TEST");
        screen_line(12,"BACK TO CANCEL");
    }
    screen_line(14,"POWER 3S TO TURN OFF");
    screen_show();
    printf("PD PROBE %s\n",msg);
}
static int inspect(void){
    int ok=!apx_spi_init()&&stock_match()&&read_settings();
    apx_spi_shutdown();
    if(!ok){report("CHECK FAILED - BLOCKED",0);return 0;}
    if(markers()==3){report("BOTH MARKS PRESENT",0);return 0;}
    if(!blank(prior+512,3584)){report("PARTIAL OR USED - STOP",0);return 0;}
    report("READ OK - NO WRITE YET",1);
    return 1;
}
static void probe(void){
    if(apx_display_status()!=APX_DISPLAY_READY)for(;;)poll();
    int offer=inspect(),armed=0;
    unsigned previous=~0u,since=ms_now();
    for(;;){
        poll();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        unsigned now=ms_now(),key=keys.state;
        if(key!=previous){since=now;previous=key;}
        if(!key&&now-since>=400)armed=1;
        if(key==APX_BUTTON_POWER&&now-since>=POWER_OFF_MS)apx_power_off();
        if(!offer)continue;
        if(key==APX_BUTTON_EXIT){offer=0;report("CANCELLED - NO WRITE",0);}
        if(armed&&key==APX_BUTTON_DOWN&&now-since>=3000){
            offer=0;
            screen_clear();screen_line(6,"WRITING - KEEP POWER");screen_show();
            int ok=!apx_spi_init()&&stock_match()&&read_settings()&&blank(prior+512,3584)
                &&write_pair(0)&&markers()==3;
            apx_spi_shutdown();
            report(ok?"BOTH MARKS VERIFIED":"FAILED - STOP",0);
        }
    }
}
