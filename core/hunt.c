#include "hunt.h"

static int clamp(int x,int a,int b){return x<a?a:x>b?b:x;}
static int magnitude(int n){return n<0?-n:n;}

unsigned scan(const uint8_t *y,int stride,int x,int row){
    int cx=clamp(x,33,286),cy=clamp(row,33,206);
    int edges=0,active=0;
    /* Local high-pass gradient. Reject isolated noise and sparse edges. */
    for(int j=-32;j<32;j+=8)for(int i=-32;i<32;i+=8){
        int hits=0;
        for(int v=0;v<8;v++)for(int u=0;u<8;u++){
            const uint8_t *p=y+(cy+j+v)*stride+cx+i+u;
            int g=magnitude(p[1]-p[-1])+magnitude(p[stride]-p[-stride]);
            hits+=g>=38;
        }
        active+=hits>=6;
        edges+=hits;
    }
    int score=clamp(edges/17+active,0,100);
    int family=score<32||active<7?0:score<55?1:score<82?2:3;
    return score|(family<<8);
}

/* Detect endpoints before touching any pixels. Seek a strong, locally
 * supported edge near a given point, retaining its original gradient. */
typedef struct {int x,y,gx,gy,strength;} Edge;
static Edge anchor(const uint8_t *p,int w,int h,int x,int y,int radius){
    Edge best={0};
    int merit=0;
    for(int j=clamp(y-radius,2,h-3);j<=y+radius&&j<h-2;j++)
        for(int i=clamp(x-radius,2,w-3);i<=x+radius&&i<w-2;i++){
            const uint8_t *q=p+j*w+i;
            int a=q[1]-q[-1],b=q[w]-q[-w];
            int g=magnitude(a)+magnitude(b);
            if(g<32)continue;
            int dx=i-x,dy=j-y;
            int support=magnitude(q[2]-q[-2])+magnitude(q[2*w]-q[-2*w]);
            int rank=g+support/2+128-((dx*dx+dy*dy)*200)/(radius*radius);
            if(rank>merit){
                merit=rank;
                best=(Edge){i,j,a,b,g};
            }
        }
    return best;
}

/* The comparison lab can change these four multipliers live. The camera
 * build folds them away at compile time. 100 is the production baseline. */
#ifdef PD_LAB
static int bend=100,warp=100,strands=100,brightness=100;
void tune(int a,int b,int c,int d){
    bend=clamp(a,0,200);warp=clamp(b,0,200);
    strands=clamp(c,0,200);brightness=clamp(d,0,200);
}
#else
enum { bend=100,warp=100,strands=100,brightness=100 };
#endif

/* Bend scanlines perpendicular to the dominant axis of each bridge.
 * One scratch line keeps the image deformation independent of write order.
 * All curve and strand coordinates below use 8 fractional bits. */
