/* JT5295 RAM-only sample timing. No tone. No transfer of samples. */
#include <appotech/audio.h>
#include <appotech/microphone.h>
extern uint32_t pd_report(void);
enum { NS=16384, TRIALS=3 };
static int16_t pcm[NS] __attribute__((section(".jpeg_buffer"),aligned(32)));
static unsigned results[4][TRIALS],errors[4];
static int fr=1,done;
#define TR(a,b) (fr?(a):(b))
static void clear_pcm(void){
    memset(pcm,0,sizeof pcm);
    apx_dma_clean(pcm,sizeof pcm);
}
static unsigned measure(unsigned mic,unsigned rate,unsigned *err){
    unsigned ticks=0;
    clear_pcm();
    if(mic){
        memset(pcm,0x55,sizeof pcm);
        *err=apx_mic_capture_start(pcm,sizeof pcm,rate);
        if(!*err){
            struct apx_mic_info m;
            do{poll();apx_mic_poll();apx_mic_get_info(&m);}while(m.state==APX_MIC_CAPTURING);
            if(m.state!=APX_MIC_DONE)*err=10+m.error;
            else{
                /* Reject a stale flag or a transfer that stopped halfway. */
                unsigned changed=0;
                for(unsigned j=0;j<NS;j++)changed+=pcm[j]!=0x5555;
                if(changed<NS-64)*err=20;
                else ticks=m.ticks;
            }
        }
        apx_mic_stop();
        clear_pcm();
    }else{
        *err=apx_audio_play(pcm,sizeof pcm,rate);
        if(!*err){
            struct apx_audio_info a;
            do{poll();apx_audio_poll();apx_audio_get_info(&a);}
            while(a.state==APX_AUDIO_PLAYING||a.state==APX_AUDIO_DRAINING);
            if(a.state!=APX_AUDIO_DONE)*err=10+a.error;
            else ticks=a.ticks;
        }
        apx_audio_stop();
    }
    if(!*err && !ticks)*err=21;
    return ticks?(NS*TICKS_PER_S+ticks/2)/ticks:0;
}
static int pass(unsigned i){
    unsigned target=(i&1)?48000:32000;
    for(unsigned j=0;j<TRIALS;j++){
        unsigned hz=results[i][j];
        if(hz<target*98/100 || hz>target*102/100)return 0;
    }
    return !errors[i];
}
static void draw(int running){
    screen_clear();
    screen_line(0,"PD1000   AUDIO 32 / 48");
    screen_line(1,"%.16s",APX_BUILD_ID);
    if(!done && running<0){
        screen_line(4,TR("TEST DES HORLOGES","AUDIO CLOCK TEST"));
        screen_line(6,TR("MICRO ACTIF PENDANT TEST","MIC ON DURING TEST"));
        screen_line(7,TR("AUCUN SON CONSERVE","NO AUDIO SAVED"));
        screen_line(8,TR("HAUT PARLEUR MUET","SPEAKER MUTED"));
        screen_line(11,TR("DECLENCHEUR  DEMARRER","SHUTTER  START"));
    }else{
        screen_line(3,TR("CIBLE   MESURES EN HZ","TARGET  MEASURED HZ"));
        for(unsigned i=0;i<4;i++){
            const char *name=i<2?"DAC":"MIC";
            unsigned rate=(i&1)?48:32;
            unsigned *p=results[i];
            unsigned row=4+i;
            if(errors[i]==99)screen_line(row,"%s %u  -",name,rate);
            else if(errors[i])screen_line(row,"%s %u  ERR %u",name,rate,errors[i]);
            else if(p[0])screen_line(row,"%s %u %5u %5u %5u",name,rate,p[0],p[1],p[2]);
            else screen_line(row,"%s %u  %s",name,rate,running==(int)i?"...":"");
        }
        if(done){
            screen_line(9,"DAC 48  %s",pass(1)?"OK":TR("NON VALIDE","UNVERIFIED"));
            screen_line(10,"MIC 48  %s",pass(3)?"OK":TR("NON VALIDE","UNVERIFIED"));
            screen_line(11,TR("HORLOGES UNIQUEMENT","TIMING ONLY"));
        }else screen_line(10,TR("TEST EN COURS...","RUNNING TEST..."));
    }
    if(running<0)screen_line(13,"M  FR/EN    POWER 3S");
    screen_show();
}
static void run(void){
    struct apx_clock_info c;
    apx_clock_get_info(&c);
    int ok=!c.error&&c.requested_mhz==144&&c.pll1_coefficient==0x112a8800&&c.pll1_control==0x1123;
    int init=ok?(apx_audio_init()||apx_audio_mute(1)||apx_audio_volume(0)):1;
    for(unsigned i=0;i<4;i++){
        if(init){errors[i]=22;continue;}
        if((i&1)&&!pass(i-1)){errors[i]=99;continue;}
        draw((int)i);
        for(unsigned j=0;j<TRIALS;j++){
            results[i][j]=measure(i>=2,(i&1)?48000:32000,&errors[i]);
            if(errors[i])break;
        }
        printf("CLOCK %u %u %u %u err %u\n",i,results[i][0],results[i][1],results[i][2],errors[i]);
    }
    apx_mic_shutdown();apx_audio_shutdown();
    done=1;draw(-1);
}
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();apx_buttons_init();apx_display_init();
    uint32_t end=apx_ticks()+3u*TICKS_PER_S;
    while(apx_display_status()!=APX_DISPLAY_READY &&
          apx_display_status()!=APX_DISPLAY_ERROR && !apx_deadline_expired(end))poll();
    int lcd=apx_display_status()==APX_DISPLAY_READY;
    if(lcd){
        apx_display_set_rotation(APX_DISPLAY_ROTATE_0);apx_display_set_te_sync(1);
        draw(-1);
    }
    uint32_t since=apx_ticks();
    int released=0;
    for(;;){
        poll();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if(keys.state!=APX_BUTTON_POWER||pd_report()==1)since=apx_ticks();
        else if(apx_ticks()-since>=3u*TICKS_PER_S)apx_power_off();
        if(!keys.state)released=1;
        if(!released||!lcd||!keys.state||pd_report()==1)continue;
        released=0;
        if(keys.state==APX_BUTTON_MODE){fr=!fr;draw(-1);}
        if(keys.state==APX_BUTTON_SHUTTER&&!done){run();since=apx_ticks();}
    }
}
