/* Integer sweep of variable-width paths. All attachments are sampled
 * from the unmodified exposure before the first row is refracted. */
#include "specimens.h"
#ifdef PD_COOPERATIVE
static uint8_t depth[640*480] __attribute__((section(".jpeg_buffer"),aligned(32)));
#else
static uint8_t depth[640*480];
#endif

static void swell(int w,int h,int x,int y,int r){
    int q=65535/(r*r);
    int end=clamp(x+r,0,w);
    for(int j=clamp(y-r,0,h);j<y+r&&j<h;j++){
        int top=r*r-(j-y)*(j-y);
        for(int i=clamp(x-r,0,w);i<end;i++){
            int d=top-(i-x)*(i-x);
            uint8_t *p=depth+j*w+i;
            if(d>0&&d*q>256*(*p))*p=(uint8_t)(d*q>>8);
        }
    }
}
static void sweep(int w,int h,int u,int v,int r,int x,int y,int radius,int level){
    int step=(r<radius?r:radius)/2;
    if(level)step=step/3;
    if(!step)step=1;
    int n=1+(magnitude(x-u)+magnitude(y-v))/step;
    for(int i=1;i<=n;i++)
        swell(w,h,u+(x-u)*i/n,v+(y-v)*i/n,r+(radius-r)*i/n);
}
/* Grow ribbons out of actual extremities. Select roots from the projected
 * skeleton, then find remote tips on the unmodified exposure. No free-floating
 * bundles on featureless backgrounds. */
static void extend_fans(const uint8_t *p,int s,Pt roots[],int cx,int cy,int fine){
    field.w=320*s;field.h=240*s;field.s=s;field.src=p;
    field.state=mix32(last_species*7331u);
    field.ax=field.by=256*s;field.ay=field.bx=0;
    field.n=field.links=0;
    field.phase=(int)(field.state%256)+trait(3,62);
    field.flow=29+trait(0,12);
    int hand=last_species%2?1:-1;
    for(int k=0;k<4;k++){
        Pt a=roots[k];
        int u=a.x-cx,v=a.y-cy;
        int x=clamp(a.x+(k&1?-45:45)*s-v*hand/3,10*s,310*s);
        int y=clamp(a.y+(k&2?-40:40)*s+u*hand/3,10*s,230*s);
        Edge e=anchor(p,field.w,field.h,x,y,18*s);
        if(!e.strength)e=anchor(p,field.w,field.h,x,y,36*s);
        if(!e.strength||magnitude(e.x-a.x)+magnitude(e.y-a.y)<24*s)continue;
        mark(x,y,e.x,e.y);
        field.links++;
        Pt d={16*e.x,16*e.y};
        a.x*=16;a.y*=16;
        int bow=hand*(24+rnd(30));
        int dx=d.x-a.x,dy=d.y-a.y,len=magnitude(dx)+magnitude(dy);
        Pt normal={-dy*bow*s*16/len,dx*bow*s*16/len};
        Pt b=plus(lerp(a,d,70),normal);
        Pt c=plus(lerp(a,d,186),lerp((Pt){0,0},normal,k&1?-174:218));
        if(fine){
            thread(a,b,c,d,8,158);
            thread(a,lerp(a,b,183),lerp(d,c,217),d,5,121);
        }else ribbon(a,b,c,d,8,19,k&1?-118:106);
    }
}
#include "fusion.h"
static unsigned relief(uint8_t *p,int s,Edge centre,int silhouette,int hybrid,int level){
    int w=320*s,h=240*s,links=0;
    int fibres=level==4;
    if(fibres)level=1;
    for(int i=0;i<w*h;i++)depth[i]=0;
    int a=offsets[last_species-1],end=offsets[last_species];
    int u=0,v=0,r=0;
    int cx=clamp(centre.x,124*s,196*s),cy=clamp(centre.y,98*s,142*s);
    Pt roots[4]={{cx,cy},{cx,cy},{cx,cy},{cx,cy}};
    int score[4]={0};
    int turn=trait(3,10),sx=98+trait(0,7),sy=100+trait(1,8);
    for(int j=a;j<end;j++){
        const signed char *node=nodes[j];
        int i=node[0],k=node[1],diam=node[2]&63;
        int x=cx+s*(i*sx-k*turn)/100;
        int y=cy+s*(k*sy+i*turn+trait(2,7)*(i*i/100-42))/100;
        int rad=clamp((diam*s+1)/2,2,52);
        if(level)project_body(&x,&y,&rad,i,k,s,level,cx,cy);
        int start=node[2]&64,tip=j+1==end||(nodes[j+1][2]&64);
        /* Fine contour-seeking tips and occasional internal joints.
         * Closed paths use the same search at both endpoints. */
        if(start||tip||(j-a)%5==0){
            Edge edge=anchor(p,w,h,x,y,(start||tip?7:4)*s);
            if(edge.strength){
                mark(x,y,edge.x,edge.y);
                x=edge.x;y=edge.y;links++;
            }
        }
        if(hybrid||level==3){
            for(int k=0;k<4;k++){
                int distance=(k&1?cx-x:x-cx)+(k&2?cy-y:y-cy);
                if(distance>score[k]){score[k]=distance;roots[k]=(Pt){x,y};}
            }
        }
        if(start)swell(w,h,x,y,rad);
        else sweep(w,h,u,v,r,x,y,rad,level);
        u=x;v=y;r=rad;
        if(!((j-a)%8))pd_service();
    }
    if(hybrid||level==3){
        extend_fans(p,s,roots,cx,cy,!hybrid);
        if(field.n)develop(p,0,silhouette);
        links+=field.links;
    }
    if(level&&!silhouette){immerse(p,s,level,fibres);return links+1;}
    uint8_t line[640];
    for(int y=0;y<h;y++){
        if(!(y%16))pd_service();
        uint8_t *dst=p+y*w;
        for(int x=0;x<w;x++)line[x]=dst[x];
        for(int x=0;x<w;x++){
            int i=y*w+x,z=depth[i],v0=line[x];
            if(silhouette){dst[x]=z?0:(hybrid&&field.n?v0:255);continue;}
            if(!z){dst[x]=v0+(255-v0)*lift/100;continue;}
            int gx=(x?depth[i-1]:0)-(x+1<w?depth[i+1]:0);
            int gy=(y?depth[i-w]:0)-(y+1<h?depth[i+w]:0);
            /* Bend a strip of the actual photograph through the membrane.
             * The vertical component reads ahead into undeveloped rows. */
            int shift=s*(4+z/10)*(gx<0?-1:1);
            int sample=line[clamp(x+shift,0,w-1)];
            int other=p[clamp(y+s*(1+z/14),y,h-1)*w+clamp(x-shift/2,0,w-1)];
            int refracted=(sample*2+other)/3;
            int edge=(gx+gy<0);
            int out=z<27?251:z<101?refracted/6:edge?120+refracted/2:refracted/3;
            if(z>=101){
                switch(last_species%6){
                    case 0:if(z>210)out=230-refracted*4/5;break;
                    case 1:out=z>183?refracted/4:218+refracted/7;break;
                    case 2:if(z>155&&z<195)out=245;else if(z>195)out=(255-other)/3;break;
                    case 3:out=z>215?246:(255-refracted)/3;break;
                    case 4:if(z>139)out=180-refracted/2+((z-139)/43%2?70:-65);break;
                    default:out=edge?25+refracted/3:242-refracted/3;break;
                }
            }
            dst[x]=(uint8_t)clamp(out,0,255);
        }
    }
    return links+1;
}
