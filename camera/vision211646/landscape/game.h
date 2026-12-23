/* Included after the pinned printer5 sensor/boot helpers by build.py. */
#include <appotech/audio.h>
#include "lcd.h"
#include "sound.h"
#define LANG(a,b) (fr?(a):(b))
#define BANK __attribute__((section(".jpeg_buffer"),aligned(32)))
static uint16_t rgb[320*240] BANK;
static uint8_t scene[320*240] BANK;
static int16_t pcm[SOUND_SAMPLES] BANK;
static unsigned fr=1, sound_ready, sound_on=1, strength, band;
static uint32_t last_frame, charge, next_pulse;
static int standing;
static void play(unsigned cue){
    if(!sound_ready||!sound_on)return;
    apx_audio_stop();
    unsigned n=render_sound(pcm,cue,strength);
    apx_audio_play(pcm,2*n,SOUND_RATE);
}
// Four 8-bit components summed in each 10-bit lane cannot carry into
// the next lane. Keep the original RGB565 rounding before NV21 averaging.
static uint32_t components[65536] BANK;
static void init_panel(void){
    for(unsigned p=0;p<65536;p++){
        unsigned r=(p>>11)*255/31,g=((p>>5)&63)*255/63,b=(p&31)*255/31;
        unsigned l=(77*r+150*g+29*b+128)>>8;
        components[p]=l|(r<<10)|(b<<20);
        if(!(p&4095))poll();
    }
}
static void present(void){
    display_idle();
    if(apx_display_status()!=APX_DISPLAY_READY)return;
    for(unsigned y=0;y<240;y+=2){
        for(unsigned x=0;x<320;x+=2){
            const uint16_t *src=rgb+y*320+x;
            uint32_t a=components[src[0]],b=components[src[1]];
            uint32_t c=components[src[320]],d=components[src[321]];
            uint8_t *out=panel_frame+(318-x)*PANEL_PITCH+y;
            out[PANEL_PITCH]=a;out[0]=b;
            out[PANEL_PITCH+1]=c;out[1]=d;
            uint32_t sum=a+b+c+d;
            int lum=sum&1023,red=(sum>>10)&1023,blue=sum>>20;
            unsigned k=PANEL_H*PANEL_PITCH+(159-x/2)*PANEL_PITCH+y;
            panel_frame[k]=128+(red-lum)*182/1024;
            panel_frame[k+1]=128+(blue-lum)*144/1024;
        }
        if(!(y%16))poll();
    }
    apx_display_blit_nv21(0,0,PANEL_W,PANEL_H,panel_frame,panel_frame+PANEL_PITCH*PANEL_H,PANEL_PITCH);
}
static void center(int y,const char *s,int ink){label(rgb,160-6*(int)strlen(s),y,s,ink);}
static void notice(const char *s){
    box(rgb,0,0,320,240,0x44);center(112,s,0xbfe9);present();display_idle();
}
static uint32_t dot_time;
static unsigned dots;
static void processing(void){
    const char *b=LANG("DIMENSIONNELLE","DISCRETIZATION");
    int left=160-6*((int)strlen(b)+3);
    box(rgb,0,0,320,52,0x44);
    center(8,LANG("DISCR@TISATION","DIMENSION"),0xbfe9);
    label(rgb,left,30,b,0xbfe9);
    label(rgb,left+12*strlen(b),30,"..."+(3-dots),0x5fff);
    present();
}
void pd_service(void){
    poll();
    if(dots && apx_ticks()-dot_time>=TICKS_PER_S/4){
        dot_time=apx_ticks();dots=dots%3+1;processing();
    }
}
static unsigned cols[100],rows[52],top[2];
static int position(int vertical,int i){return vertical?31+3*i:2+i*316/100;}
static int inside(int v,int i){int p=position(v,i)-(v?120:160);return p>=-32&&p<32;}
static unsigned profile(int v){
    unsigned *bins=v?rows:cols,n=v?52:100,inner=0,count=0,outer=0;
    top[v]=96;
    for(unsigned i=0;i<n;i++){
        int pos=position(v,i),along=v?1:320,across=v?320:1;
        int q=pos*across+(v?128:88)*along;
        unsigned a=0;
        for(int j=0;j<64;j++,q+=along)for(int k=q;k<q+3*across;k+=across){
            int dx=scene[k+1]-scene[k-1],dy=scene[k+320]-scene[k-320];
            if((dx<0?-dx:dx)+(dy<0?-dy:dy)>=38)a+=j>=28&&j<36?9:1;
        }
        bins[i]=a;
        if(a>top[v])top[v]=a;
        if(inside(v,i)){inner+=a;count++;}else outer+=a;
        if(!(i%16))poll();
    }
    unsigned bg=outer/(n-count);
    return inner*100/count/(bg<8?8:bg);
}
static void graphs(void){
    unsigned bright=band?0xbfe9:0xffff;
    box(rgb,0,188,320,28,0x44);box(rgb,290,30,30,158,0x44);
    for(int i=0;i<100;i++){
        int x=11+3*i,h=1+10*cols[i]/top[0],in=inside(0,i);
        box(rgb,x,201-h,2,h*2,in?bright:0x5fff);
        if(in)box(rgb,x,213,3,2,bright);
    }
    for(int i=0;i<52;i++){
        int y=position(1,i),h=1+10*rows[i]/top[1],in=inside(1,i);
        box(rgb,303-h,y,h*2,2,in?bright:0x5fff);
        if(in)box(rgb,316,y,2,3,bright);
    }
    box(rgb,12,26,296,3,0x124b);
    box(rgb,12,26,296*charge/1000,3,band?bright:0x5fff);
}
static void reset_lock(void){charge=standing=band=last_frame=0;}
#include "shutdown.h"
static int game_frame(const uint8_t *src){
    if(power_step)return 0;
    memcpy(scene,src,sizeof scene);
    unsigned scan_code=scan(scene,320,160,120);
    unsigned a=profile(0),b=profile(1),r=a<b?a:b;
    unsigned now=ms_now(),dt=now-last_frame;
    if(!last_frame||dt>350){reset_lock();dt=0;}
    last_frame=now;
    unsigned was=standing;
    standing=(scan_code>>8)&&r>=180;
    if(!standing)charge=charge>dt*2?charge-2*dt:0;
    else if(was){charge+=dt;if(charge>1000)charge=1000;}
    unsigned prev=band;
    band=standing&&charge==1000?scan_code>>8:0;
    strength=(scan_code&255)*(r<=100?0:r>=180?100:(r-100)*100/80)/100;
    if(band&&!prev){play(CONTACT);next_pulse=now+1050;printf("PD1000 lock %u %u\n",a,b);}
    else if(strength>3&&(int32_t)(now-next_pulse)>=0){play(PULSE);next_pulse=now+1750-12*strength;}
    lcd_base(rgb,scene,160,120,strength|(band<<8),fr,0);
    if(lamp_on){
        // Steady bolt beside the percentage, outside both analysers.
        for(int i=0;i<8;i++){
            box(rgb,243-i/2,6+i,5,1,0xffe0);
            box(rgb,244-i/2,13+i,5,1,0xffe0);
        }
        box(rgb,240,12,9,3,0xffe0);
    }
    graphs();present();return 0;
}
static void game_init(void){
    init_panel();
    if(!apx_audio_init()){apx_audio_volume(70);sound_ready=1;}
    printf("PD1000 indexless %s\n",APX_BUILD_ID);
}
#include "ticket.h"
