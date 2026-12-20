#include "strip.h"
#include "glyphs.h"
#include <stdio.h>
#include <string.h>

/* Owner's mirror correction. Dot 383 is the left edge on the paper. */
static void pixel(uint8_t *dst,int x,int y,int value){
    if((unsigned)x<HEAD&&(unsigned)y<LINES)dst[(HEAD-1-x)*LINES+y]=value;
}
static void type(uint8_t *dst,int x,int y,const char *s,int size){
    for(;*s;s++,x+=6*size){
        int c=*s;
        if(c<32||c>90)continue;
        for(int i=0;i<5*size;i++)for(int j=0;j<7*size;j++)
            if((glyphs[c-32][i/size]>>(j/size))&1)pixel(dst,x+i,y+j,20);
    }
}
static void value(uint8_t *dst,int x,int y,const char *name,int v,const char *unit){
    char num[14];
    if(unit){
        int a=v<0?-v:v;
        snprintf(num,sizeof num,"%s%d.%d%s",v<0?"-":"",a/10,a%10,unit);
    }else snprintf(num,sizeof num,"%d",v);
    type(dst,x,y,name,1);
    type(dst,x,y+8,num,2);
}
/* Retain thin dark filaments when shrinking the whole photo, then sample
 * a second, wider detail at the actual scan row. No creature enters the LCD. */
static void crop(uint8_t *dst,const uint8_t *work,int x0,int width,int scale,int cy){
    int start=cy-24*scale;
    if(start<0)start=0;
    if(start>240-48*scale)start=240-48*scale;
    for(int y=0;y<LINES;y++)for(int x=0;x<width;x++){
        int sum=0,dark=255;
        const uint8_t *p=work+(start+y*scale)*320+(320-width*scale)/2+x*scale;
        for(int j=0;j<scale;j++)for(int i=0;i<scale;i++){
            int v=p[j*320+i];
            sum+=v;
            if(v<dark)dark=v;
        }
        int v=(sum/(scale*scale)+dark)/2;
        pixel(dst,x0+x,y,v<20?20:v);
    }
}
unsigned strip(uint8_t *dst,uint8_t *work,const uint8_t *src,int y,int fr){
    memset(dst,255,STRIP);
    Readings r;
    unsigned links=develop_scene(work,src,160,y,&r);
    if(!links)return 0;
    crop(dst,work,0,64,5,120);
    crop(dst,work,68,116,2,y);
    value(dst,192,1,fr?"ANCRAGE":"EARTH TETHER",r.anchor,"%");
    value(dst,288,1,fr?"DERIVE":"TEMPORAL DRIFT",r.drift,"S");
    value(dst,192,25,fr?"POULS":"TACHYON PULSE",r.pulse,"HZ");
    value(dst,288,25,fr?"UBIQUITE":"UBIQUITY",r.planes,NULL);
    /* Leave room under printer4's 25% hard refusal. Scale only the photos,
     * retaining text contrast. Rounding always reduces the pass count. */
    unsigned photo=0,text=0,budget=STRIP*32u*22u/100u;
    for(unsigned i=0;i<STRIP;i++){
        unsigned n=32-(dst[i]+7)/8;
        if(i<(HEAD-184)*LINES)text+=n;else photo+=n;
    }
    if(text>=budget){memset(dst,255,STRIP);return 0;}
    if(photo>budget-text)for(unsigned i=(HEAD-184)*LINES;i<STRIP;i++){
        unsigned n=32-(dst[i]+7)/8;
        unsigned reduced=n*(budget-text)/photo;
        dst[i]=reduced?8*(32-reduced):255;
    }
    return links;
}
