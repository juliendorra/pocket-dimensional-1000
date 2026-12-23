#include "link.h"
static int16_t pcm[24960];
static LinkRx receiver;
int16_t *samples(void){return pcm;}
int listen(unsigned rate,unsigned band){return link_init(&receiver,rate,band);}
unsigned send_id(unsigned rate,unsigned band,unsigned id){return link_send(pcm,24960,rate,band,id);}
unsigned process_pcm(unsigned n){
    if(n>24960)return 0;
    unsigned first=0;
    for(unsigned i=0;i<n;i++){
        unsigned got=link_sample(&receiver,pcm[i]);
        if(!first)first=got;
    }
    return first;
}
