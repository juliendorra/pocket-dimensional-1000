/* Compare the two scorers at identical sample alignment and noise. */
#include <assert.h>
#include <stdio.h>
#include "series.h"
#include "compare.h"
static unsigned seed=851;
static int noise(int peak){
    seed=1664525u*seed+1013904223u;
    return (int)((seed>>8)%(2u*peak+1))-peak;
}
static int16_t pcm[24960],channel[27000];
static void trial(unsigned rate,unsigned b,int gain,int floor){
    unsigned before=0,after=0;
    for(unsigned i=0;i<60;i++){
        Comparison c;
        compare_start(&c,rate);
        unsigned id=series_id(b,i%3);
        unsigned n=link_send(pcm,24960,rate,b,id),delay=noise(479)+480;
        for(unsigned j=0;j<n+delay;j++){
            int v=j<delay?0:pcm[j-delay]/gain;
            channel[j]=v+noise(floor)+85;
        }
        compare_feed(&c,channel,n+delay);
        for(unsigned j=0;j<3;j++){
            unsigned expected=j==b?1u<<(i%3):0;
            assert(!(c.old.mask[j]&~expected) && !(c.full.mask[j]&~expected));
        }
        before+=series_score(&c.old,b);after+=series_score(&c.full,b);
    }
    printf("%u band %u gain 1/%d noise %d V1 %u V2 %u of 60\n",rate,b,gain,floor,before,after);
    if(!floor)assert(before==60 && after==60);
    else assert(after>before && after>=54);
}
int main(void){
    for(unsigned rate=32000;rate<=48000;rate+=16000){
        for(unsigned b=0;b<(rate==48000?3u:2u);b++){
            trial(rate,b,1,0);trial(rate,b,32,220);
        }
        Comparison c;compare_start(&c,rate);
        for(unsigned i=0;i<200;i++){
            for(unsigned j=0;j<rate/2;j++)channel[j]=noise(32767);
            compare_feed(&c,channel,rate/2);
        }
        assert(c.near_rail>0);
        for(unsigned b=0;b<3;b++)assert(!c.old.mask[b]&&!c.full.mask[b]);
        /* One sustained tone, then a valid header and ID with corrupt CRC. */
        unsigned n=link_send(pcm,24960,rate,0,series_id(0,0)),width=rate/50;
        for(unsigned i=0;i<n;i++)channel[i]=pcm[width+(i%width)];
        compare_feed(&c,channel,n);
        /* Suppress the final check byte entirely. */
        for(unsigned i=17*width;i<n;i++)pcm[i]=0;
        compare_feed(&c,pcm,n);
        for(unsigned b=0;b<3;b++)assert(!c.old.mask[b]&&!c.full.mask[b]);
    }
}
