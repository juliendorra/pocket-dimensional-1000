/* One stock-size job. Print lines advance along the long axis. */
_Static_assert(PHOTO_PRINT_W==512 && PST_DOTS==384,"211646 paper");
static int tether,drift,pulse,planes;
static unsigned root64(uint64_t n){
    uint32_t v=0;
    for(uint32_t b=4096;b;b>>=1)if((uint64_t)(v+b)*(v+b)<=n)v+=b;
    return v;
}
static void measure(void){
    uint32_t e=0,s=0,q=0;
    for(int y=88;y<152;y++)for(int x=128;x<192;x++){
        const uint8_t *p=scene+y*320+x;
        int a=p[1]-p[-1],b=p[320]-p[-320];
        e+=(a<0?-a:a)+(b<0?-b:b)>=38;
        s+=*p;q+=(*p)*(*p);
    }
    tether=(root64(4000000ull*e/4096)+1)/2;
    drift=(240*s+255*2048)/(255*4096)-120;
    pulse=(root64(1600ull*((uint64_t)q*4096-(uint64_t)s*s)/(4096*4096))+1)/2;
}
enum { UNSAVED, FIRST, REPEAT };
static int discovery;
#ifdef PD_SAVE
#include "discoveries.h"
static int remember_family(unsigned id){
    int result=UNSAVED;
    display_idle();
    if(id&&id<=FAMILIES&&!apx_spi_init()&&stock_match()&&read_settings()&&markers()==3){
        int seen=found_id(id);
        if(write_pair(id))result=seen?REPEAT:FIRST;
    }
    apx_spi_shutdown();
    return result;
}
#endif
static const char *status_line(void){
    if(discovery==FIRST)return LANG("NOUVELLE","NEW");
    if(discovery==REPEAT)return LANG("CONNUE","KNOWN");
#ifdef PD_SAVE
    return LANG("NON SAUV@E","UNSAVED");
#else
    return "";
#endif
}
static const char *family_name(void){return codename(species(),fr);}
static const char *property(int i){
    static const char *const names[2][4]={{"TETHER","DRIFT","PULSE","UBIQUITY"},{"ANCRAGE","D@RIVE","POULS","UBIQUIT@"}};
    return names[fr][i];
}
static void reading(int i,char *s){
    if(i==3){snprintf(s,16,"%d",planes);return;}
    int n=i==0?tether:i==1?drift:pulse,v=n<0?-n:n;
    snprintf(s,16,"%s%d%c%d %s",n<0?"-":i==1&&n?"+":"",v/10,fr?',':'.',v%10,i==0?"%":i==1?"S":"HZ");
}
/* Extra punctuation is shared by the paper and the frozen analysis. */
static const uint8_t *letter(int c){
    static const uint8_t plus[5]={8,8,62,8,8},comma[5]={0,64,48,0,0};
    return c=='+'?plus:c==','?comma:glyphs[(c=='@'?'E':c)-32];
}
static void ink(int paper,int x,int y,int w,int h,int color){
    if(!paper){box(rgb,x,y,w,h,color);return;}
    for(int j=y;j<y+h;j++)for(int i=x;i<x+w;i++)
        if((unsigned)i<512&&(unsigned)j<384)print_buffer[j*512+i]=0;
}
static void write_line(int paper,int x,int y,const char *s,int color){
    for(;*s;s++,x+=12){
        if(*s=='['){ink(paper,x+4,y+14,4,2,color);ink(paper,x+2,y+16,4,2,color);}
        if(*s=='@'){ink(paper,x+4,y-2,4,1,color);ink(paper,x+6,y-3,4,1,color);}
        const uint8_t *g=letter(*s=='['?'C':*s);
        for(int i=0;i<5;i++)for(int j=0;j<7;j++)if(g[i]&(1<<j))ink(paper,x+2*i,y+2*j,2,2,color);
    }
}
static void species_id(char *s){snprintf(s,16,"ID %d",species());}
/* Reuse the last profiles measured before developing the exposure. Each
 * row uses its own live gain and marks the target's samples in green. */
