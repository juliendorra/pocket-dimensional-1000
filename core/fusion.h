/* One depth field plus 17 scanlines of history. Negative offsets must never
 * sample already refracted pixels. All offsets are integer camera pixels. */
#ifdef PD_COOPERATIVE
static uint8_t history[17][640] __attribute__((section(".jpeg_buffer"),aligned(32)));
#else
static uint8_t history[17][640];
#endif
static void immerse(uint8_t *p,int s,int level,int fibres){
    int w=320*s,h=240*s;
    int phase=last_species*37;
    uint8_t paper[256],radial[256];
    if(fibres)for(int z=255,r=0;z>=0;--z){
        while(r<255&&r*r<256*(255-z))++r;
        radial[z]=r;
    }
    for(int i=0;i<256;i++)paper[i]=i+(255-i)*lift/100;
    for(int y=0;y<h;y++){
        if(!(y&7))pd_service();
        uint8_t *line=history[y%17],*dst=p+y*w;
        for(int x=0;x<w;x++)line[x]=dst[x];
        for(int x=0;x<w;x++){
            int i=y*w+x,z=depth[i],v=line[x],bg=paper[v];
            int l=depth[i-(x>0)],r=depth[i+(x+1<w)];
            int t=depth[i-(y>0?w:0)],b=depth[i+(y+1<h?w:0)];
            int rim=l+r+t+b;
            if(!z&&!rim){
                // Tension extends beyond the animal. Bend neighbouring contours
                // towards the closest fold, without painting a border.
                if(level>1 && x>12 && x<w-13 && y>12 && y<h-13){
                    int reach=level==2?5:12;
                    int a=depth[i+reach]-depth[i-reach];
                    int b0=depth[i+reach*w]-depth[i-reach*w];
                    if(a||b0){
                        int q=y+b0*level/132;
                        int sample=(q<=y?history[q%17]:p+q*w)[x+a*level/132];
                        bg=(paper[sample]+bg)/2;
                    }
                }
                dst[x]=bg;continue;
            }
            // Use the surface normal to look through the body into the scene.
            int gx=l-r,gy=t-b,n=magnitude(gx)+magnitude(gy)+9;
            int nx=gx*128/n,ny=gy*128/n;
            int flow=wave((x+2*y)/s+phase),fold=wave((2*x-y)/s-phase);
            int dx=(nx*(level+2)+flow*level/3)*s/62;
            int dy=clamp((ny*(level+2)-fold*level/4)*s/74,-16,16);
            int yy=clamp(y+dy,0,h-1);
            const uint8_t *row=yy<=y?history[yy%17]:p+yy*w;
            int through=row[clamp(x+dx,0,w-1)];
            int seam=magnitude(line[x+(x+1<w)]-line[x-(x>0)])+
                magnitude(p[i+(y+1<h?w:0)]-history[(y?y-1:0)%17][x]);
            // Nearer folds catch a grazing reflection. Farther folds are
            // increasingly hidden behind edges of the original photograph.
            int light=-(nx+ny);
            int ridge=wave(z*(level+1)+flow/3+phase);
            int spec=clamp(light-30,0,96);
            int pigment=(through*(3+level)+v*2)/(5+level);
            int ink=pigment+light*3/4+spec*spec/105+ridge*(level+1)/14-12;
            int cover=clamp(195-19*level+fold*level/12-seam*level/3,30,242);
            if(fibres&&z){
                // Sweep three strands through the original stroke. Convert
                // the parabolic depth back to radial distance with a small
                // lookup. Breathing room between threads shows the photo.
                int radius=radial[z];
                int breath=wave((x-2*y)/s+phase+flow/7);
                int inner=68+flow/6+breath/12;
                int outer=148+breath/6-fold/8;
                int a=magnitude(radius-inner),c=magnitude(radius-outer);
                int fine=clamp(282-a*14,0,240);
                int echo=clamp(255-c*12,0,220);
                int spine=clamp(290-radius*11,0,248);
                int glint=clamp(fine+echo+spine,0,255);
                int shadow=clamp(275-a*5,0,208)+clamp(245-c*5,0,192)+clamp(253-radius*5,0,220);
                int dark=through*through/1000;
                ink=clamp(ink,0,255);
                ink+=(dark-ink)*clamp(shadow,0,238)/255;
                ink+=(255-ink)*glint/255;
                cover=clamp(cover*3/4+glint/2+shadow/3+light/7,0,247);
            }
            if(level==2){
                int shine=clamp(ridge-152,0,104);
                ink=(ink+through)/2+shine-(ridge<-176?55:0);
                cover=clamp(cover+shine/2,35,245);
            }
            if(level==3){
                int filament=wave(4*z+flow/2+phase);
                int flare=clamp(magnitude(filament)-172,0,84);
                int polarity=(filament>0?1:-1);
                ink=(pigment+through)/2+light/3+polarity*flare*2;
                cover=clamp(cover+flare-28,15,230);
            }
            if(!z)cover=cover*clamp(rim,0,160)/512;
            else if(z<45)cover=cover*(z+20)/65;
            dst[x]=clamp(bg+((clamp(ink,0,255)-bg)*cover)/256,0,255);
        }
    }
}
/* Bend each skeleton in depth before the contour search. Matching path
 * endpoints get identical transforms. Scale follows the near/far tilt. */
static void project_body(int *x,int *y,int *radius,int i,int k,int s,int level,int cx,int cy){
    int hand=last_species%2?1:-1;
    int phase=last_species*29;
    int d=wave(i+2*k+phase)+wave(2*i-k-phase)/2;
    int z=level*clamp(d/10+hand*i/3,-54,54);
    int u=*x-cx,v=*y-cy;
    *x=cx+u*(256+z/2-level*14)/256+hand*s*level*d/(level==3?39:62);
    *y=cy+v*(256+z/2)/256+hand*s*level*i/14-s*level*wave(i-2*k+phase)/(level==3?64:94);
    *radius=clamp(*radius*(256+z)/256,2,52);
}
