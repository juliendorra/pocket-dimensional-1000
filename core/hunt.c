#include "hunt.h"
#ifdef PD_COOPERATIVE
extern void pd_service(void);
#else
#define pd_service() ((void)0)
#endif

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
#ifdef PD_PROOF
/* For the comparison plates, log only actual edge hits. Coordinates in
 * unscaled source pixels. The first point is the common central detection. */
static int marks[1+4*320];
int *attachments(void){return marks;}
static void mark(int x,int y,int u,int v){
    if(marks[0]>=320)return;
    int *p=marks+1+4*marks[0]++;
    p[0]=x;p[1]=y;p[2]=u;p[3]=v;
}
#else
#define mark(x,y,u,v) ((void)0)
#endif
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

/* All geometry is determined before development, from unmodified gradients.
 * The lab can lock a morphology or vary a single exposure reproducibly. */
#ifdef PD_LAB
static int bend=100,warp=100,strands=100,brightness=100,lift=30,forced;
static unsigned variation;
static int inset;
void tune(int a,int b,int c,int d,int e,int f,unsigned v,int strip){
    bend=clamp(a,0,200);warp=clamp(b,0,200);
    strands=clamp(c,0,200);brightness=clamp(d,0,200);
    lift=clamp(e,0,65);forced=clamp(f,0,12);variation=v;inset=strip?30:0;
}
#else
enum {bend=100,warp=100,strands=100,brightness=100,lift=30,forced=0,variation=0,inset=0};
#endif
typedef struct {int x,y;} Pt;
typedef struct {Pt a,b,c,d;int width,opacity;} Arc;
typedef struct {
    const uint8_t *src;
    int w,h,s,ax,ay,bx,by,band,n,links,phase,flow;
    unsigned state;
    Pt origin;
    Arc arc[144];
} Field;
/* A single printer job at a time. Avoid a frame-sized second buffer. */
static Field field;
#ifdef PD_ZONE
#include "zone.h"
#include "catalogue.h"
static Zone shape;
static int trait(int i,int amplitude){return shape.t[i]*amplitude/128;}
#else
#define trait(i,amplitude) 0
#define growth 0
#endif
static unsigned mix32(unsigned n){
    n^=n>>16;n*=0x7feb352du;n^=n>>15;n*=0x846ca68bu;return n^(n>>16);
}
static int rnd(int n){
    field.state=field.state*1664525u+1013904223u;
    return (int)((field.state>>8)%(unsigned)n);
}
static int vary(int n){return rnd(2*n+1)-n;}
static Pt plus(Pt a,Pt b){return (Pt){a.x+b.x,a.y+b.y};}
static Pt lerp(Pt a,Pt b,int t){
    return (Pt){a.x+(b.x-a.x)*t/256,a.y+(b.y-a.y)*t/256};
}
static Pt cubic(Arc a,int t){
    Pt q=lerp(a.b,a.c,t);
    return lerp(lerp(lerp(a.a,a.b,t),q,t),lerp(q,lerp(a.c,a.d,t),t),t);
}
/* 1/16-pixel screen coordinates. Rotate and shear a local growth frame. */
static Pt delta(int x,int y){
    return (Pt){(x*field.ax+y*field.bx)/16,(x*field.ay+y*field.by)/16};
}
static Pt local(int x,int y){return plus(field.origin,delta(x,y));}
static Pt pin(int x,int y,int r){
    Pt q=local(x,y);
    int s=field.s;
    int cx=clamp(q.x/16,9*s,field.w-9*s);
    int pad=(inset+6)*s,height=field.h-2*pad;
    int cy=clamp(q.y/16,pad+6*s,field.h-pad-6*s);
    const uint8_t *start=field.src+pad*field.w;
    Edge e=anchor(start,field.w,height,cx,cy-pad,r*s);
    if(!e.strength)e=anchor(start,field.w,height,cx,cy-pad,r*2*s);
    if(e.strength){
        mark(cx,cy,e.x,e.y+pad);
        field.links++;
        return (Pt){16*e.x,16*(e.y+pad)};
    }
    return (Pt){cx*16,cy*16};
}
static void thread(Pt a,Pt b,Pt c,Pt d,int width,int opacity){
    if(field.n>=144||!strands)return;
    b=lerp(lerp(a,d,85),b,(bend+trait(2,27)+growth*14)*256/100);
    c=lerp(lerp(a,d,171),c,(bend+trait(2,27)+growth*14)*256/100);
    field.arc[field.n++]=(Arc){a,b,c,d,(width+1)*field.s,opacity};
}
/* A bundle opens around a shared spine. Strand endpoints converge on
 * the same image edges. Separate control offsets allow crossings. */
