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
static void sweep(int w,int h,int u,int v,int r,int x,int y,int radius){
    int step=(r<radius?r:radius)/2;
    if(!step)step=1;
    int n=1+(magnitude(x-u)+magnitude(y-v))/step;
    for(int i=1;i<=n;i++)
        swell(w,h,u+(x-u)*i/n,v+(y-v)*i/n,r+(radius-r)*i/n);
}
static unsigned relief(uint8_t *p,int s,Edge centre,int silhouette){
    int w=320*s,h=240*s,links=0;
    for(int i=0;i<w*h;i++)depth[i]=0;
    int a=offsets[last_species-1],end=offsets[last_species];
    int u=0,v=0,r=0;
    int cx=clamp(centre.x,124*s,196*s),cy=clamp(centre.y,98*s,142*s);
    int turn=trait(3,10),sx=98+trait(0,7),sy=100+trait(1,8);
    for(int j=a;j<end;j++){
        const signed char *node=nodes[j];
        int i=node[0],k=node[1],diam=node[2]&63;
        int x=cx+s*(i*sx-k*turn)/100;
        int y=cy+s*(k*sy+i*turn+trait(2,7)*(i*i/100-42))/100;
        int rad=clamp((diam*s+1)/2,2,52);
        int start=node[2]&64,tip=j+1==end||(nodes[j+1][2]&64);
        /* Fine contour-seeking tips and occasional internal joints.
         * Closed paths use the same search at both endpoints. */
        if(start||tip||(j-a)%5==0){
            Edge edge=anchor(p,w,h,x,y,(start||tip?7:4)*s);
            if(edge.strength){
                x=edge.x;y=edge.y;links++;
            }
        }
        if(start)swell(w,h,x,y,rad);
        else sweep(w,h,u,v,r,x,y,rad);
        u=x;v=y;r=rad;
        if(!((j-a)%8))pd_service();
    }
    uint8_t line[640];
    for(int y=0;y<h;y++){
        if(!(y%16))pd_service();
        uint8_t *dst=p+y*w;
        for(int x=0;x<w;x++)line[x]=dst[x];
        for(int x=0;x<w;x++){
            int i=y*w+x,z=depth[i],v0=line[x];
            if(silhouette){dst[x]=z?0:255;continue;}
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
