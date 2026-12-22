/* Additional print anatomies. All coordinates use the frame of the
 * detected contour. Keep loops open in the middle after downsampling. */
static int wave(int t);
static Pt polar(int t,int rx,int ry){
    return local(wave(t+64)*rx/256,wave(t)*ry/256);
}
/* Opposing edges of a membrane. Span is the control offset, measured
 * in local pixels. Shared endpoints keep chambers closed under shear. */
static void membrane(Pt a,Pt d,int x,int y,int count){
    Pt p=lerp(a,d,75),q=lerp(a,d,181);
    for(int sign=-1;sign<=1;sign+=2){
        Pt b=plus(p,delta(x*sign,y*sign));
        Pt c=plus(q,delta(x*sign,y*sign));
        ribbon(a,b,c,d,count,5,85);
    }
}

/* A hollow ring of scalloped lobes. Alternate long and short radial
 * feelers, each rooted in an edge of the photograph. */
static void corona(void){
    int n=8+growth+trait(3,2),r=43+trait(1,9),h=38+trait(2,7);
    for(int i=0;i<n;i++){
        int t=i*256/n,u=(i+1)*256/n,m=(t+u)/2;
        Pt a=polar(t,r,h),d=polar(u,r,h);
        Pt b=polar(t+3,r+33,h+28),c=polar(u-3,r+33,h+28);
        ribbon(a,b,c,d,4,8,90);
        thread(a,polar(t+6,r-12,h-10),polar(u-6,r-12,h-10),d,19,250);
        int length=(i%2?78:106)+trait(0,12);
        Pt end=pin(wave(m+64)*length/256,wave(m)*length*4/1280,12);
        ribbon(a,polar(t+14,r+14,h+14),polar(m-9,77,65),end,3,7,-90);
    }
}

/* Narrow suspended thorax, paired angular legs with high knees.
 * Every foot independently seeks a contrast edge. */
static void strider(void){
    int reach=96+trait(0,15),rise=45+trait(3,18);
    Pt head=local(-37,-6),tail=local(32,4);
    membrane(head,tail,-3,19,6);
    for(int s=-1;s<=1;s+=2){
        for(int i=0;i<3+growth/2;i++){
            int x=s*(25+i*24),y=-rise+18*i;
            Pt hip=lerp(head,tail,128+s*(24+i*29));
            Pt knee=local(x,y);
            Pt foot=pin(s*(reach-52+i*33),76-i*22+trait(1,14),14);
            membrane(hip,knee,6*s,3,2);
            ribbon(knee,plus(knee,delta(s*14,17)),plus(foot,delta(-s*14,-39)),foot,3,7,48);
            thread(knee,local(x-s*16,y+4),local(x+10*s,y-1),local(x+4*s,y-9),22,244);
        }
        ribbon(head,local(-66,-27),local(-44+s*22,-64),pin(-62+s*33,-72,10),3,9,-108);
    }
}

/* A colony of hollow bladders, budding off one sinuous stolon.
 * A smaller germ hangs inside each vesicle. */
static void colony(void){
    int n=5+growth+trait(3,1),bow=32+trait(0,22);
    Arc stem={pin(-109,30,16),local(-45,-bow),local(31,bow),pin(104,-30,16),0,0};
    ribbon(stem.a,stem.b,stem.c,stem.d,5,11,-83);
    for(int i=0;i<n;i++){
        int s=i%2?-1:1,t=32+192*i/(n-1);
        Pt node=cubic(stem,t);
        int r=12+wave(39*i+field.phase)*6/256+trait(1,3);
        int tilt=trait(2,14)+i*4-8;
        Pt neck=plus(node,delta(tilt/2,s*14));
        Pt tip=plus(neck,delta(tilt,s*(r*2+9)));
        ribbon(node,node,plus(neck,delta(-6,0)),neck,2,4,58);
        membrane(neck,tip,r*3/2,-s*tilt/2,4);
        Pt seed=lerp(neck,tip,121);
        membrane(lerp(neck,tip,42),seed,r/2,0,2);
        Pt end=pin((i*160/(n-1))-80+tilt,s*(62+r),12);
        thread(tip,plus(tip,delta(16,s*10)),lerp(tip,end,185),end,12,212);
    }
}

