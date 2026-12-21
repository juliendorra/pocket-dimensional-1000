/* A perceptual seed with four independent, ordered coordinates. Unlike a
 * PRNG seed, nearby values should produce nearby proportions. Each axis is
 * in 1/64 standard deviations, limited to +/- 2 for the growth controls. */
#include "zone_features.h"
#include "zone_axes.h"
#include "chroma.h"
typedef struct {int form,t[4];} Zone;

static Zone zone_seed(const uint8_t *p,int s,int x,int y,Tint tint){
    int f[Z_FEATURES],a[4];
    zone_features(p,s,x,y,f);
    Zone z={0};
    for(int i=0;i<4;i++){
        int sum=0;
        for(int j=0;j<Z_FEATURES;j++)
            sum+=axes[i][j]*(f[j]-centre[j]);
        a[i]=sum/64;
        /* Chrominance biases the two family axes and bends the growth
         * coordinates. Anchor selection remains entirely luminance based. */
        const int adjust[4]={tint.v,tint.u,tint.u-tint.v,tint.u+tint.v};
        a[i]+=adjust[i];
        z.t[i]=clamp(a[i],-128,128);
    }
    /* Six sectors in the two most stable coordinates. Fixed directions
     * spaced by 60 degrees, with a ten-degree offset from the axes. */
    const int dir[6][2]={{241,88},{44,252},{-196,165},{-241,-88},{-44,-252},{196,-165}};
    int best=0;
    for(int i=0;i<6;i++){
        int score=a[0]*dir[i][0]+a[1]*dir[i][1];
        if(!i||score>best){best=score;z.form=i+1;}
    }
    /* Subdivide the more populated sectors without narrowing every
     * angular boundary. Use pooled measurements, never anchor coordinates
     * or a previous exposure. f[7] is the fine gradient direction balance. */
    switch(z.form){
        case 1:if(f[7]<=-4)z.form=7;break;
        case 2:if(z.t[2]<=16)z.form=8;break;
        case 3:if(tint.u<=24)z.form=9;break;
        case 5:if(z.t[3]<=-16)z.form=10;break;
        case 6:if(tint.v>52)z.form=12;else if(tint.v>12)z.form=11;break;
    }
    return z;
}