static void analysis_axis(int v,int y){
    const unsigned *bins=v?rows:cols;
    int n=v?52:100;
    label(rgb,12,y-7,v?"Y":"X",0xffff);
    for(int i=0;i<n;i++){
        int x=i*280/n,w=(i+1)*280/n-x-1,h=1+10*bins[i]/top[v];
        box(rgb,30+x,y-h,w,h*2,inside(v,i)?0xbfe9:0x5fff);
    }
}
static void analysis(void){
    box(rgb,0,0,320,240,0x44);
    char s[16];snprintf(s,sizeof s,"ID%d",species());
    label(rgb,8,8,s,0x5fff);
    const char *name=family_name();
    label(rgb,166-6*(int)strlen(name),8,name,0xbfe9);
    snprintf(s,sizeof s,"%u%%",strength);
    label(rgb,314-12*(int)strlen(s),8,s,0xbfe9);
    box(rgb,10,26,300,2,0x126b);
    int end[4]={44*tether/1000,44*(drift+120)/240,44*pulse/2550,44*planes/32};
    for(int i=0;i<4;i++){
        int y=35+31*i,start=i==1?22:0;
        label(rgb,12,y,property(i),0xffff);reading(i,s);
        write_line(0,310-12*(int)strlen(s),y,s,0x5fff);
        for(int j=0;j<44;j++)box(rgb,8+j*7,y+18,5,4,((j>=start)!=(j>=end[i]))?0x5fff:0x126b);
        if(i==1)box(rgb,160,y+16,2,8,0xffff);
    }
    analysis_axis(0,167);analysis_axis(1,194);
    const char *status=status_line();
    int fresh=discovery==FIRST;
    if(fresh)box(rgb,8,211,12*strlen(status)+10,24,0xbfe9);
    label(rgb,14,216,status,fresh?0x44:0x5fff);
    /* PRINT is the bottom button immediately to the right of the LCD. */
    const char *action=LANG("IMPRIMER","PRINT");
    label(rgb,278-12*(int)strlen(action),216,action,0xbfe9);
    box(rgb,284,221,26,5,0xbfe9);
    for(int i=0;i<10;i++)box(rgb,299+i,213+i,6,21-2*i,0xbfe9);
    present();display_idle();
}
#include "slip_layout.h"
static uint32_t checksum(const uint8_t *p,unsigned n){
    uint32_t v=2166136261u;
    while(n--)v=(v^*p++)*16777619u;
    return v;
}
/* Stock NV21 has one V,U pair per 2 x 2 luma samples. Read four
 * chroma pairs per tile before encounter modifies any luminance. */
