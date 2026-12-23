/* Host model for the probe logic. Injected timing never enters the firmware. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <appotech/audio.h>
#include <appotech/microphone.h>
#include <appotech/clock.h>
#define TICKS_PER_S 32768u
#define APX_BUILD_ID "model"
static int muted,volume=100,scenario;
static unsigned hz,plays,captures;
static void apx_dma_clean(void *p,size_t n){(void)p;(void)n;}
static void poll(void){}
static void screen_clear(void){}
static void screen_line(unsigned i,const char *format,...){(void)i;(void)format;}
static void screen_show(void){}
void apx_clock_get_info(struct apx_clock_info *i){
    *i=(struct apx_clock_info){.requested_mhz=144,.pll1_control=0x1123,
        .pll1_coefficient=0x112a8800,.error=scenario==4};
}
int apx_audio_init(void){return 0;}
int apx_audio_mute(int v){muted=v;return 0;}
int apx_audio_volume(unsigned v){volume=v;return 0;}
int apx_audio_play(const int16_t *p,size_t n,unsigned rate){
    assert(muted&&volume==0&&n==32768);
    for(unsigned i=0;i<n/2;i++)assert(!p[i]);
    hz=(scenario==1&&rate==48000)?32000:rate;
    plays++;
    return 0;
}
int apx_mic_capture_start(int16_t *p,size_t n,unsigned rate){
    captures++;
    hz=rate;
    if(scenario==3)return APX_MIC_TIMEOUT;
    memset(p,18,scenario==2?n/2:n);
    return 0;
}
void apx_mic_get_info(struct apx_mic_info *m){
    *m=(struct apx_mic_info){.state=APX_MIC_DONE,.ticks=16384u*TICKS_PER_S/hz};
}
void apx_audio_get_info(struct apx_audio_info *a){
    *a=(struct apx_audio_info){.state=APX_AUDIO_DONE,.ticks=16384u*TICKS_PER_S/hz};
}
void apx_audio_stop(void){}
void apx_audio_poll(void){}
void apx_audio_shutdown(void){}
void apx_mic_stop(void){}
void apx_mic_poll(void){}
void apx_mic_shutdown(void){}
#include "probe_logic.inc"
int main(void){
    for(scenario=0;scenario<5;scenario++){
        memset(results,0,sizeof results);memset(errors,0,sizeof errors);
        captures=plays=done=muted=0;volume=100;
        run();
        for(unsigned j=0;j<NS;j++)assert(pcm[j]==0);
        assert(done);
        if(scenario==4){assert(!plays&&!captures&&!pass(1)&&!pass(3));continue;}
        assert(plays==6&&pass(0)&&pass(1)==(scenario!=1));
        assert(pass(3)==(scenario<2));
        if(scenario>=2)assert(captures==1&&errors[3]==99);
        else assert(captures==6);
    }
    puts("PASS - synthetic 32/48, stuck rate, partial DMA, timeout, invalid clock");
}
