/* AppoTech SDK application. Requires a verified 320x240 camera/printer BSP.
 * The current public SDK has only one compatible API reference (Silvergear).
 * Its electrical configuration MUST NOT be used for the Vision 3222538. */
#include <appotech/soc.h>
#include <appotech/usb.h>
#include <appotech/display.h>
#include <appotech/buttons.h>
#include <appotech/camera.h>
#include <appotech/camera_files.h>
#include <appotech/printer.h>
#include <appotech/battery.h>
#include <appotech/power.h>
#include <stdio.h>
#include <string.h>
#include "font.h"
#include "printer_image.h"
#include "hunt.c" /* SDK compiles one translation unit per example. */
#if !APX_HAS_PRINTER || APX_DISPLAY_WIDTH != 320 || APX_DISPLAY_HEIGHT != 240
#error This SDK board lacks a compatible camera/display/printer profile
#endif

static unsigned signal,locked,english,error;
static uint32_t last_frame,started;
static enum { LIVE, SNAP, PRINTING, RECOVER } state;

/* Enable only on a board whose amplifier, shared clocks and reset output
 * have been validated together. The public SDK also writes 0x886c/0x8874. */
#if defined(PHASME_AUDIO) && PHASME_AUDIO
#include <appotech/audio.h>
#include "sound.h"
static int16_t speaker[SOUND_SAMPLES] __attribute__((section(".large_buffer"),aligned(32)));
static unsigned speaker_ok;
static void play_cue(unsigned cue){
    if(!speaker_ok)return;
    if(apx_audio_buffer_busy(speaker,sizeof speaker)){
        if(cue==PULSE)return;
        apx_audio_stop();
        if(apx_audio_buffer_busy(speaker,sizeof speaker))return;
    }
    unsigned n=render_sound(speaker,cue,signal&255);
    if(apx_audio_play(speaker,n*sizeof *speaker,SOUND_RATE))speaker_ok=0;
}
static void audio_tick(void){
    static uint32_t last,interval;
    static unsigned seen;
    apx_audio_poll();
    if(state!=LIVE||error){seen=0;return;}
    uint32_t elapsed=apx_ticks()-last;
    unsigned level=signal&255;
    if(signal>>8&&!seen&&elapsed>=13108){
        play_cue(CONTACT);last=apx_ticks();interval=34406;
    }else if(level>3&&elapsed>=interval){
        play_cue(PULSE);last=apx_ticks();interval=(1750-12*level)*32768u/1000;
    }
    seen=signal>>8;
}
#endif

/* NV21 display conversion. Cache the YUV equivalents of the blue ramp. */
static void false_color(uint8_t *y,uint8_t *vu,unsigned pitch){
    static uint8_t yy[256],u[256],v[256];
    if(!yy[0])for(unsigned i=0;i<256;i++){
        unsigned rgb=palette(i);
        int r=rgb>>16,g=(rgb>>8)&255,b=rgb&255;
        yy[i]=16+(66*r+129*g+25*b+128)/256;
        u[i]=128+(-38*r-74*g+112*b)/256;
        v[i]=128+(112*r-94*g-18*b)/256;
    }
    for(unsigned j=0;j<240;j+=2){
        for(unsigned i=0;i<320;i+=2){
            uint8_t *q=y+j*pitch+i;
            int k=(q[0]+q[1]+q[pitch]+q[pitch+1])/4;
            vu[j/2*pitch+i]=v[k];vu[j/2*pitch+i+1]=u[k];
            q[0]=yy[q[0]];q[1]=yy[q[1]];
            q[pitch]=yy[q[pitch]];q[pitch+1]=yy[q[pitch+1]];
        }
    }
}

/* Integer-only panel and printer path. The small SDK font has no accents,
 * decimal separators or sign glyphs, so encode direction with words. */
static unsigned nearest_root(unsigned value){
    unsigned lo=0,hi=256;
    while(lo+1<hi){
        unsigned mid=(lo+hi)/2;
        if(mid*mid<=value)lo=mid;
        else hi=mid;
    }
    return value-lo*lo>lo?hi:lo;
}

static void caption(uint8_t *p,unsigned row,const char *line){
    for(unsigned k=0;line[k]&&k<51;k++){
        const uint8_t *pattern=font[glyph(line[k])];
        for(unsigned j=0;j<14;j++)for(unsigned i=0;i<10;i++)
            if(pattern[i/2]&(1<<(j/2)))p[(row+j)*640+12+k*12+i]=12;
    }
}
static void print_frame(uint8_t *p){
    unsigned edges=0,total=0;
    for(unsigned j=88;j<152;j++)for(unsigned i=128;i<192;i++){
        uint8_t *q=p+2*j*640+2*i;
        total+=*q;
        edges+=magnitude(q[2]-q[-2])+magnitude(q[1280]-q[-1280])>=38;
    }
    int mean=(int)((total+2048)/4096);
    unsigned variance=0;
    for(unsigned j=88;j<152;j++)for(unsigned i=128;i<192;i++){
        int d=p[2*j*640+2*i]-mean;
        variance+=(unsigned)(d*d);
    }
    unsigned anchor_score=nearest_root((10000*edges+2048)/4096);
    unsigned pulse=nearest_root((variance+512)/1024);
    int delta=(int)total*24-12*255*4096;
    unsigned seconds=(unsigned)(magnitude(delta)+255*2048)/(255*4096);
    const char *era=!seconds?"SYNC":delta<0?(english?"PAST":"PASSE"):"FUTUR";
    if(english&&seconds&&delta>0)era="FUTURE";
    unsigned planes=1+expose(p,2,160,120,locked);
    char line[52];
    memset(p+434*640,245,46*640);
    snprintf(line,sizeof line,english?"EARTH TETHER %u OF 100   DRIFT %u S %s":
             "ANCRAGE %u SUR 100   DERIVE %u S %s",anchor_score,seconds,era);
    caption(p,439,line);
    snprintf(line,sizeof line,english?"TACHYON PULSE %u HZ   UBIQUITY %u %s":
             "POULS TACHYONIQUE %u HZ   UBIQUITE %u %s",pulse,planes,
             english?(planes==1?"PLANE":"PLANES"):(planes==1?"PLAN":"PLANS"));
    caption(p,460,line);
}

