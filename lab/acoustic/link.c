#include "link.h"
/* Basis with 400 Hz spacing. One turn is 240 ticks at either sample rate. */
static const int8_t sine[240]={
    0,3,7,10,13,17,20,23,26,30,33,36,39,42,46,49,52,55,58,61,
    63,66,69,72,75,77,80,82,85,87,90,92,94,97,99,101,103,105,107,108,
    110,112,113,115,116,117,119,120,121,122,123,123,124,125,125,126,126,127,127,127,
    127,127,127,127,126,126,125,125,124,123,123,122,121,120,119,117,116,115,113,112,
    110,108,107,105,103,101,99,97,94,92,90,87,85,82,80,77,75,72,69,66,
    63,61,58,55,52,49,46,42,39,36,33,30,26,23,20,17,13,10,7,3,
    0,-3,-7,-10,-13,-17,-20,-23,-26,-30,-33,-36,-39,-42,-46,-49,-52,-55,-58,-61,
    -63,-66,-69,-72,-75,-77,-80,-82,-85,-87,-90,-92,-94,-97,-99,-101,-103,-105,-107,-108,
    -110,-112,-113,-115,-116,-117,-119,-120,-121,-122,-123,-123,-124,-125,-125,-126,-126,-127,-127,-127,
    -127,-127,-127,-127,-126,-126,-125,-125,-124,-123,-123,-122,-121,-120,-119,-117,-116,-115,-113,-112,
    -110,-108,-107,-105,-103,-101,-99,-97,-94,-92,-90,-87,-85,-82,-80,-77,-75,-72,-69,-66,
    -63,-61,-58,-55,-52,-49,-46,-42,-39,-36,-33,-30,-26,-23,-20,-17,-13,-10,-7,-3,
};
static unsigned wrap(unsigned p){return p>=240?p-240:p;}
static uint8_t check(unsigned id){
    uint8_t v=(uint8_t)id;
    for(int i=0;i<8;i++)v=(uint8_t)((v<<1) ^ ((v&128)?7:0));
    return v;
}
int link_init(LinkRx *rx,unsigned rate,unsigned band){
    static const unsigned first[]={5,30,51};
    *rx=(LinkRx){0};
    if((rate!=32000 && rate!=48000)||band>LINK_ULTRA||
       (band==LINK_ULTRA&&rate!=48000))return 0;
    rx->cell=rate/200;
    for(unsigned b=0;b<2;b++)rx->step[b]=(first[band]+b)*(rate==32000?3:2);
    return 1;
}
unsigned link_send(int16_t *out,unsigned capacity,unsigned rate,unsigned band,unsigned id){
    LinkRx tx;
    if(!link_init(&tx,rate,band)||id==0||id>237)return 0;
    unsigned n=4*tx.cell,fade=rate/1000;
    if(capacity<n*26)return 0;
    uint32_t frame=(0xd3u<<16)|(id<<8)|check(id);
    for(unsigned j=0;j<n;j++)out[j]=out[25*n+j]=0;
    for(unsigned i=0;i<24;i++){
        unsigned step=tx.step[(frame>>(23-i))&1],p=0;
        for(unsigned j=0;j<n;j++){
            unsigned edge=j<n/2?j:n-1-j;
            int value=sine[p]*10; /* peak ~ -28 dBFS */
            if(edge<fade)value=value*(int)edge/(int)fade;
            out[(i+1)*n+j]=(int16_t)value;
            p=wrap(p+step);
        }
    }
    return n*26;
}
int link_mix(LinkRx *rx,int16_t sample){
    if(!rx->cell)return 0;
    rx->energy+=(uint32_t)((int32_t)sample*sample);
    for(unsigned b=0;b<2;b++){
        unsigned p=rx->phase[b];
        rx->x[b]+=(int32_t)sample*sine[p];
        rx->y[b]+=(int32_t)sample*sine[wrap(p+60)];
        rx->phase[b]=wrap(p+rx->step[b]);
    }
    if(++rx->pos<rx->cell)return 0;
    /* Each 5 ms quadrature window votes for one of two tones, or abstains. */
    rx->pos=0;
    return 1;
}
unsigned link_vote(LinkRx *rx){
    uint32_t power[2];
    for(unsigned b=0;b<2;b++){
        int divisor=127*rx->cell;
        int x=rx->x[b]/divisor,y=rx->y[b]/divisor;
        power[b]=(uint32_t)(x*x)+(uint32_t)(y*y);
        rx->x[b]=rx->y[b]=0;
    }
    unsigned winner=power[1]>power[0];
    unsigned strong=power[winner],weak=power[1-winner];
    int ok=strong>=4 && strong>2u*weak && (uint64_t)strong*32*rx->cell>rx->energy;
    rx->energy=0;
    /* Four possible symbol boundaries. Require three good votes in a symbol. */
    rx->votes=(uint8_t)((rx->votes<<2)|(ok?(1+winner):0));
    unsigned counts[3]={0};
    for(unsigned j=0;j<8;j+=2)counts[(rx->votes>>j)&3]++;
    unsigned k=rx->lane;
    rx->lane=(k+1)%4;
    if(rx->hold)rx->hold--;
    if(counts[1]<3 && counts[2]<3){rx->run[k]=0;return 0;}
    uint32_t bits=rx->bits[k]=((rx->bits[k]<<1)|(counts[2]>=3))&0xffffff;
    if(rx->run[k]<24)rx->run[k]++;
    if(rx->hold || rx->run[k]<24)return 0;
    unsigned id=link_validate(bits);
    if(id)rx->hold=5; /* same frame decoded at adjacent boundary */
    return id;
}
unsigned link_validate(uint32_t frame){
    if((frame>>16)!=0xd3)return 0;
    unsigned id=(frame>>8)&255;
    return id && id<=237 && check(id)==(frame&255)?id:0;
}
unsigned link_sample(LinkRx *rx,int16_t sample){
    return link_mix(rx,sample)?link_vote(rx):0;
}
