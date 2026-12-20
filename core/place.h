/* Capture-time registration. Coordinates in the cache are LCD pixels, even
 * when the input is a double-resolution print. We never keep a photograph. */
enum { PLACES=12, GRID=40, MAP_ROWS=30, LANDMARKS=9*7 };
typedef struct { uint8_t sign,valid,light; } Mark;
typedef struct {
    Mark ref[LANDMARKS];
    unsigned key,used;
    int x,y,band;
} Place;
static Place places[PLACES];
static unsigned tick;
static int reused;
int matched(void){return reused;}
void forget(void){
    for(int i=0;i<PLACES;i++)places[i].used=0;
    tick=0;reused=0;
}

static void describe(const uint8_t *p,int s,Mark *map){
    uint8_t gray[GRID*MAP_ROWS];
    for(int y=0;y<MAP_ROWS;y++)for(int x=0;x<GRID;x++){
        int sum=0;
        for(int j=1;j<8;j+=2)for(int i=1;i<8;i+=2)
            sum+=p[(8*y+j)*s*320*s+(8*x+i)*s];
        gray[y*GRID+x]=(uint8_t)(sum/16);
    }
    /* Ordinal comparisons tolerate changes in exposure. Ignore weak votes. */
    const int d[]={2,82,80,78,-2,-82,-80,-78};
    for(int y=2;y<MAP_ROWS-2;y++)for(int x=2;x<GRID-2;x++){
        int k=y*GRID+x;
        Mark m={0,0,gray[k]};
        for(int i=0;i<8;i++){
            int diff=gray[k+d[i]]-gray[k];
            if(magnitude(diff)>=5)m.valid|=1<<i;
            if(diff>0)m.sign|=1<<i;
        }
        map[k]=m;
    }
}
static int bits(unsigned n){
    n-=(n>>1)&85;
    n=(n&51)+((n>>2)&51);
    return (n+(n>>4))&15;
}
/* Fit one translation and scale to the whole constellation. Penalize
 * hypotheses with very little overlap and ties far from the original pose. */
static int project(int a,int center,int z,int off){
    return center+((a-center)*z+1024+8)/16-64+off;
}
/* Verify plausible poses against relative patch brightness. A few matching
 * edges in two unrelated horizons are insufficient. Allow a global offset. */
static int agrees(const Mark *map,const Place *a,int z,int dx,int dy){
    int n=0,k=0,bias=0,light=0,diff[LANDMARKS],ref[LANDMARKS];
    for(int j=3;j<=27;j+=4){
        int v=project(j,15,z,dy);
        for(int i=4;i<=36;i+=4,k++){
            int u=project(i,20,z,dx);
            if(u<2||u>=GRID-2||v<2||v>=MAP_ROWS-2)continue;
            light+=ref[n]=a->ref[k].light;
            bias+=diff[n]=map[v*GRID+u].light-ref[n];
            n++;
        }
    }
    if(!n)return 0;
    int err=0,spread=0;
    for(int i=0;i<n;i++){
        err+=magnitude(diff[i]-bias/n);
        spread+=magnitude(ref[i]-light/n);
    }
    return err*10<spread*5+55*n;
}
static int locate(const uint8_t *p,int s,Edge *root,unsigned *key,int *band,int x,int y){
    Mark map[GRID*MAP_ROWS];
    describe(p,s,map);
    Place *old=places,*best=0;
    int top=54,bx=0,by=0,zoom=16;
    for(Place *a=places;a<places+PLACES;a++){
        if(a->used<old->used)old=a;
        if(!a->used)continue;
        if(*key==a->key&&root->x/s==a->x&&root->y/s==a->y){
            *band=a->band;a->used=++tick;reused=1;return 16;
        }
        for(int z=11;z<=24;z++)for(int dy=-5;dy<=5;dy++)for(int dx=-6;dx<=6;dx++){
            if(dx==-6&&dy==-5)pd_service();
            int px=160+(a->x-160)*z/16+8*dx,py=120+(a->y-120)*z/16+8*dy;
            if(magnitude(px-x)>72||magnitude(py-y)>64)continue;
            int votes=0,bad=0,support=0,k=0;
            for(int j=3;j<=27;j+=4){
                int v=project(j,15,z,dy);
                for(int i=4;i<=36;i+=4,k++){
                    int u=project(i,20,z,dx);
                    if(u<2||u>=GRID-2||v<2||v>=MAP_ROWS-2)continue;
                    Mark b=map[v*GRID+u],r=a->ref[k];
                    int valid=r.valid&b.valid;
                    votes+=bits(valid);bad+=bits(valid&(b.sign^r.sign));
                    support+=bits(valid)>=3;
                }
            }
            if(support<13||votes<75)continue;
            int score=(votes-2*bad)*100/(votes+14)-(magnitude(dx)+magnitude(dy)+magnitude(z-16))/4;
            if(score>top&&agrees(map,a,z,dx,dy)){top=score;best=a;bx=px;by=py;zoom=z;}
        }
    }
    if(best){
        Edge e=anchor(p,320*s,240*s,bx*s,by*s,10*s);
        if(!e.strength)e=anchor(p,320*s,240*s,bx*s,by*s,22*s);
        if(e.strength){
            *key=best->key;*band=best->band;*root=e;
            best->used=++tick;reused=1;
            return zoom;
        }
    }
    int k=0;
    for(int j=3;j<=27;j+=4)for(int i=4;i<=36;i+=4)old->ref[k++]=map[j*GRID+i];
    old->x=root->x/s;old->y=root->y/s;old->band=*band;
    old->key=*key;old->used=++tick;
    return 16;
}
