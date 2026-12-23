#ifndef PD_SLIP_H
#define PD_SLIP_H
#include "glyphs.h"
/* The editor, simulator and camera all render this same landscape raster.
 * Layout coordinates are landscape printer dots. A turn is 90 degrees CW. */
#ifndef SLIP_POLL
#define SLIP_POLL() ((void)0)
#endif
typedef struct { int x,y,w,h,turn,scale,align; } SlipBox;
static void slip_photo(uint8_t *out,int stride,const uint8_t *src,SlipBox b,int fit,int pan){
    int w=b.w,h=b.h;
    if(fit){
        if(w*3>h*4)w=h*4/3;else h=w*3/4;
        b.x+=(b.w-w)/2;b.y+=(b.h-h)/2;
    }
    // Camera images are 640 x 480. Never stretch one axis independently.
    int wide=w*3>=h*4;
    int sw=wide?640:480*w/h,sh=wide?640*h/w:480;
    int left=(640-sw)*pan/100,top=(480-sh)*pan/100;
    for(int y=0;y<h;y++){
        int sy=(2*y+1)*sh*128/h-128;
        if(sy<0)sy=0;
        if(sy>=479*256)sy=479*256-1;
        int fy=sy&255;
        const uint8_t *r=src+(top+(sy>>8))*640+left;
        for(int x=0;x<w;x++){
            int sx=(2*x+1)*sw*128/w-128;
            if(sx<0)sx=0;
            if(sx>=639*256)sx=639*256-1;
            int fx=sx&255,i=sx>>8;
            unsigned a=r[i]*(256-fx)+r[i+1]*fx,bottom=r[i+640]*(256-fx)+r[i+641]*fx;
            unsigned l=(a*(256-fy)+bottom*fy+32768)>>16;
            out[(b.y+y)*stride+b.x+x]=10+((l*200)>>8);
        }
        if(!(y&7))SLIP_POLL();
    }
}
static void slip_dot(uint8_t *out,int stride,SlipBox b,int u,int v){
    int x=b.turn==1?b.w-1-v:b.turn==2?b.w-1-u:b.turn==3?v:u;
    int y=b.turn==1?u:b.turn==2?b.h-1-v:b.turn==3?b.h-1-u:v;
    if((unsigned)x<(unsigned)b.w&&(unsigned)y<(unsigned)b.h)
        out[(b.y+y)*stride+b.x+x]=0;
}
static void slip_text(uint8_t *out,int stride,SlipBox b,const char *s,int wrap){
    int w=(b.turn&1)?b.h:b.w,h=(b.turn&1)?b.w:b.h;
    int n=0,space=0;
    while(s[n]){if(s[n]==' ')space=n;n++;}
    if(!n)return;
    int split=wrap&&space&&n*6*b.scale>w&&h>=22*b.scale;
    int longest=split?(space>n-space-1?space:n-space-1):n;
    int scale=b.scale;
    while(scale>1 && (longest*6*(scale-1)>=w||scale*11*(1+split)>h))scale--;
    int pitch=scale*6;
    if(pitch*longest>w)pitch=w/longest;
    int line=11*scale;
    for(int k=0;k<=split;k++){
        int start=k?space+1:0,count=split&&!k?space:n-start;
        int x0=(w-count*pitch)*b.align/2;
        int y0=(h-line*(1+split))/2+k*line+2*scale;
        for(int j=0;j<count;j++){
            int c=s[start+j];
            const uint8_t plus[]={8,8,62,8,8},comma[]={0,64,48,0,0};
            const uint8_t *g=c=='+'?plus:c==','?comma:glyphs[(c=='@'?'E':c=='['?'C':c)-32];
            for(int i=0;i<5;i++){
                unsigned bits=g[i];
                if(c=='@'&&(i==2||i==3))bits|=1u<<8;
                if(c=='['&&(i==1||i==2||i==3))bits|=1u<<9;
                for(int r=0;r<10;r++)if(bits&(1u<<r)){
                    int yy=r==8?(i==2?-1:-2):r==9?(i==1?8:7):r;
                    for(int dx=i*pitch/6;dx<(i+1)*pitch/6;dx++)for(int dy=0;dy<scale;dy++)
                        slip_dot(out,stride,b,x0+j*pitch+dx,y0+yy*scale+dy);
                }
            }
        }
    }
}
/* Frozen viewfinder profiles. Preserve the two independent gain floors.
 * At 384 dots each label has 14 rows, X uses 100 pairs and Y 52 triples. */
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
