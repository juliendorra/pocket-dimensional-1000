/* Capture-only descriptor. One cell per 4 x 4 viewfinder pixels.
 * Pool local comparisons over the zone, giving the aim area more weight.
 * No contour coordinates enter the appearance code. */
enum { Z_FEATURES=20 };
static void zone_features(const uint8_t *p,int s,int cx,int cy,int *out){
    enum { W=80,H=60 };
    uint8_t g[W*H];
    int lum=0,total=0;
    for(int y=0;y<H;y++){
        for(int x=0;x<W;x++){
            const uint8_t *q=p+(y*320*s+x)*4*s;
            int sum=0;
            for(int j=0;j<4;j++)for(int i=0;i<4;i++){
                const uint8_t *r=q+(j*320*s+i)*s;
                sum+=s==1?r[0]:(r[0]+r[1]+r[640]+r[641]+2)/4;
            }
            int v=(sum+8)/16;
            g[y*W+x]=v;
            lum+=v;
        }
        if(!(y&15))pd_service();
    }
    int mean=lum/(W*H);
    int mad=0,light=0,dark=0,high=0,low=0,top=0,bottom=0;
    int variance[3]={0},edges[3]={0},balance[3]={0},bias[3]={0},corner[3]={0};
    for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){
        int dx=magnitude(x*4+2-cx),dy=magnitude(y*4+2-cy);
        int weight=1+clamp(5-(dx+dy)/28,0,5);
        const uint8_t *q=g+y*W+x;
        int value=*q-mean;
        total+=weight;mad+=weight*magnitude(value);
        light+=weight*(value>12);dark+=weight*(value< -12);
        high+=weight*(*q>210);low+=weight*(*q<45);
        top+=y<H/2?*q:0;bottom+=y>=H/2?*q:0;
        for(int i=0;i<3;i++){
            int r=1<<i;
            if(x<r||x>=W-r||y<r||y>=H-r)continue;
            int a=q[r]-q[-r],b=q[r*W]-q[-r*W];
            int u=magnitude(a),v=magnitude(b);
            int strength=u+v;
            /* Directional and local binary comparisons without recording
             * the position of individual edges. */
            variance[i]+=weight*strength;
            edges[i]+=weight*(strength>=30);
            balance[i]+=weight*(u-v);
            bias[i]+=weight*(magnitude(a+b)-magnitude(a-b));
            corner[i]+=weight*(u<v?u:v);
        }
    }
    out[0]=mean;
    out[1]=mad/total;
    out[2]=(light-dark)*256/total;
    out[3]=(top-bottom)/((W-2)*(H/2-1));
    out[4]=(high+low)*256/total;
    for(int i=0;i<3;i++){
        int k=5+i*5,den=variance[i]+total;
        out[k]=variance[i]/total;
        out[k+1]=edges[i]*256/total;
        out[k+2]=balance[i]*256/den;
        out[k+3]=bias[i]*128/den;
        out[k+4]=corner[i]*512/den;
    }
}
