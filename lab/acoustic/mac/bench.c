#include "series.h"
static int16_t pcm[24960];
static Series test;
int16_t *samples(void){return pcm;}
void start(void){series_start(&test,48000);}
unsigned send(unsigned b,unsigned trial){
    return b<3&&trial<3?link_send(pcm,24960,48000,b,series_id(b,trial)):0;
}
void feed(unsigned n){
    if(n<=24960)series_feed(&test,pcm,n);
}
unsigned score(unsigned b){return b<3?series_score(&test,b):0;}
