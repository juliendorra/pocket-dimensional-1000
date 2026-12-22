/* A perceptual seed with four independent, ordered coordinates. Unlike a
 * PRNG seed, nearby values should produce nearby proportions. Each axis is
 * in 1/64 standard deviations, limited to +/- 2 for the growth controls. */
#include "zone_features.h"
#include "zone_axes.h"
#include "chroma.h"
typedef struct {int form,variant,t[4];} Zone;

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
    /* Per-plan quintiles of exposure and quartiles of texture. The 300
     * reference scenes and their four reframings set the boundaries.
     * Moving within one cell changes proportions without changing ID. */
    static const int cut[12][7]={
    {417,463,498,534,136,182,231},
    {493,518,543,602,200,263,315},
    {442,490,517,558,235,273,348},
    {280,360,411,473,150,211,256},
    {164,278,338,387,112,167,234},
    {346,391,418,453,86,154,226},
    {409,452,483,507,186,238,261},
    {438,483,525,570,174,216,282},
    {442,490,532,594,118,181,232},
    {318,353,376,442,-41,84,129},
    {336,376,405,433,97,160,209},
    {282,340,393,453,83,135,182},
    };
    const int *c=cut[z.form-1];
    int a1=f[0]*4+tint.v+z.t[2],a2=f[1]*5+tint.u+z.t[3];
    for(int i=0;i<4;i++)z.variant+=a1>c[i];
    for(int i=4;i<7;i++)z.variant+=5*(a2>c[i]);
    if(z.form>=10&&z.variant==19)z.variant=18;
    return z;
}