static uint8_t vu_grid[40*30*2] BANK;
static void sample_colors(void){
    const uint8_t *vu=photo_frame+640*480;
    for(int y=0;y<30;y++)for(int x=0;x<40;x++){
        const uint8_t *p=vu+(y*8+2)*640+16*x+4;
        for(int i=0;i<2;i++){
            int sum=p[i]+p[i+6]+p[i+1920]+p[i+1926]-512;
            vu_grid[(y*40+x)*2+i]=128+sum/4;
        }
    }
}
static void capture_game(void){
    measure();play(SHUTTER_SOUND);
    take_photo();
    lamp_off();
    if(!photo_ok){reset_lock();return;}
    dots=1;dot_time=apx_ticks();processing();
    sample_colors();
    unsigned links=encounter_color(photo_frame,band,vu_grid);
    if(!links){
        for(int y=0;y<480;y++)for(int x=0;x<640;x++)photo_frame[y*640+x]=scene[(y/2)*320+x/2];
        links=encounter_color(photo_frame,band,vu_grid);
    }
    dots=0;
    if(!links){notice(LANG("AUCUN SIGNAL","NO SIGNAL"));wait_ms(750);reset_lock();live_resume();return;}
    planes=1+links;
#ifdef PD_SAVE
    discovery=remember_family(species());
#endif
    printf("PD1000 family %d %s\n",species(),status_line());
    printf("PD1000 form %d links %u digest %08lx\n",morphology(),links,(unsigned long)checksum(photo_frame,640*480));
    analysis();
}
#ifdef PD_PRINT_CHECK
#include "print_check.h"
#endif
static void print_game(int ok){
    if(!ok){notice(LANG("IMPRIMANTE INDISPONIBLE","PRINTER NOT READY"));wait_ms(1500);return;}
    notice(LANG("IMPRESSION...","PRINTING..."));
    ticket();
#ifdef PD_PRINT_CHECK
    mark_tail();
#endif
    // The full raster already has the stride the print loop expects.
    _Static_assert(SLIP_WIDTH<=PST_PRINT_LINES_MAX && !(SLIP_WIDTH%2),"unsupported receipt");
    pst_buffer_figures(print_buffer,SLIP_WIDTH,&photo_info);
    if(!photo_info.ok){notice(LANG("IMPRESSION REFUS@E","PRINT REFUSED"));wait_ms(1500);return;}
    if(sound_ready)apx_audio_stop();
    display_idle();capture_stop();flush_uart();
    struct apx_uart_info uart;apx_uart_get_info(&uart);
    if(uart.tx_queued||apx_display_status()!=APX_DISPLAY_READY||pst_supply_high()||pst_strobe_reads_high()||pst_phases_now()){
        pst_strobe_low();notice(LANG("IMPRESSION REFUS@E","PRINT REFUSED"));wait_ms(1500);return;
    }
    pst_job(&last,print_buffer,SLIP_WIDTH,PST_POST_FEED_LINES);
    if(pst_supply_high()||pst_strobe_reads_high()||pst_phases_now()){
        pst_strobe_low();state=ABORTED;notice(LANG("ERREUR MAT@RIELLE","CHECK HARDWARE"));return;
    }
    printf("PD1000 print %s lines %u feed %u strobes %u heat %u%%\n",pst_outcome_name[last.outcome],
        last.lines_printed,last.lines_fed,last.strobes,photo_info.heated_percent);
    printf("PD1000 continuous ticks %lu supply %lu therm %u paper %u cap_ms %u\n",
        (unsigned long)(last.t_print_end-last.t_print_start),(unsigned long)(last.t_off-last.t_on),
        last.therm_line_reads,last.paper_halflines_checked,PST_PRINT_CAP_MS(SLIP_WIDTH));
#ifdef PD_PRINT_CHECK
    report_open=1;
    print_report();
#else
    notice(last.outcome==PST_DONE?LANG("TIRAGE TERMIN@","PRINT COMPLETE"):
           last.outcome==PST_REFUSED_NO_PAPER||last.outcome==PST_PAPER_OUT?LANG("PAS DE PAPIER","NO PAPER"):
           last.outcome==PST_REFUSED_HOT||last.outcome==PST_STOPPED_HOT?LANG("TROP CHAUD","TOO HOT"):
           LANG("IMPRESSION ARR@T@E","PRINT STOPPED"));
    wait_ms(1500);
#endif
}
static void game_loop(int ok){
    uint32_t previous=0,since=0,offered=0;
    int released=0,held=0;
    for(;;){
        poll();
        if(state==RUNNING)preview_poll();
        if(state!=RUNNING)lamp_off();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        uint32_t key=keys.state,now=ms_now();
        uint32_t press=key&~previous,up=previous&~key;
        if(press){since=now;held=0;}
        previous=key;
        if(!key)released=1;
        if(shutdown_hold(key,now,0x44,0xbfe9,0x5fff)){lamp_off();apx_power_off();}
        if(key==APX_BUTTON_POWER)continue;
        if(power_step){
            power_step=0;
#ifdef PD_PRINT_CHECK
            if(report_open){print_report();continue;}
#endif
            if(state==FROZEN)analysis();
            else if(state==RUNNING)reset_lock();
            else if(state==FAILED)screen_show();
            else notice(LANG("ERREUR MAT@RIELLE","CHECK HARDWARE"));
        }
        if(state==ABORTED)continue;
#ifdef PD_PRINT_CHECK
        if(report_open){
            if(released&&press==APX_BUTTON_EXIT){
                report_open=0;released=0;held=1;live_resume();
            }
            continue;
        }
#endif
        if(key==APX_BUTTON_MODE&&!held&&now-since>=HOLD_MS){
            held=1;sound_on^=1;
            if(sound_ready&&!sound_on)apx_audio_stop();
            if(state==RUNNING){notice(sound_on?LANG("SON ACTIV@","SOUND ON"):LANG("SON COUP@","SOUND OFF"));wait_ms(450);reset_lock();}
        }
        if((up&APX_BUTTON_MODE)&&!held){
            fr^=1;if(state==FROZEN)analysis();
        }
        if(state==FROZEN){
            int expire=now-offered>=60000;
            int accept=released&&!expire&&(press==APX_BUTTON_PRINT||press==APX_BUTTON_SHUTTER);
            if(!expire&&!accept&&!(press&APX_BUTTON_EXIT))continue;
            if(accept)print_game(ok);
            memset(print_buffer,255,sizeof print_buffer);memset(photo_frame,0,sizeof photo_frame);memset(vu_grid,0,sizeof vu_grid);
            reset_lock();released=0;
#ifdef PD_PRINT_CHECK
            if(report_open)continue;
#endif
            if(state!=ABORTED)live_resume();
        }else if(state==RUNNING&&released&&press==APX_BUTTON_UP){
            lamp_toggle();reset_lock();released=0;
        }else if(state==RUNNING&&released&&(press==APX_BUTTON_SHUTTER||press==APX_BUTTON_PRINT)){
            released=0;
            if(band&&now-last_frame<=350){capture_game();offered=ms_now();}
        }else if(state==RUNNING&&key==APX_BUTTON_EXIT&&!held&&now-since>=HOLD_MS){
            held=1;lamp_off();reset_lock();capture_stop();sensor_start(sensor_index^1);
        }else if(state==FAILED&&press==APX_BUTTON_SHUTTER){reset_lock();sensor_start(sensor_index);}
    }
}
