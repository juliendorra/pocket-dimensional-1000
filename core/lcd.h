#ifndef PD_LCD_H
#define PD_LCD_H
#include "hunt.h"
/* The panel is rotated in the case. HUD, trace and photograph share the
 * same pixel grid. Planes are separate so none of this reaches the paper. */
enum { LCD_W=320,LCD_H=240 };
static const uint8_t glyphs[59][5]={
    ['%'-32]={67,35,16,76,66},['-'-32]={8,8,8,8,8},['.'-32]={0,96,96,0,0},
    ['0'-32]={62,81,73,69,62},{0,66,127,64,0},{98,81,73,73,70},
    {34,65,73,73,54},{24,20,18,127,16},{39,69,69,69,57},
    {62,73,73,73,48},{1,97,17,9,7},{54,73,73,73,54},{6,73,73,73,62},
    ['A'-32]={126,9,9,9,126},{127,73,73,73,54},{62,65,65,65,34},
    {127,65,65,65,62},{127,73,73,73,65},{127,9,9,9,1},{62,65,73,73,122},
    {127,8,8,8,127},{0,65,127,65,0},{32,64,65,63,1},{127,8,20,34,65},
    {127,64,64,64,64},{127,2,12,2,127},{127,4,8,16,127},{62,65,65,65,62},
    {127,9,9,9,6},{62,65,81,33,94},{127,9,25,41,70},{38,73,73,73,50},
    {1,1,127,1,1},{63,64,64,64,63},{31,32,64,32,31},{127,32,24,32,127},
    {99,20,8,20,99},{3,4,120,4,3},{97,81,73,69,67}
};
static void box(uint16_t *d,int x,int y,int w,int h,uint16_t ink){
    for(int j=y;j<y+h;j++)for(int i=x;i<x+w;i++)
        if((unsigned)i<320&&(unsigned)j<240)d[j*320+i]=ink;
}
static void label(uint16_t *d,int x,int y,const char *s,uint16_t ink){
    for(;*s;s++,x+=12){
        int c=*s;
        if(c=='@'){ /* E acute */
            box(d,x+4,y-2,4,1,ink);box(d,x+6,y-3,4,1,ink);c='E';
        }
        if(c<32||c>90)continue;
        for(int i=0;i<5;i++)for(int j=0;j<7;j++)
            if((glyphs[c-32][i]>>j)&1)box(d,x+2*i,y+2*j,2,2,ink);
    }
}
static void reticle(uint16_t *d,int x,int y,int pad,uint16_t ink){
    for(int a=-1;a<=1;a+=2)for(int b=-1;b<=1;b+=2){
        int u=x+(a<0?-32:29),v=y+(b<0?-32:29);
        box(d,u-(a>0?10:0)-pad,v-pad,13+2*pad,3+2*pad,ink);
        box(d,u-pad,v-(b>0?10:0)-pad,3+2*pad,13+2*pad,ink);
    }
    box(d,x-6-pad,y-1-pad,12+2*pad,2+2*pad,ink);
    box(d,x-1-pad,y-6-pad,2+2*pad,12+2*pad,ink);
}
static uint16_t rgb565(unsigned v){
    return ((v>>8)&0xf800)|((v>>5)&0x7e0)|((v>>3)&31);
}
static void lcd_draw(uint16_t *out,const uint8_t *p,int x,int y,unsigned code,int fr){
    static uint16_t lut[256];
    if(!lut[255])for(int i=0;i<256;i++)lut[i]=rgb565(palette(i));
    for(int i=0;i<320*240;i++)out[i]=lut[p[i]];
    x=x<33?33:x>286?286:x;y=y<33?33:y>206?206:y;
    int found=code>>8,n=code&255;
    uint16_t dark=0x0044,bright=found?0xbfe9:0xffff,cyan=0x5fff;
    int top=y<64?158:0,base=y>154?30:188;
    box(out,0,top,320,30,dark);
    box(out,0,base,320,52,dark);
    label(out,12,top+8,found?(fr?"PR@SENCE D@TECT@E":"PRESENCE DETECTED"):
                              (fr?"RECHERCHE":"SCANNING"),bright);
    char pct[]={n==100?'1':' ',n>=10?'0'+n/10%10:' ','0'+n%10,'%',0};
    label(out,262,top+8,pct,bright);
    label(out,fr?17:35,base+31,fr?"R@SONANCE DIMENSIONNELLE":"DIMENSIONAL RESONANCE",0xffff);
    /* 100 bins, each two physical pixels wide. Accumulate the same two-axis
     * gradient as scan() over the full height of its 64-pixel window. */
    for(int i=0;i<100;i++){
        int col=2+i*316/100,sum=0,local=0;
        for(int j=y-32;j<y+32;j++)for(int k=col;k<col+3;k++){
            const uint8_t *q=p+320*j+k;
            int a=q[1]-q[-1],b=q[320]-q[-320];
            int hit=(a<0?-a:a)+(b<0?-b:b)>=38;
            sum+=hit;
            if(j>=y-4&&j<y+4)local+=hit;
        }
        /* Half the weight goes to the central eight scanlines. The outer
         * rows stabilize the graph while narrow details remain legible. */
        int h=1+(sum+8*local+16)/36;
        if(h>11)h=11;
        int inside=col>=x-32&&col<x+32;
        box(out,11+3*i,base+13-h,2,h*2,inside?bright:cyan);
        if(inside)box(out,11+3*i,base+25,3,2,bright);
    }
    reticle(out,x,y,1,0);reticle(out,x,y,0,bright);
}
#endif
