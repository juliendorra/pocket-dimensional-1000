/* Experimental replacement for core/place.h. Coordinates below are on
 * an 80x60 working grid. Store only landmark coordinates and binary tests. */
enum { PLACES=12, POINTS=48, GW=80, GH=60 };
typedef struct { unsigned lo,hi; } Code;
typedef struct { Code codes[POINTS],rotated[POINTS]; uint8_t x[POINTS],y[POINTS]; int n,x0,y0,band; unsigned key,used; } Place;
typedef struct { uint8_t x,y,distance; } Vote;
static Place places[PLACES];
static unsigned tick;
static int reused;
int matched(void){return reused;}
void forget(void){
    for(int i=0;i<PLACES;i++)places[i]=(Place){0};
    tick=0;reused=0;
}
static void shrink(const uint8_t *p,int s,uint8_t *gray){
    const int stride=320*s;
    for(int y=0;y<GH;y++){
        for(int x=0;x<GW;x++){
            const uint8_t *q=p+(y*stride+x)*4*s;
            int sum=0;
            for(int j=0;j<4;j++)for(int i=0;i<4;i++)sum+=q[(j*stride+i)*s];
            gray[y*GW+x]=(sum+8)/16;
        }
        if(!(y&15))pd_service();
    }
    /* A separable low-pass before pair comparisons. */
    for(int axis=0;axis<2;axis++){
        int n=axis?GH:GW,step=axis?GW:1;
        for(int j=0;j<(axis?GW:GH);j++){
            uint8_t *q=gray+j*(axis?1:GW);
            int prev=*q;
            for(int k=1;k<n-1;k++){
                q+=step;
                int v=*q;
                *q=(prev+2*v+q[step]+2)>>2;
                prev=v;
            }
        }
    }
}
/* 64 BRIEF-style ordered pairs within a radius of seven grid cells. */
static const int8_t pattern[64][4]={
    {4,-2,-3,-5},    {5,0,6,3},    {4,-5,2,-1},    {0,1,-2,-3},
    {1,-6,4,-4},    {-5,4,-1,1},    {2,5,-6,2},    {6,2,5,-3},
    {-6,-2,-3,-3},    {1,6,-5,2},    {3,-6,4,0},    {-3,-3,-1,0},
    {3,1,4,-4},    {1,2,-7,0},    {-3,-1,-2,4},    {-4,-5,-6,-2},
    {4,3,0,5},    {4,3,-4,2},    {3,-4,-2,2},    {-1,5,5,1},
    {-1,6,6,1},    {3,3,-4,2},    {-3,0,5,3},    {0,-4,3,1},
    {1,5,3,2},    {-1,1,-6,-3},    {2,-2,-4,-1},    {-1,5,1,1},
    {6,-1,0,-1},    {-1,0,-3,3},    {3,2,-3,3},    {4,4,0,4},
    {0,-7,4,-4},    {1,-2,-4,4},    {1,-2,4,1},    {5,3,-3,0},
    {0,4,3,1},    {-3,5,-5,-2},    {-4,-1,-1,-5},    {3,5,5,0},
    {0,4,6,-3},    {-2,6,4,0},    {1,-5,-6,2},    {-4,-4,1,3},
    {4,-1,-4,-2},    {-6,-3,4,-2},    {-2,1,-5,4},    {0,0,0,5},
    {-1,3,4,-5},    {-3,1,0,6},    {-2,-2,-3,2},    {1,2,3,6},
    {5,3,3,-6},    {-5,3,-2,0},    {3,-4,-2,4},    {2,-3,4,0},
    {0,-5,6,3},    {3,4,-2,2},    {5,-3,-3,3},    {-5,-1,1,2},
    {1,3,-2,5},    {-6,1,1,-2},    {-2,-1,4,-2},    {3,-1,1,-6},
};
static void offsets(int16_t *d,int z){
    for(int i=0;i<64;i++)for(int j=0;j<2;j++){
        const int8_t *p=pattern[i]+2*j;
        d[i*2+j]=((p[1]*z+168)/16-10)*GW+((p[0]*z+168)/16-10);
    }
}
static Code describe(const uint8_t *p,const int16_t *d){
    unsigned a=0,b=0;
    for(int i=0;i<64;i+=2){
        a=(a<<1)|(p[d[2*i]]>p[d[2*i+1]]);
        b=(b<<1)|(p[d[2*i+2]]>p[d[2*i+3]]);
    }
    return (Code){a,b};
}
/* A second, rotation-normalised code. Estimate the direction of brightness
 * change using opposed samples, then steer the comparison pattern. */