static int bridge(uint8_t *p,int w,int h,Edge a,Edge b,int s,int winding,int spread){
    int vertical=magnitude(a.y-b.y)>magnitude(a.x-b.x);
    int dx=vertical?b.y-a.y:b.x-a.x;
    int dy=vertical?b.x-a.x:b.y-a.y;
    int n=magnitude(dx);
    if(!a.strength||!b.strength||n<18*s)return 0;
    int stride=vertical?1:w,limit=vertical?w:h;
    int start=vertical?a.x:a.y;
    int bendA=(vertical?a.gy:a.gx)*n*55/a.strength;
    int bendB=(vertical?b.gy:b.gx)*n*55/b.strength;
    int bow=winding*n*(28+(a.strength+b.strength)%29);
    int twist=((a.strength^b.strength)%51+44)*n;
    uint8_t line[640];
    for(int k=1;k<n;k++){
        int t=256*k/n,u=256-t,env=4*t*u/256;
        int phase=(t-128)*2;
        int curve=bow+(bendA*u-bendB*t)/256 + twist*phase/256;
        curve=curve*bend/100;
        int center=start*256+dy*256*k/n+curve*env/256;
        int radius=s*spread*env/256+2*s;
        int pos=(vertical?a.y:a.x)+(dx>0?k:-k);
        uint8_t *base=p+pos*(vertical?w:1);
        int lo=clamp(center/256-radius,0,limit-1);
        int hi=clamp(center/256+radius,0,limit-1);
        if(hi<=lo)continue;
        /* Lensing of real grain, leaves and lines around the fold. */
        for(int v=lo;v<=hi;v++)line[v]=base[v*stride];
        for(int v=lo;v<=hi;v++){
            int d=v*256-center;
            int falloff=clamp(256-magnitude(d)/radius,0,256);
            int shift=(d*falloff/135+winding*s*640)*falloff/256;
            shift=shift*warp/100;
            int at=clamp(v*256-shift*env/256,lo*256,hi*256);
            int f=at%256,j=at/256;
            int value=(line[j]*(256-f)+line[j<hi?j+1:j]*f)/256;
            base[v*stride]=(uint8_t)value;
        }
        /* Split the folded texture into asymmetrical caustics. Taper at
         * both ends. Silvery ridges have a narrow dark refraction fringe. */
        int ribs=(spread>15?13:7)*strands/100;
        for(int r=ribs-1;r>=0;r--){
            int seed=(a.strength+17*b.strength+167*r*r+73*r)%1531;
            int side=(r&1)?-1:1;
            int width=s*(r==0?187:54+seed%78);
            int sway=(seed%217-108)*phase/128+(seed%113-56)*env/128;
            int offset=side*s*(r*(spread*13+2*sway)+seed%820)*env/256;
            int ridge=center+offset;
            int intensity=(r?65+seed%130:225)*clamp(env*2,0,256)/256;
            intensity=clamp(intensity*brightness/100,0,255);
            int mid=ridge/256;
            int ref=clamp(mid,lo,hi);
            int shade=line[ref];
            int polarity=clamp(255-(shade-149)*4,0,255);
            for(int v=mid-4*s;v<=mid+4*s;v++){
                if(v<lo||v>hi)continue;
                int d=magnitude(v*256-ridge)*256/width;
                int light=clamp(350-d,0,255);
                int dark=clamp(72-magnitude(d-385)/4,0,72);
                int ink=light>dark?polarity:255-polarity;
                int alpha=(light>dark?light:dark)*intensity/256;
                uint8_t *q=base+v*stride;
                *q=(uint8_t)((*q*(256-alpha)+ink*alpha)/256);
            }
        }
    }
    return 1;
}

unsigned expose(uint8_t *p,int s,int x,int row,int band){
    if(band<1||band>3||(s!=1&&s!=2))return 0;
    int w=320*s,h=240*s;
    x=clamp(x,33,286)*s;row=clamp(row,33,206)*s;
    Edge c=anchor(p,w,h,x,row,34*s);
    if(!c.strength)return 0;
    /* Offset searches follow different parts of the scene as the aim
     * moves. Cross-links are always attached to the original photograph. */
    const int dirs[8][2]={{-103,-24},{-54,-71},{19,-82},{92,-58},
                          {107,19},{52,76},{-24,85},{-99,54}};
    Edge a[8];
    for(int i=0;i<8;i++){
        int cx=clamp(x+dirs[i][0]*s,5*s,w-5*s);
        int cy=clamp(row+dirs[i][1]*s,5*s,h-5*s);
        a[i]=anchor(p,w,h,cx,cy,45*s);
    }
    unsigned count=0;
    int phase=(c.strength+c.x+c.y)%4;
    for(int i=0;i<band;i++){
        int k=(phase+i)%4;
        count+=bridge(p,w,h,a[k],a[k+4],s,i%2?1:-1,19);
    }
    for(int i=0;i<4;i++){
        int k=(phase+2*i)%8;
        count+=bridge(p,w,h,c,a[k],s,i%2?-1:1,12);
    }
    if(!count){
        for(int i=0;i<8;i++){
            Edge e=anchor(p,w,h,x+dirs[i][0]*s/3,row+dirs[i][1]*s/3,15*s);
            count+=bridge(p,w,h,c,e,s,i%2?-1:1,10);
        }
    }
    return count;
}
#ifdef __wasm__
static uint8_t frame[640*480];
uint8_t *buffer(void){return frame;}
#endif

/* False colour for the display only. Input is visible-light luma, not IR. */
unsigned palette(unsigned value){
    static const uint8_t rgb[9][3]={
        {2,3,20},{10,11,57},{24,23,125},{33,54,200},{15,113,239},
        {0,178,252},{53,231,255},{168,250,255},{245,255,255}
    };
    unsigned i=(value&255)>>5,f=value&31,color=0;
    for(int k=0;k<3;k++){
        unsigned ch=rgb[i][k]*(32-f)+rgb[i+1][k]*f;
        color=(color<<8)|(ch>>5);
    }
    return color;
}

#ifdef __wasm__
#include "sound.h"
static int16_t pcm[SOUND_SAMPLES] __attribute__((aligned(32)));
int16_t *audio_buffer(void){return pcm;}
unsigned synth(unsigned cue,unsigned level){return render_sound(pcm,cue,level);}
#endif
