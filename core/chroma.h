#ifndef PD_CHROMA_H
#define PD_CHROMA_H
/* A 40 x 30 grid of unsigned V,U pairs (128 is neutral). No frame history.
 * A colour visible repeatedly near the reticle gets more weight if it is
 * unusual in the rest of the picture. Reject single-pixel outliers. */
enum { COLOR_BYTES=40*30*2 };
typedef struct {int v,u;} Tint;
static Tint palette_tint(const uint8_t *grid,int mode){
    static const int dir[12][2]={{16,0},{14,8},{8,14},{0,16},{-8,14},{-14,8},
                                 {-16,0},{-14,-8},{-8,-14},{0,-16},{8,-14},{14,-8}};
    int count[12]={0},local[12]={0},sx[12]={0},sy[12]={0};
    int total=0,v=0,u=0;
    for(int y=0;y<30;y++)for(int x=0;x<40;x++){
        int dx=magnitude(2*x-39),dy=magnitude(2*y-29);
        int w=1+clamp(6-(dx+dy)/4,0,6);
        total+=w;
        int k=2*(y*40+x),a=grid[k]-128,b=grid[k+1]-128;
        int best=0,bin=0;
        for(int i=0;i<12;i++){
            int dot=a*dir[i][0]+b*dir[i][1];
            if(dot>best){bin=i;best=dot;}
        }
        if(best<16*8)continue;
        int gain=clamp((best-128)/8,0,24);
        a=clamp(a,-56,56)*gain/24;b=clamp(b,-56,56)*gain/24;
        v+=w*a;u+=w*b;
        count[bin]++;
        if(dx<12&&dy<12){
            local[bin]++;sx[bin]+=a;sy[bin]+=b;
        }
    }
    int av=0,au=0,weights=0,rarest=1201;
    for(int i=0;i<12;i++){
        if(local[i]<5)continue;
        if(mode==2){
            if(count[i]>=rarest)continue;
            rarest=count[i];av=sx[i];au=sy[i];weights=local[i];
        }else{
            int w=clamp(400/(count[i]+24),1,10);
            av+=w*sx[i];au+=w*sy[i];weights+=w*local[i];
        }
    }
    if(mode==2&&weights)return (Tint){av/weights,au/weights};
    Tint t={v*4/total,u*4/total};
    if(mode==1)return t;
    // A soft prior keeps a small patch from dominating the entire family.
    return (Tint){t.v+av*2/(weights+160),t.u+au*2/(weights+160)};
}
#endif