static Code oriented(const uint8_t *p,int z){
    static const int sn[32]={0,50,98,142,181,213,237,251,256,251,237,213,181,142,98,50,
                            0,-50,-98,-142,-181,-213,-237,-251,-256,-251,-237,-213,-181,-142,-98,-50};
    int u=0,v=0;
    for(int a=0;a<16;a++){
        int dx=sn[a+8]*z,dy=sn[a]*z;
        int g=0;
        for(int t=3;t<=6;t+=3){
            int k=((65536+2048+dx*t)/4096-16)+GW*((65536+2048+dy*t)/4096-16);
            g+=p[k]-p[-k];
        }
        u+=g*sn[a+8];v+=g*sn[a];
    }
    int k=0,peak=-1;
    for(int a=0;a<32;a++){
        int r=u*sn[(a+8)%32]+v*sn[a];
        if(r>peak){peak=r;k=a;}
    }
    int A=sn[(k+8)%32]*z,B=sn[k]*z;
    int16_t d[128];
    for(int i=0;i<64;i++)for(int j=0;j<2;j++){
        const int8_t *q=pattern[i]+2*j;
        d[2*i+j]=(65536+2048+A*q[0]-B*q[1])/4096-16+
                GW*((65536+2048+B*q[0]+A*q[1])/4096-16);
    }
    return describe(p,d);
}
static int distance(Code a,Code b){
    unsigned x=a.lo^b.lo,y=a.hi^b.hi;
    x-=(x>>1)&0x55555555u;y-=(y>>1)&0x55555555u;
    x=(x&0x33333333u)+((x>>2)&0x33333333u);
    y=(y&0x33333333u)+((y>>2)&0x33333333u);
    x=((x+(x>>4))&0x0f0f0f0fu)+((y+(y>>4))&0x0f0f0f0fu);
    x+=x>>8;return (x+(x>>16))&127;
}
/* Prefer two-dimensional features over a long straight edge. */
static int feature(const uint8_t *g,int x,int y,int width,int height,int *where){
    int best=0;
    for(int j=y;j<y+height;j++)for(int i=x;i<x+width;i++){
        const uint8_t *p=g+j*GW+i;
        int a=magnitude(p[1]-p[-1]),b=magnitude(p[GW]-p[-GW]);
        int c=magnitude(p[GW+1]-p[-GW-1]),d=magnitude(p[GW-1]-p[1-GW]);
        int score=a+b+c+d+4*(a<b?a:b)+3*(c<d?c:d);
        if(score>best){best=score;*where=j*GW+i;}
    }
    return best;
}
static void remember(Place *a,const uint8_t *g){
    int16_t d[128];offsets(d,16);
    a->n=0;
    for(int y=9;y<51;y+=7)for(int x=8;x<72;x+=8){
        int k=0;
        if(feature(g,x,y,8,7,&k)<30)continue;
        Code code=describe(g+k,d);
        int repeated=0;
        for(int j=0;j<a->n;j++)if(distance(code,a->codes[j])<5)repeated=1;
        if(repeated)continue;
        int i=a->n++;
        a->x[i]=k%GW;a->y[i]=k/GW;
        a->codes[i]=code;
        a->rotated[i]=oriented(g+k,16);
    }
}
static void search(const uint8_t *g,Vote votes[][POINTS],int rotate){
    int16_t d[128];
    static const int scales[]={16,12,23};
    for(int t=0;t<3;t++){
        int z=scales[t],r=(7*z+8)/16;
        offsets(d,z);
        for(int y=4;y<56;y+=4){
            pd_service();
            for(int x=4;x<76;x+=4){
                int k=0;
                if(feature(g,x,y,4,4,&k)<22)continue;
                int u=k%GW,v=k/GW;
                if(u<r||u>=GW-r||v<r||v>=GH-r)continue;
                Code code=rotate?oriented(g+k,z):describe(g+k,d);
                for(int h=0;h<PLACES;h++)if(places[h].used){
                    const Place *a=places+h;
                    for(int i=0;i<a->n;i++){
                        int dist=distance(rotate?a->rotated[i]:a->codes[i],code);
                        Vote *b=&votes[h][i];
                        if(dist<b->distance)*b=(Vote){u,v,dist};
                    }
                }
            }
        }
    }
}
/* Deterministic two-point consensus. A and B encode rotation times
 * magnification in Q8. Predict the old anchor, never the frame centre. */
