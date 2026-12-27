#ifndef PD_SLIP_H
#define PD_SLIP_H
#include "glyphs.h"
/* The editor, simulator and camera all render this same landscape raster.
 * Layout coordinates are landscape printer dots. A turn is 90 degrees CW. */
#ifdef PC_RUNTIME
#include "composition.h"
#else
#include "../lib/printer-cam/include/composition.h"
#endif
/* Frozen viewfinder profiles with independent gain floors. */
static void slip_profiles(uint8_t *out,int stride,SlipBox b,const unsigned *cols,const unsigned *rows){
    int w=b.turn%2?b.h:b.w,h=b.turn%2?b.w:b.h;
    if(w<5||h<180)return;
    for(int v=0;v<2;v++){
        const unsigned *bins=v?rows:cols;
        int n=v?52:100,first=(h-28)*200/356;
        int start=v?14+first:0,length=v?h-28-first:first;
        unsigned top=96;
        for(int i=0;i<n;i++)if(bins[i]>top)top=bins[i];
        for(int i=0;i<5;i++)for(int j=0;j<7;j++){
            if(glyphs['X'+v-32][i]&(1<<j)){
                int scale=w>=10?2:1;
                for(int dx=0;dx<scale;dx++)for(int dy=0;dy<scale;dy++)
                    slip_dot(out,stride,b,(w-5*scale)/2+i*scale+dx,start+j*scale+dy);
            }
        }
        for(int i=0;i<n;i++){
            int y=i*length/n,dy=(i+1)*length/n-y;
            int r=(bins[i]*((w-1)/2)+top/2)/top;
            for(int j=0;j<(dy>1?dy-1:dy);j++)for(int x=-r;x<=r;x++)
                slip_dot(out,stride,b,w/2+x,start+14+y+j);
        }
    }
}
static void slip_badge(uint8_t *out,int stride,SlipBox b,const char *s,int fresh){
    slip_text(out,stride,b,s,0);
    if(fresh&&*s)for(int y=0;y<b.h;y++)for(int x=0;x<b.w;x++){
        uint8_t *p=out+(b.y+y)*stride+b.x+x;
        *p=*p?0:255;
    }
}
static void slip_rule(uint8_t *out,int stride,SlipBox b){
    int w=(b.turn&1)?b.h:b.w,h=(b.turn&1)?b.w:b.h;
    for(int i=0;i<w;i++)if(i%10<5)slip_dot(out,stride,b,i,h/2);
}
#endif