/* Two opposing rails with a ladder twisting between them. The periodic
 * reversal of the rails creates dark constrictions and open windows. */
static Pt rail(int i,int n,int s){
    int t=256*i/n;
    int spread=wave(t+trait(1,22))*(52+trait(3,14))/256;
    return local(-108+216*i/n+s*wave(t+64)*9/256,
                 s*spread+wave(2*t+field.phase)*13/256);
}
static void loom(void){
    int n=16+growth*3+trait(2,4);
    Pt a[2]={pin(-109,-38,13),pin(-96,33,13)};
    for(int i=1;i<=n;i++){
        Pt b[2];
        for(int k=0;k<2;k++){
            int s=2*k-1;
            b[k]=i==n?pin(106,s*43,15):rail(i,n,s);
            Pt mid=lerp(a[k],b[k],128);
            thread(a[k],lerp(a[k],mid,175),lerp(mid,b[k],80),b[k],27,255);
            Pt d=delta(3,s*7);
            thread(a[k],plus(mid,d),plus(b[k],d),b[k],11,224);
        }
        Pt mid=lerp(a[0],b[1],128);
        thread(a[0],plus(mid,delta(-12,-7)),plus(mid,delta(12,7)),b[1],16,230);
        thread(a[1],lerp(a[1],b[0],83),lerp(a[1],b[0],173),b[0],9,190);
        a[0]=b[0];a[1]=b[1];
    }
}

/* Two curved jaws separated by a channel of unexposed space.
 * Comb teeth grow inwards, longest at the hinge. */
static void baleen(void){
    Pt hinge=pin(-102,1,16);
    int gape=46+growth*6+trait(2,19);
    for(int s=-1;s<=1;s+=2){
        Pt tip=pin(94,s*gape,16);
        Arc arc={hinge,local(-75,s*93),local(34,s*(99+trait(3,17))),tip,0,0};
        ribbon(hinge,arc.b,arc.c,tip,7,17,88);
        int n=many(19);
        for(int i=0;i<n;i++){
            int t=39+209*i/n;
            Pt a=cubic(arc,t);
            int length=(32+trait(0,9))*wave(t/2)/256+9;
            Pt b=plus(a,delta(-3,-s*length/2));
            Pt c=plus(a,delta(9,-s*length));
            Pt end=plus(a,delta(17+i/2,-s*length));
            thread(a,b,c,end,15,245);
            thread(a,plus(b,delta(7,0)),c,end,8,177);
        }
        ribbon(hinge,local(-94,-s*65),local(-61,s*27),pin(-48,s*61,10),3,10,-55);
    }
}

/* A series of overlapping shields with paired swimming blades.
 * Shell size tapers to a forked, contour-seeking tail. */
static void carapace(void){
    int n=7+growth+trait(1,2),sway=21+trait(3,14);
    Pt front=local(-90,0),base=front;
    for(int i=0;i<n;i++){
        int t=(i+1)*256/n;
        int x=-90+165*(i+1)/n,y=wave(t)*sway/256;
        int r=11+wave(21+t*3/8)*(32+trait(2,11))/256;
        Pt next=local(x,y);
        for(int s=-1;s<=1;s+=2){
            Pt lip=local(x-4,y+s*r);
            Pt aft=local(x+17,y+s*r*3/4);
            ribbon(base,local(x-19,y+s*r),aft,next,3,9,57);
            thread(base,lip,aft,local(x+10,y),18,240);
            Pt oar=local(x+22,y+s*(r+15));
            thread(lerp(base,lip,175),lip,plus(oar,delta(-18,s*6)),oar,13,220);
        }
        base=next;
    }
    for(int s=-1;s<=1;s+=2){
        ribbon(front,local(-118,-16*s),local(-62,-54*s),pin(-95,-66*s,14),3,9,60);
        ribbon(base,local(103,14*s),local(82,51*s),pin(114,39*s,15),5,14,105);
    }
}