static void label(uint8_t *y,unsigned pitch,const char *s){
    memset(y,16,14*pitch);
    for(unsigned x=5;*s&&x<315;s++,x+=6){
        const uint8_t *pattern=font[glyph(*s)];
        for(int j=0;j<7;j++)for(int i=0;i<5;i++)
            if(pattern[i]&(1<<j))y[(j+3)*pitch+x+i]=235;
    }
}
void apx_camera_preview_overlay(uint8_t *y,uint8_t *vu,unsigned pitch){
    char line[52];
    memset(vu,128,7*pitch);
    if(state!=LIVE){label(y,pitch,english?"PRINTING":"TIRAGE EN COURS");return;}
    signal=scan(y,pitch,160,120);
    false_color(y,vu,pitch);
    memset(vu,128,7*pitch);
    last_frame=apx_ticks();
    if(error)snprintf(line,sizeof line,english?"ERROR %u   BACK TO RESUME":"ERREUR %u   BACK POUR REPRENDRE",error);
    else snprintf(line,sizeof line,english?"%s  DIMENSIONAL RESONANCE %u":"%s  RESONANCE DIMENSIONNELLE %u",
        signal>>8?(english?"PRESENCE DETECTED":"PRESENCE DETECTEE"):(english?"SCANNING":"RECHERCHE"),signal&255);
    label(y,pitch,line);
    for(unsigned j=0;j<10;j++)for(int a=-1;a<=1;a+=2)for(int b=-1;b<=1;b+=2){
        y[(120+b*32)*pitch+160+a*(32-j)]=235;
        y[(120+b*(32-j))*pitch+160+a*32]=235;
    }
    memset(y+231*pitch+10,16,300);
    memset(y+231*pitch+10,235,3*(signal&255));
}

static int resume_camera(void){
    state=LIVE;signal=0;
    return apx_camera_files_init();
}
static void shutter(void){
    if(error||state!=LIVE||!(signal>>8)||apx_ticks()-last_frame>16384)return;
    uint8_t out[1];size_t size=0;
    locked=signal>>8;
    if(apx_camera_command(6,NULL,0,out,&size)){state=RECOVER;error=10;return;}
    state=SNAP;started=apx_ticks();
#if defined(PHASME_AUDIO) && PHASME_AUDIO
    play_cue(SHUTTER_SOUND);
#endif
}
static void process_photo(void){
    const uint8_t *frame;size_t bytes;
    if(apx_ticks()-started>3u*32768){state=RECOVER;error=11;return;}
    if(apx_camera_files_raw_frame(&frame,&bytes)||apx_display_status()!=APX_DISPLAY_READY)return;
    if(apx_camera_files_suspend())return;
    if(bytes<640*480){state=RECOVER;error=12;return;}
    /* Pinned SDK: frame is writable static RAM in camera_files.c. With DMA
       stopped we borrow it exclusively until the job ends. No camera poll,
       redraw or USB debug commands while this buffer contains a being. */
    print_frame((uint8_t *)frame);
    error=apx_printer_submit_photo_luma(frame,bytes,640,480,640,384,512);
    state=error?RECOVER:PRINTING;
}
int main(void){
    apx_usb_init();
    if(apx_power_domain_enable()||apx_battery_init())return 1;
    apx_buttons_init();apx_display_init();
    if(resume_camera())return 2;
#if defined(PHASME_AUDIO) && PHASME_AUDIO
    speaker_ok=!apx_audio_init()&&!apx_audio_volume(30);
#endif
    unsigned shutdown=0;
    for(;;){
        apx_maintenance();apx_usb_poll();apx_buttons_poll();apx_battery_poll();
        apx_display_poll();apx_printer_poll();
        if(state==LIVE||state==SNAP)apx_camera_files_poll();
#if defined(PHASME_AUDIO) && PHASME_AUDIO
        audio_tick();
#endif
        struct apx_button_event ev;
        while(apx_buttons_next(&ev)){
            if(state==LIVE&&(ev.pressed&APX_BUTTON_MODE))english^=1;
            if(ev.pressed&APX_BUTTON_POWER)shutdown=1;
            if(shutdown||(ev.pressed&APX_BUTTON_EXIT)){
                if(state==PRINTING)apx_printer_cancel();
                else if(state==SNAP)state=RECOVER;
                error=0;
            }else if(ev.pressed&(APX_BUTTON_SHUTTER|APX_BUTTON_PRINT))shutter();
        }
        if(state==PRINTING&&!apx_printer_busy()){
            struct apx_printer_info info;apx_printer_get_info(&info);

            error=info.error;state=RECOVER;
        }
        if(shutdown&&state!=PRINTING){
            if(!apx_camera_files_suspend()){
#if defined(PHASME_AUDIO) && PHASME_AUDIO
                apx_audio_shutdown();
#endif
                apx_power_off();return 3;
            }
            continue;
        }
        if(state==SNAP)process_photo();
        if(state==RECOVER&&!apx_camera_files_suspend()&&resume_camera())return 4;
    }
}
