#include "receipt.h"
#include "hunt.h"
#include "glyphs.h"
#include <string.h>

/* Quantize like the 32 comparisons in the stock grayscale routine. */
static int passes(int gray){return 32-(gray+7)/8;}
static unsigned root(unsigned n){
    unsigned r=0;
    for(unsigned b=32768;b;b>>=1)if((r+b)*(r+b)<=n)r+=b;
    return r;
}
/* Type in landscape coordinates so the values and the photograph are
 * upright together when the strip is turned. @ denotes an accented E. */
static void glyph_pixel(uint8_t *dots,int x,int y){
    dots[x*384+383-y]=32;
}
static void text(uint8_t *dots,int y,const char *s){
    int x=592-(int)strlen(s)*6;
    for(;*s&&x<=662;s++,x+=12){
        int c=*s;
        if(c=='@'){
            for(int i=0;i<4;i++){
                glyph_pixel(dots,x+4+i,y-2);
                glyph_pixel(dots,x+6+i,y-3);
            }
            c='E';
        }
        if(c<32||c>90)continue;
        for(int j=0;j<14;j++)for(int i=0;i<10;i++)
            if((glyphs[c-32][i/2]>>(j/2))&1)glyph_pixel(dots,x+i,y+j);
    }
}
static void metric(uint8_t *dots,int y,const char *name,const char *line,int tenths,const char *unit){
    char num[14];
    int i=13;
    num[i]=0;
    unsigned v=tenths<0?-tenths:tenths;
    if(unit){
        for(int k=(int)strlen(unit)-1;k>=0;k--)num[--i]=unit[k];
        num[--i]=' ';
        num[--i]='0'+v%10;num[--i]='.';v/=10;
    }
    do{num[--i]='0'+v%10;v/=10;}while(v&&i);
    if(tenths<0&&i)num[--i]='-';
    for(int x=524;x<660;x+=3)glyph_pixel(dots,x,y);
    text(dots,y+10,name);
    if(line)text(dots,y+29,line);
    text(dots,y+(line?51:32),num+i);
}
unsigned develop_scene(uint8_t *scratch,const uint8_t *src,int x,int y,Readings *r){
    if(x<33||x>286||y<33||y>206)return 0;
    unsigned band=scan(src,320,x,y)>>8;
    if(!band)return 0;
    int hits=0,sum=0,squares=0;
    for(int j=y-32;j<y+32;j++)for(int i=x-32;i<x+32;i++){
        const uint8_t *q=src+320*j+i;
        int a=q[1]-q[-1],b=q[320]-q[-320];
        hits+=((a<0?-a:a)+(b<0?-b:b)>=38);
        sum+=*q;squares+=q[0]*q[0];
    }
    memcpy(scratch,src,320*240);
    unsigned links=encounter(scratch,1,x,y,band);
    if(!links)return 0;
    int mean=(sum+2048)/4096;
    int variance=(squares-2*mean*sum+4096*mean*mean+2048)/4096;
    *r=(Readings){root(hits*1000000u/4096),(sum*240+522240)/1044480-120,root(400*variance),1+links};
    return links;
}
unsigned receipt(uint8_t *dots,uint8_t *scratch,const uint8_t *src,int x,int y,int fr){
    memset(dots,0,DOTS);
    Readings r;
    unsigned links=develop_scene(scratch,src,x,y,&r);
    if(!links)return 0;
    /* Rotate a 4:3 image into the 384-dot roll. The last 160 lines contain
     * only the four fictional readings. Keep the whole scanned field. */
    for(int j=0;j<512;j++)for(int i=0;i<384;i++)
        dots[j*384+i]=passes(scratch[(239-i*5/8)*320+j*5/8]);
    text(dots,13,"POCKET");text(dots,32,"DIMENSIONAL");text(dots,51,"1000");
    metric(dots,76,fr?"ANCRAGE":"EARTH",fr?"TERRESTRE":"TETHER",r.anchor,"%");
    metric(dots,156,fr?"D@RIVE":"TEMPORAL",fr?"TEMPORELLE":"DRIFT",r.drift,"S");
    metric(dots,236,fr?"POULS":"TACHYON",fr?"TACHYONIQUE":"PULSE",r.pulse,"HZ");
    metric(dots,316,fr?"UBIQUIT@":"UBIQUITY",0,r.planes,0);
    return links;
}