static void ribbon(Pt a,Pt b,Pt c,Pt d,int count,int fan,int twist){
    int n=clamp((count*strands+50)/100,1,25);
    int dx=d.x-a.x,dy=d.y-a.y;
    int norm=magnitude(dx)+magnitude(dy)+1;
    Pt v={-dy*field.s*16/norm,dx*field.s*16/norm};
    for(int k=0;k<n;k++){
        int r=(k%2?1:-1)*((k+1)/2);
        int off=r*fan*2/n;
        int other=off*twist/100;
        Pt m={b.x+v.x*off,b.y+v.y*off};
        Pt l={c.x+v.x*other,c.y+v.y*other};
        /* C argument evaluation order differs on desktop and OpenRISC.
         * Sequence every draw before consuming the next one. */
        int width=27,opacity=255;
        if(k){
            int mx=vary(3);
            m=plus(m,delta(mx,vary(3)));
            int lx=vary(4);
            l=plus(l,delta(lx,vary(4)));
            width=8+rnd(10);
            opacity=155+rnd(96);
        }
        thread(a,m,l,d,width,opacity);
    }
}
static int many(int n){return clamp((n*(strands+growth*15)+50)/100,2,32);}

/* Comb of sweeping streamers emerging from a translucent, ribbed bell. */
static void mantle(void){
    int r=39+rnd(21)+trait(3,10),top=64+rnd(32)+trait(0,14),drift=vary(42)+trait(1,28);
    Pt left=pin(-r,-13,15),right=pin(r,-13,15);
    Arc rim={left,local(-r/2,-27),local(r/2,4),right,0,0};
    ribbon(left,rim.b,rim.c,right,5,12,65);
    ribbon(left,local(-r-3,-top),local(r-5,-top-16),right,6,15,100);
    int n=many(12);
    for(int i=1;i<=n;i++){
        int t=i*256/(n+1),x=(t-128)*r/128;
        Pt start=cubic(rim,t);
        thread(start,local(x*5/4,-56),local(x*2/3,-top),local(0,-top*3/4),8,165);
    }
    n=4+field.band+rnd(3);
    for(int i=0;i<n;i++){
        int t=24+208*i/(n-1),x=(t-128)*r/128;
        Pt end=pin(x*2+drift,46+rnd(44),14);
        Pt m=local(x*2+drift+vary(15),19);
        int lx=x/2-drift+vary(20);
        Pt l=local(lx,48+rnd(22));
        ribbon(cubic(rim,t),m,l,end,i%2?2:4,9+rnd(12),-65);
    }
}
/* Asymmetrically folded paired sails, with a second smaller pair. */
static void sails(void){
    Pt root=field.origin,base=pin(0,20,10);
    int sweep=33+rnd(33)+trait(2,16);
    for(int sign=-1;sign<=1;sign+=2){
        int l=78+rnd(25),up=sweep+vary(15);
        Pt tip=pin(sign*l,-up,17);
        Pt m=local(sign*(l+12),15),k=local(sign*(l/2),-up-28);
        ribbon(root,local(sign*17,-up+6),k,tip,6,21,74);
        ribbon(tip,m,local(sign*25,33),base,6,20,47);
        int n=many(7);
        for(int i=1;i<=n;i++){
            int t=i*256/(n+1);
            thread(root,lerp(k,local(sign*33,44),t),
                lerp(tip,m,t),tip,8,172);
        }
        int tx=sign*(48+rnd(44));
        Pt tail=pin(tx,42+rnd(41),16);
        ribbon(root,local(sign*81,4),local(sign*28,58),tail,6,23,-81);
    }
    ribbon(pin(vary(9),-39,12),local(-8,-5),local(12,21),base,5,9,36);
}
/* A twisting spine with membranous, periodically crossing ribs. */
static void coil(void){
    int amp=60+rnd(61)+trait(0,25),flip=rnd(2)?-1:1;
    Pt a=pin(-108,vary(31),20),d=pin(110,vary(26),21);
    Pt b=local(-36,-amp*flip),c=local(32,amp*flip);
    ribbon(a,b,c,d,8,23,-115);
    int n=many(22),span=26+rnd(29),len=48+rnd(39);
    Arc spine={a,b,c,d,0,0};
    for(int i=0;i<n;i++){
        int t=i*(256-len)/n;
        Pt l=cubic(spine,t),r=cubic(spine,t+len),mid=cubic(spine,t+len/2);
        int dy=(i*2-n)*span*2/n;
        thread(l,plus(mid,delta(-10,dy)),plus(mid,delta(12,dy)),r,11,214);
        thread(l,plus(mid,delta(7,-dy)),plus(mid,delta(15,-dy)),r,7,176);
    }
    for(int k=-1;k<=1;k+=2)
        ribbon(cubic(spine,130),local(34*k,-25*k),local(k*68,80*k),
            pin(k*80,k*50,18),4,13,85);
}
/* Dendritic growth. Branch tangents inherit the trunk's direction. */
static void dendrite(void){
    Pt start=pin(-78,49,20),tip=pin(66,-54,19);
    Arc trunk={start,local(-36,70+trait(3,26)),local(-27+trait(1,23),-58),tip,0,0};
    ribbon(trunk.a,trunk.b,trunk.c,trunk.d,8,18,-57);
    int n=6+field.band+rnd(3)+growth;
    for(int i=0;i<n;i++){
        int t=27+i*180/n,sign=i%2?-1:1;
        Pt root=cubic(trunk,t);
        int ex=(t-128)*97/128+sign*37+vary(17),ey=sign*(41+rnd(36))-(t-128)/4;
        Pt end=pin(ex,ey,17);
        Pt fork=plus(root,delta(sign*12,sign*(23+rnd(20))));
        Arc arm={root,plus(root,delta(23,-9)),fork,end,0,0};
        ribbon(root,arm.b,fork,end,4,10,120);
        int leaves=many(3+field.band);
        for(int j=0;j<leaves;j++){
            int k=73+135*j/leaves;
            Pt a=cubic(arm,k);
            Pt b=plus(a,delta((j%2?20:-20)+vary(9),sign*8));
            int dx=(j%2?27:-31)+vary(13);
            Pt d=plus(a,delta(dx,sign*(13+rnd(24))));
            thread(a,b,plus(d,delta(-16,-sign*18)),d,10,217);
            thread(a,b,plus(d,delta(8,-sign*7)),d,6,165);
        }
    }
}
/* Quarter turns of a contracting spiral, with a free streaming tail. */
static void vortex(void){
    int r=54+rnd(23)+trait(1,11),fall=74+rnd(14)+trait(0,6);
    Pt a=pin(-106,-46,17),d=pin(0,-r,15);
    ribbon(a,local(-79,73),local(-102,-r-25),d,9,35,62);
    const int vx[]={0,1,0,-1},vy[]={-1,0,1,0};
    for(int i=0;i<10+growth*2;i++){
        int j=i%4,k=(i+1)%4,next=r*fall/100;
        Pt b=plus(d,delta(vx[k]*r*59/100,vy[k]*r*59/100));
        Pt e=local(vx[k]*next,vy[k]*next);
        Pt c=plus(e,delta(vx[j]*r*53/100,vy[j]*r*53/100));
        ribbon(d,b,c,e,i<5?5:3,r/5,90);
        int n=many(i<4?5:2);
        Arc arc={d,b,c,e,0,0};
        for(int l=0;l<n;l++){
            Pt g=cubic(arc,256*l/n);
            Pt h=lerp(g,field.origin,100);
            thread(g,lerp(g,h,112),plus(h,delta(-vx[k]*9,-vy[k]*9)),h,7,172);
        }
        d=e;r=next;
    }
    for(int i=0;i<3;i++){
        int tx=80+rnd(25);
        ribbon(d,local(59,42+i*16),local(26,-50+i*29),
            pin(tx,vary(64),15),4,14,-72);
    }
}
/* A folded fan, swept by a common current between two edge clusters. */
static void plume(void){
    Pt base=pin(-100,48,16),tip=pin(92,-41,18);
    int bow=57+rnd(47)+trait(1,23);
    Arc spine={base,local(-47,51),local(-45,-bow),tip,0,0};
    ribbon(base,spine.b,spine.c,tip,7,16,131);
    int n=many(24);
    Pt end=pin(95,40,22);
    for(int i=0;i<n;i++){
        int t=i*242/n;
        Pt a=cubic(spine,t);
        Pt d=lerp(end,tip,t);
        Pt b=plus(a,delta(18+vary(5),35+t/8));
        Pt c=plus(d,delta(-53,65-t/3));
        int width=8+rnd(8);
        thread(a,b,c,d,width,170+rnd(80));
    }
    for(int i=0;i<4;i++){
        Pt a=cubic(spine,20+i*30);
        ribbon(a,plus(a,delta(-24,-30)),local(-86+i*24,-84),
            pin(-55+i*32,-60,14),3,14,70);
    }
}

