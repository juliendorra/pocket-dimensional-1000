#include "link.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
static int16_t pcm[24960],other[24960];
static unsigned seed=42;
static int noise(unsigned peak){
    seed=1664525u*seed+1013904223u;
    return (int)((seed>>8)%(peak*2+1))-(int)peak;
}
static void run(int rate,int band){
    LinkRx rx;
    int hits=0,slips=0;
    for(unsigned id=1;id<=237;id++){
        unsigned n=link_send(pcm,24960,rate,band,id),cell=rate/200;
        assert(n==104*cell && link_init(&rx,rate,band));
        for(unsigned j=0;j<id*197%(4*cell);j++)assert(!link_sample(&rx,noise(500)));
        int got=0;
        for(unsigned j=0;j<n;j++){
            /* Gain loss, 2 ms echo, DC offset, uniform floor. */
            unsigned t=j;
            int value=(t<n?pcm[t]/3:0)+pcm[t>cell*2/5?t-cell*2/5:0]/14+120+noise(280);
            unsigned result=link_sample(&rx,value);
            if(result){assert(result==id);got++;}
        }
        assert(got<=1);hits+=got;
        /* Deliberate discontinuities: nearest-neighbour +/-500 ppm (one lost or
           duplicated sample every 2000). This is harsher than smooth drift. */
        assert(link_init(&rx,rate,band));got=0;
        for(unsigned j=0;j<id*197%(4*cell);j++)assert(!link_sample(&rx,noise(500)));
        for(unsigned j=0;j<n;j++){
            unsigned t=j*(id%2?2001u:1999u)/2000u;
            int value=(t<n?pcm[t]/3:0)+pcm[t>cell*2/5?t-cell*2/5:0]/14+120+noise(280);
            unsigned result=link_sample(&rx,value);
            if(result){assert(result==id);got++;}
        }
        assert(got<=1);slips+=got;
    }
    printf("rate %d band %d decoded %d / 237, slips %d / 237\n",rate,band,hits,slips);
    assert(hits==237);
    unsigned n=link_send(pcm,24960,rate,band,159);
    link_send(other,24960,rate,band,158);
    assert(link_init(&rx,rate,band));
    for(unsigned i=0;i<n;i++)assert(!link_sample(&rx,i<n*17/26?pcm[i]:other[i]));
    for(int j=0;j<rate*20;j++)assert(!link_sample(&rx,noise(30000)));
    for(int j=0;j<rate;j++)assert(!link_sample(&rx,j%2?INT16_MIN:INT16_MAX));
}
int main(void){
    assert(!link_send(pcm,24960,32000,LINK_ULTRA,1));
    assert(!link_send(pcm,24960,32000,LINK_LOW,238));
    assert(!link_send(pcm,1,32000,LINK_LOW,1));
    for(int b=0;b<3;b++){
        if(b<2)run(32000,b);
        run(48000,b);
    }
    printf("CRC mismatch, 100 s noise and invalid parameters rejected. State %zu bytes.\n",sizeof(LinkRx));
}