typedef struct {int x,y,z,score,A,B,tx,ty;} Fit;
static Fit verify(const Place *a,const Vote *v,int x,int y){
    Fit best={0};
    int list[POINTS],n=0;
    for(int i=0;i<a->n;i++)if(v[i].distance<=14)list[n++]=i;
    if(n<6)return best;
    for(int l=0;l<n;l++){
        int i=list[l];
        for(int m=0;m<l;m++){
            int j=list[m];
            int dx=a->x[j]-a->x[i],dy=a->y[j]-a->y[i],den=dx*dx+dy*dy;
            if(den<225)continue;
            int u=v[j].x-v[i].x,w=v[j].y-v[i].y;
            int A=(dx*u+dy*w)*256/den,B=(dx*w-dy*u)*256/den;
            int sq=A*A+B*B;
            if(sq<150*150||sq>470*470)continue;
            int tx=v[i].x*256-A*a->x[i]+B*a->y[i],ty=v[i].y*256-A*a->y[i]-B*a->x[i];
            int count=0,score=0,mask=0,sx=0,sy=0;
            for(int t=0;t<n;t++){
                int k=list[t];
                int ex=v[k].x*256-(tx+A*a->x[k]-B*a->y[k]);
                int ey=v[k].y*256-(ty+A*a->y[k]+B*a->x[k]);
                if(magnitude(ex)>640||magnitude(ey)>640)continue;
                int e=(ex*ex+ey*ey)>>16;
                if(e>6)continue;
                count++;score+=23-v[k].distance-e;
                mask|=1<<((a->x[k]>=40)+2*(a->y[k]>=30));
                sx+=ex;sy+=ey;
            }
            if(count<6||score<77||score<=best.score||!(mask&(mask-1)))continue;
            int ax=a->x0-2,ay=a->y0-2;
            int px=2+((tx+sx/count)*4+A*ax-B*ay+128)/256;
            int py=2+((ty+sy/count)*4+A*ay+B*ax+128)/256;
            if(magnitude(px-x)>96||magnitude(py-y)>80||px<4||px>315||py<4||py>235)continue;
            int z=9;
            while(sq>(z*16+8)*(z*16+8))z++;
            best=(Fit){px,py,z,score,A,B,tx+sx/count,ty+sy/count};
        }
        if(!(l&7))pd_service();
    }
    return best;
}
/* Test the winning pose on ALL visible landmarks, including those that
 * voted against it. This rejects accidental alignments along horizons. */
static int confirms(const Place *a,const uint8_t *g,Fit f){
    int16_t d[128];
    int rx=0,ry=0;
    for(int i=0;i<64;i++)for(int j=0;j<2;j++){
        const int8_t *p=pattern[i]+2*j;
        int x=(4096+128+f.A*p[0]-f.B*p[1])/256-16;
        int y=(4096+128+f.B*p[0]+f.A*p[1])/256-16;
        if(magnitude(x)>rx)rx=magnitude(x);
        if(magnitude(y)>ry)ry=magnitude(y);
        d[2*i+j]=y*GW+x;
    }
    int tested=0,good=0,strong=0;
    for(int i=0;i<a->n;i++){
        int x=(f.tx+f.A*a->x[i]-f.B*a->y[i]+128)/256;
        int y=(f.ty+f.B*a->x[i]+f.A*a->y[i]+128)/256;
        if(x<rx+1||y<ry+1||x>=GW-rx-1||y>=GH-ry-1)continue;
        int best=65;
        for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
            Code c=describe(g+(y+dy)*GW+x+dx,d);
            int err=distance(a->codes[i],c);
            if(err<best)best=err;
        }
        tested++;good+=best<=13;strong+=best<=8;
    }
    return tested>=7&&good*2>=tested&&strong>=4;
}
static int locate(const uint8_t *p,int s,Edge *root,unsigned *key,int *band,int x,int y){
    uint8_t gray[GW*GH];
    Vote votes[PLACES][POINTS];
    Place *old=places,*best=0;
    Fit top={0};
    for(int h=0;h<PLACES;h++){
        Place *a=places+h;
        if(a->used<old->used)old=a;
        if(!a->used)continue;
        if(*key==a->key&&root->x/s==a->x0&&root->y/s==a->y0){
            *band=a->band;a->used=++tick;reused=1;return 16;
        }
        for(int i=0;i<a->n;i++)votes[h][i].distance=65;
    }
    shrink(p,s,gray);
    for(int pass=0;tick&&!best&&pass<2;pass++){
        if(pass)for(int i=0;i<PLACES;i++)for(int j=0;j<POINTS;j++)votes[i][j].distance=65;
        search(gray,votes,pass);
        for(int i=0;i<PLACES;i++)if(places[i].used){
            Fit f=verify(places+i,votes[i],x,y);
            if(f.score>top.score&&confirms(places+i,gray,f)){top=f;best=places+i;}
        }
    }
    if(best){
        Edge e=anchor(p,320*s,240*s,top.x*s,top.y*s,10*s);
        if(!e.strength)e=anchor(p,320*s,240*s,top.x*s,top.y*s,22*s);
        if(e.strength){
            *root=e;*key=best->key;*band=best->band;
            best->used=++tick;reused=1;
            return top.z;
        }
    }
    remember(old,gray);
    old->x0=root->x/s;old->y0=root->y/s;
    old->key=*key;old->band=*band;old->used=++tick;
    return 16;
}
