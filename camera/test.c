#include "vision.h"
#include "hunt.h"
#include "sound.h"
#include <assert.h>
#include <string.h>
static uint8_t frame[640*480],paper[640*480];
int main(void){
    int16_t pcm[SOUND_SAMPLES];
    for(unsigned cue=PULSE;cue<=FEED;cue++)for(unsigned level=0;level<=100;level++){
        unsigned n=render_sound(pcm,cue,level);
        assert(n<=SOUND_SAMPLES&&n%16==0);
        unsigned peak=0;
        for(unsigned j=0;j<n;j++){
            unsigned mag=pcm[j]<0?-pcm[j]:pcm[j];
            if(mag>peak)peak=mag;
            if(j+32>=n)assert(pcm[j]==0);
        }
        assert(peak>400&&peak<30000);
    }
    int adc[]={6,131,240,514,705,788,916,1023,-1,1024,327};
    enum vision_key expected[]={POWER,UP,SHUTTER,BACK,MODE,PRINT,DOWN,NONE,NONE,NONE,NONE};
    for(unsigned i=0;i<sizeof adc/sizeof *adc;i++)assert(vision_decode(adc[i])==expected[i]);
    assert(scan(frame,320,160,120)==0);
    assert(expose(frame,2,160,120,3)==0);
    assert(palette(128)==0x0f71ef);
    for(int i=0;i<640*480;i++)frame[i]=(i%4<2)?255:0;
    assert(scan(frame,320,160,120)==(768|100));
    for(int s=1;s<=2;s++)for(int k=0;k<=3;k++){
        memcpy(paper,frame,sizeof frame);
        expose(paper,s,0,0,k);expose(paper,s,319,239,k);
        assert((memcmp(frame,paper,sizeof frame)!=0)==(k!=0));
    }
}