#if defined(PD_ZONE) || defined(PD_LAB)
#include "anatomy.h"
#endif

/* Rasterize in short strips. Keep the peaks of overlapping fibres so that
 * repeated samples never turn a fine luminous thread into a solid blob. */
enum {ROWS=8};
static uint8_t shadow[ROWS*640],glint[ROWS*640];
static void segment(Pt a,Pt b,int radius,int alpha,int y0){
    int dx=b.x-a.x,dy=b.y-a.y;
    int nx=magnitude(dx),ny=magnitude(dy),w=field.w;
    int n=(nx+ny+11)/12,reach=radius+22;
    if(n==0)n=1;
    for(int k=0;k<n;k++){
        int x=a.x+dx*k/n,y=a.y+dy*k/n-y0*16;
        int left=clamp((x-reach)/16,0,w-1),right=clamp((x+reach)/16,0,w-1);
        int top=clamp((y-reach)/16,0,ROWS-1),bottom=clamp((y+reach)/16,0,ROWS-1);
        for(int j=top;j<=bottom;j++){
            int v=magnitude(j*16-y);
            for(int i=left;i<=right;i++){
                int u=magnitude(i*16-x);
                int distance=u>v?u+3*v/8:v+3*u/8;
                if(distance>=reach)continue;
                int at=j*w+i;
                int dark=clamp(128+(radius-distance)*13,0,255)*alpha/255;
                int spec=clamp((radius*9/20-distance+7)*22,0,255)*clamp(radius-12,0,13)/13;
                if(dark>shadow[at])shadow[at]=(uint8_t)dark;
                if(spec>glint[at])glint[at]=(uint8_t)spec;
            }
        }
    }
}
/* Shared, smooth pressure waves across the body. Ends stay pinned.
 * This integer parabola approximates a sine, with a period of 256. */
