/* Host DMA model, fed with an actual packet train from the browser JS. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <appotech/buttons.h>
#include <appotech/microphone.h>
#include <appotech/audio.h>
#include "series.h"
#define TICKS_PER_S 32768u
#define TR(a,b) (a)
static unsigned rows[4]={1,1,1,1},capture,tx,stop;
static int fr;
static int16_t input[384000];
static int pass(unsigned i){return rows[i];}
static void poll(void){}
static void screen_clear(void){}
static void screen_line(unsigned n,const char *s,...){(void)n;(void)s;}
static void screen_show(void){}
static void draw(int i){(void)i;}
static unsigned pd_report(void){return 0;}
static unsigned apx_ticks(void){return capture*8192;}
static unsigned apx_spr_read(unsigned i){assert(i==0x9114);return 0;}
static void apx_cache_flush_range(void *a,void *b){(void)a;(void)b;}
static int apx_dma_clean(void *p,size_t n){(void)p;(void)n;return 0;}
static int apx_dma_invalidate(void *p,size_t n){return apx_dma_clean(p,n);}
void apx_buttons_get_info(struct apx_buttons_info *b){b->state=stop?APX_BUTTON_EXIT:0;}
int apx_audio_init(void){return 0;}
int apx_audio_volume(unsigned v){assert(v==20);return 0;}
int apx_audio_mute(int v){assert(!v);return 0;}
int apx_audio_play(const int16_t *p,size_t bytes,unsigned rate){
    assert(rate==48000&&bytes==49920);
    assert(!memcmp(p,input+24000+tx*24960,bytes));tx++;return 0;
}
void apx_audio_get_info(struct apx_audio_info *a){a->state=APX_AUDIO_DONE;}
int apx_mic_rearm_prepared(int16_t *a,size_t bytes){
    assert(bytes==24000 && capture<32);
    memcpy(a,input+12000*capture,bytes);capture++;return 0;
}
int apx_mic_capture_start_continuous(int16_t *a,size_t bytes,unsigned rate){
    assert(rate==48000);capture=0;return apx_mic_rearm_prepared(a,bytes);
}
void apx_mic_get_info(struct apx_mic_info *m){m->state=APX_MIC_DONE;}
void apx_audio_poll(void){}
void apx_audio_shutdown(void){}
void apx_mic_stop(void){}
void apx_mic_poll(void){}
void apx_mic_shutdown(void){}
#include "compare.h"
#include "radio.c"
int main(void){
    assert(fread(input+24000,2,9*24960,stdin)==9*24960);
    link_key(APX_BUTTON_SHUTTER);link_key(APX_BUTTON_DOWN);
    assert(link_state==SCORED && capture==32);
    for(int i=0;i<3;i++)assert(series_score(&rx.old,i)==3 && series_score(&rx.full,i)==3);
    link_key(APX_BUTTON_UP);assert(link_state==SENT&&tx==9);
    stop=1;link_key(APX_BUTTON_DOWN);assert(link_state==CANCELLED);
    rows[1]=0;rows[2]=0;assert(link_rate(0)==32000&&link_rate(1)==0);
    puts("PASS - Mac PCM to camera, camera to Mac PCM match, cancel, fallback and lockout");
}
