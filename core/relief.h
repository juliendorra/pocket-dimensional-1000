/* Build a thickness field from the main load-bearing curves. Each cross
 * section displaces the photograph itself before the receipt is dithered. */
#ifdef PD_COOPERATIVE
static uint8_t depth[640*480] __attribute__((section(".jpeg_buffer"),aligned(32)));
#else
static uint8_t depth[640*480];
#endif
static void relief(uint8_t *p,int material){
    int w=field.w,h=field.h,s=field.s;
    for(int i=0;i<w*h;i++)depth[i]=0;
    for(int i=0;i<field.n;i++){
        Arc a=field.arc[i];
        int rib=a.width<24*s;
        /* Include fine secondary anatomy, excluding the decorative
         * parallel strands of a ribbon. */
        if(rib && !((shape.form==3&&a.opacity==214)||
                    (shape.form==11&&a.opacity==245)||
                    (shape.form==6&&a.width<=16*s&&i%3==1)))continue;
        pd_service();
        int step=material==2?16:material==1?3:4;
        for(int t=0;t<=256;t+=step){
            Pt c=cubic(a,t);
            int x=c.x/16,y=c.y/16;
            int r=s*(4+(128-magnitude(t-128))*(7+growth)/128);
            if(material==2)r+=s*2;
            if(rib)r=r/3+s;
            if(material==3){x=x/(s*3)*(s*3);y=y/(s*3)*(s*3);}
            int inv=2048/r;
            for(int j=clamp(y-r,0,h);j<y+r&&j<h;j++){
                int v=magnitude(j-y);
                for(int k=clamp(x-r,0,w);k<x+r&&k<w;k++){
                    int u=magnitude(k-x),hi=u>v?u:v,lo=u>v?v:u;
                    int d=material==0?hi+lo/2:material==1?hi+lo*3/8:material==2?u+v:hi;
                    int z=(r-d)*inv/16;
                    if(z>depth[j*w+k])depth[j*w+k]=(uint8_t)z;
                }
            }
        }
    }
    uint8_t line[640];
    for(int y=0;y<h;y++){
        if(!(y%16))pd_service();
        uint8_t *dst=p+y*w;
        for(int x=0;x<w;x++)line[x]=dst[x];
        for(int x=0;x<w;x++){
            int i=y*w+x,z=depth[i],v=line[x];
            if(!z){dst[x]=v+(255-v)*lift/100;continue;}
            int slope=(x?depth[i-1]:0)-(x+1<w?depth[i+1]:0);
            int shift=s*(z/5+3)*(slope<0?-1:1);
            if(material==3)shift=s*((y/(4*s)%2?1:-1)*(8+z/4));
            int sample=line[clamp(x+shift,0,w-1)];
            int out;
            switch(material){
                case 0: // Folded glass, with opposing bright and shadow facets.
                    out=(slope<0?sample/3:175+sample/3);
                    if(z>98)out=255-sample;
                    break;
                case 1: // Hollow apertures with an internal negative.
                    out=z<48?sample/5:z<65?255:235-sample*4/5;
                    break;
                case 2: // Receding diamond terraces.
                    out=((z/30)&1)?230-sample/3:sample/3;
                    break;
                default: // Fractured, transposed slices of the scene.
                    out=(y/(4*s))%2?sample/3:127+sample/2;
                    if(z>95)out=255-v;
            }
            dst[x]=z<11?252:(uint8_t)out;
        }
    }
}