static int wave(int t){
    int u=(int)((unsigned)t&127u);
    int v=u*(128-u)/16;
    return ((unsigned)t&128u)?-v:v;
}
static Pt drift(Pt pt,int env,int weight){
    int x=pt.x/(field.s*16),y=pt.y/(field.s*16),z=field.phase;
    int a=wave(2*x+y+z)+wave(x-4*y+z)/3;
    int b=wave(x-2*y-z)+wave(5*x+y-z)/4;
    int k=field.flow*env/256*field.s*bend/100;
    pt.x+=a*k/112;
    pt.y+=b*k/104;
    if(weight<16){
        pt.x+=wave(x+3*y+z*weight)*k/440;
        pt.y+=wave(x*4-y+weight*41)*k/414;
    }
    return pt;
}
/* Free ends can still curl outside the paper. Compress only the last
 * few millimeters, leaving every point pinned to a detected edge intact. */
static int soft_edge(int x,int a,int b){
    int u=x<a?a-x:x>b?x-b:0;
    int edge=field.s*72;
    if(!u)return x;
    return x<a?a-edge*u/(edge+u):b+edge*u/(edge+u);
}
static Pt fit(Pt a){
    int border=6*field.s*16,pad=(inset+6)*field.s*16;
    return (Pt){soft_edge(a.x,border,field.w*16-border),
                soft_edge(a.y,pad,field.h*16-pad)};
}
static void draw_arc(Arc a,int y0){
    int lo=y0*16-96,hi=(y0+ROWS)*16+96;
    int slack=field.s*field.flow*bend/22;
    int pad=(inset+6)*field.s*16;
    if((lo>pad&&a.a.y<lo-slack&&a.b.y<lo-slack&&a.c.y<lo-slack&&a.d.y<lo-slack)||
       (hi<field.h*16-pad&&a.a.y>hi+slack&&a.b.y>hi+slack&&a.c.y>hi+slack&&a.d.y>hi+slack))return;
    int len=magnitude(a.a.x-a.b.x)+magnitude(a.a.y-a.b.y)+
        magnitude(a.b.x-a.c.x)+magnitude(a.b.y-a.c.y)+
        magnitude(a.d.x-a.c.x)+magnitude(a.d.y-a.c.y);
    int steps=clamp(len/122,12,80);
    Pt prev=fit(a.a);
    for(int k=1;k<=steps;k++){
        int t=256*k/steps;
        Pt q=fit(drift(cubic(a,t),4*t*(256-t)/256,a.width/field.s));
        if(!((prev.y<lo&&q.y<lo)||(prev.y>hi&&q.y>hi))){
            int m=t-128/steps;
            int envelope=4*m*(256-m)/256;
            int r=a.width*(45+211*envelope/256)/256;
            r+=r*wave(m*3+a.a.x+a.d.y)/1400;
            segment(prev,q,r,a.opacity*(120+136*envelope/256)/256,y0);
        }
        prev=q;
    }
}
static void __attribute__((unused)) develop(uint8_t *p,int lift_percent,int silhouette){
    int w=field.w;
    uint8_t line[640],paper[256],spread[640];
    for(int i=0;i<256;i++)paper[i]=(uint8_t)(i+(255-i)*lift_percent/100);
    for(int y=0;y<field.h;y+=ROWS){
        pd_service();
        if(y+ROWS<inset*field.s||y>=field.h-inset*field.s)continue;
        for(int i=0;i<w*ROWS;i++)shadow[i]=glint[i]=0;
        for(int i=0;i<field.n;i++)draw_arc(field.arc[i],y);
        for(int j=0;j<ROWS;j++){
            uint8_t *dst=p+(y+j)*w;
            const uint8_t *mask=shadow+j*w,*shine=glint+j*w;
            /* A fading pressure field around each fibre displaces the
             * surrounding photograph, including the spaces between ribs. */
            int reach=0;
            for(int i=0;i<w;i++){
                line[i]=dst[i];
                reach=reach*226/256;
                if(mask[i]>reach)reach=mask[i];
                spread[i]=(uint8_t)reach;
            }
            reach=0;
            for(int i=w-1;i>=0;i--){
                reach=reach*226/256;
                if(mask[i]>reach)reach=mask[i];
                spread[i]=(uint8_t)((reach+spread[i])/2);
            }
            for(int i=0;i<w;i++){
                if(silhouette){dst[i]=mask[i]>25?0:255;continue;}
                int left=mask[i>=2?i-2:0],right=mask[i<w-2?i+2:w-1];
                int pressure=spread[i];
                if(!pressure){dst[i]=paper[line[i]];continue;}
                int dir=wave((i+2*(y+j))/field.s+field.phase);
                int offset=(left-right+pressure*dir/128)*warp*field.s/3900;
                int ref=clamp(i+offset,0,w-1);
                int depth=clamp(pressure*field.s*warp/4550,0,field.h-1-y-j);
                int shade=depth?dst[ref+depth*w]:line[ref];
                int v=paper[shade];
                int a=clamp((mask[i]+pressure*3/4)*brightness/100,0,255);
                int light=clamp((shine[i]+left/8)*brightness/100,0,255);
                int ink=(shade*shade)/1100;
                /* Preserve a thin bright seam inside textured shadow. */
                v+=((ink-v)*a)/255;
                v+=((255-v)*light)/255;
                dst[i]=(uint8_t)v;
            }
        }
    }
}
#if defined(PD_ZONE)
/* No place descriptors, search or identity cache in this build. */
int matched(void){return 0;}
void forget(void){shape=(Zone){0};}
#elif defined(PD_LANDMARKS)
#include "../lab/recognition/local.h"
#else
#include "place.h"
#endif
#ifdef PD_ZONE
#include "relief.h"
#endif
static int last_form;
int morphology(void){return last_form;}
static unsigned render(uint8_t *p,int s,int x,int row,int band,int remember,const uint8_t *chroma){
    (void)chroma;
#ifndef PD_ZONE
    reused=0;
#endif
    last_form=0;
#ifdef PD_PROOF
    marks[0]=0;
#endif
#ifdef PD_ZONE
    last_species=0;
#endif
    if(band<1||band>3||(s!=1&&s!=2))return 0;
    int w=320*s,h=240*s;
    x=clamp(x,33,286)*s;row=clamp(row,33,206)*s;
    int crop=inset*s;
    Edge c=anchor(p+crop*w,w,h-2*crop,x,row-crop,34*s);
    c.y+=crop;
    if(!c.strength)return 0;
    mark(x,row,c.x,c.y);
#ifdef PD_ZONE
    (void)remember;
    shape=zone_seed(p,s,x/s,row/s,chroma?palette_tint(chroma,0):(Tint){0,0});
#ifdef PD_PROOF
    if(specimen){
        shape.form=1;
        while(shape.form<12&&specimen>base_id(shape.form+1))shape.form++;
        shape.variant=specimen-base_id(shape.form)-1;
    }
#endif
    int form=shape.form;
    last_species=base_id(form)+shape.variant+1;
    last_form=form;
    int style=material(last_species),silhouette=0;
    int level=4;
#ifdef PD_PROOF
    silhouette=filaments==2;
    if(filaments==1)style=1;
    if(filaments==3)style=0;
    if(filaments==4)style=2;
    if(filaments>=5&&filaments<=9)level=filaments-5;
#endif
    growth=shape.variant%5-2;
    if(style!=1){
        unsigned links=relief(p,s,c,silhouette,style==2,level);
        forget();
        return links;
    }
    /* Hold the random sequence for small branching details fixed per
     * family. A single-bit change must never reroll the entire anatomy. */
    unsigned key=mix32(7331u*form);
    band=2;
#else
    unsigned fingerprint=(unsigned)(c.gx+257*c.gy+641*c.y+137*c.x);
    for(int j=-24;j<=24;j+=12)for(int i=-24;i<=24;i+=12)
        fingerprint=fingerprint*16777619u^p[(row+j*s)*w+x+i*s];
    unsigned key=mix32(fingerprint);
    int zoom=remember?locate(p,s,&c,&key,&band,x/s,row/s):16;
    int form=forced?forced:1+(int)((key%6+variation%6)%6);
#ifdef PD_LAB
    if(!forced && (variation/6)%2)form+=6;
#endif
#endif
    last_form=form;
    field.state=mix32(key+variation*2593u+form*733u);
    field.w=w;field.h=h;field.s=s;field.src=p;
    field.n=0;field.links=0;field.band=band;
    field.phase=(int)(key%256)+trait(3,62);field.flow=(int)(field.state%45)+28+trait(0,15);
    /* Rotate around the detected edge. Steer inward near a frame boundary. */
    int cx=clamp(c.x,76*s,244*s),cy=clamp(c.y,72*s,168*s);
    field.origin=(Pt){cx*16,cy*16};
    const int sn[16]={0,98,181,237,256,237,181,98,0,-98,-181,-237,-256,-237,-181,-98};
    int angle=rnd(5)-2;
    if(rnd(2))angle+=8;
#ifdef PD_ZONE
    /* Interpolate orientation rather than snapping at the next 22.5 degrees. */
    int turn=angle*64+trait(3,90)+1024,i=(turn/64)%16,t=turn%64;
    int co=(sn[(i+4)%16]*(64-t)+sn[(i+5)%16]*t)/64;
    int si=(sn[i]*(64-t)+sn[(i+1)%16]*t)/64;
    int scale=(99+trait(0,21)-growth*9)*s,aspect=(92+trait(1,26)+growth*13)*s;
#else
    int co=sn[(angle+4)&15],si=sn[(angle+16)&15];
    int scale=(88+rnd(22)+band*3)*s,aspect=(76+rnd(34))*s;
    scale=scale*(zoom+16)/32;aspect=aspect*(zoom+16)/32;
#endif
    int shear=vary(49)+trait(2,42),flip=rnd(2)?1:-1;
    field.ax=co*scale/100;field.ay=si*scale/(inset?127:110);
    field.bx=(-si+shear)*aspect*flip/100;field.by=co*aspect*flip/(inset?111:100);
    switch(form){
        case 1:mantle();break;
        case 2:sails();break;
        case 3:coil();break;
        case 4:dendrite();break;
        case 5:vortex();break;
#if defined(PD_ZONE) || defined(PD_LAB)
        case 7:corona();break;
        case 8:strider();break;
        case 9:colony();break;
        case 10:loom();break;
        case 11:baleen();break;
        case 12:carapace();break;
#endif
        default:plume();break;
    }
    if(!field.n)return 0;
    /* Preserve an attachment to the exact detection point even at the edge. */
    Pt root={16*c.x,16*c.y};
    Pt join=cubic(field.arc[0],128);
    if(magnitude(join.x-root.x)+magnitude(join.y-root.y)>16*s*9)
        ribbon(root,plus(root,delta(-10,6)),lerp(root,join,155),join,3,10,70);
#ifdef PD_ZONE
    develop(p,lift,silhouette);
#else
    develop(p,lift,0);
#endif
#ifdef PD_ZONE
    forget();
#endif
    return (unsigned)(field.links+1);
}
unsigned expose(uint8_t *p,int s,int x,int row,int band){return render(p,s,x,row,band,0,0);}
unsigned encounter(uint8_t *p,int s,int x,int row,int band){return render(p,s,x,row,band,1,0);}
#ifdef PD_ZONE
unsigned encounter_color(uint8_t *p,int band,const uint8_t *vu){
    return render(p,2,160,120,band,0,vu);
}
#ifdef __wasm__
static uint8_t swatches[COLOR_BYTES];
uint8_t *chroma_buffer(void){return swatches;}
#endif
#endif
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

#if defined(__wasm__) && !defined(PD_LAB)
#include "lcd.h"
static uint16_t screen[LCD_W*LCD_H];
uint16_t *lcd(int x,int y,unsigned code,int fr){
    lcd_draw(screen,frame,x,y,code,fr);
    return screen;
}
#endif
