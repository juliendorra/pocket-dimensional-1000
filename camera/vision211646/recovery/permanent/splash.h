/* One native-size title frame while the sensor starts. Reuse the viewfinder
 * buffer, panel conversion and font. No additional frame or timed pause. */
static void title_text(const char *s,int y,int scale,int step,int tilt,uint16_t ink){
    int x=(320-((int)strlen(s)-1)*step-5*scale-tilt)/2;
    for(;*s;s++,x+=step){
        const uint8_t *g=glyphs[*s-32];
        for(int i=0;i<5;i++)for(int j=0;j<7;j++)if(g[i]&(1<<j))
            box(rgb,x+i*scale+(6-j)*tilt/6,y+j*scale,scale,scale,ink);
    }
}
static void glint(int x,int y,int n,uint16_t ink){
    for(int j=1-n;j<n;j++){
        int a=n-(j<0?-j:j);
        int w=1+(a*a*a)/(n*n);
        box(rgb,x-w,y+j,2*w,1,ink);
    }
}
static void orbit(int rx,int ry,int tilt,uint16_t ink){
    /* 1/4 circle in Q8, mirrored around the optical axis. */
    static const int q[]={0,13,25,38,50,62,74,86,98,109,121,132,142,152,162,172,
                          181,190,198,206,213,220,226,231,237,241,245,248,251,253,255,256,256};
    int px=0,py=ry;
    for(int i=1;i<=32;i++){
        int x=rx*q[i]/256,y=ry*q[32-i]/256;
        for(int k=0;k<5;k++){
            int u=px+(x-px)*k/5,v=py+(y-py)*k/5;
            for(int side=-1;side<=1;side+=2){
                int fixed=side*u,base=61-fixed*tilt/64;
                box(rgb,159+fixed,base+v,2,2,ink);
                box(rgb,159+fixed,base-v,2,2,ink);
            }
        }
        px=x;py=y;
    }
}
static void hunt_splash(void){
    const uint16_t ice=0x5fff,lime=0xbfe9,blue=0x1374;
    box(rgb,0,0,320,240,0x0044);
    for(int i=0;i<4;i++){
        box(rgb,i&1?290:12,i&2?226:12,18,2,blue);
        box(rgb,i&1?306:12,i&2?210:12,2,18,blue);
    }
    for(int i=0;i<42;i++){
        int x=20+(i*97)%280,y=20+(i*i*23+i*7)%86;
        if(x<85||x>235)box(rgb,x,y,2,2,blue);
    }
    orbit(41,40,0,blue);
    orbit(36,36,0,0x2559);
    orbit(29,31,0,ice);
    orbit(78,13,19,0x16bd);
    orbit(69,8,19,ice);
    glint(160,62,21,lime);
    glint(160,62,8,0xffff);
    glint(92,78,5,0xffff);
    glint(219,34,6,0xffff);
    glint(64,43,4,ice);
    glint(261,83,4,ice);
    title_text("POCKET",116,2,20,0,ice);
    title_text("DIMENSIONAL",143,4,25,6,0x12b0);
    title_text("DIMENSIONAL",140,4,25,6,0xffff);
    title_text("1000",181,5,31,6,lime);
    for(int i=0;i<3;i++){
        int w=38-i*9;
        box(rgb,84-w,191+i*6,w,2,ice);
        box(rgb,236,191+i*6,w,2,ice);
    }
    present();
    display_idle();  /* Sensor rail settling does not service the LCD transfer. */
}
