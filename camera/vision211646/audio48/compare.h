/* Test a longer integration on exactly the same samples as the old detector.
 * Each carrier completes an integer number of cycles in 5 ms. Retain phase
 * across four blocks. Divide sums before adding to stay within signed 32 bits. */
typedef struct {
    int32_t history[4][4],sum[4];
    uint32_t bits[4],quality[4];
    unsigned count,peak[2];
} LongTone;
typedef struct {Series old,full;LongTone tone[3];unsigned near_rail;} Comparison;
static void compare_start(Comparison *c,unsigned rate){
    *c=(Comparison){0};series_start(&c->old,rate);
}
static unsigned magnitude(int x,int y){
    unsigned a=x<0?-x:x,b=y<0?-y:y;
    return a>b?a+3*b/8:b+3*a/8;
}
static unsigned long_vote(LongTone *t,const LinkRx *r){
    unsigned k=t->count++&3;
    for(unsigned j=0;j<4;j++){
        int v=(j<2?r->x[j]:r->y[j-2])/256;
        t->sum[j]+=v-t->history[k][j];
        t->history[k][j]=v;
    }
    if(t->count<4)return 0;
    unsigned a=magnitude(t->sum[0],t->sum[2]),b=magnitude(t->sum[1],t->sum[3]);
    if(a>t->peak[0])t->peak[0]=a;
    if(b>t->peak[1])t->peak[1]=b;
    unsigned hi=a>b?a:b,lo=a>b?b:a;
    unsigned good=hi>=r->cell && hi*2>3*lo;
    t->bits[k]=((t->bits[k]<<1)|(b>a))&0xffffff;
    t->quality[k]=((t->quality[k]<<1)|good)&0xffffff;
    if(t->count<96 || (t->bits[k]>>16)!=0xd3)return 0;
    unsigned n=0;
    for(unsigned q=t->quality[k];q;q&=q-1)n++;
    return n>=19?link_validate(t->bits[k]):0;
}
static void compare_feed(Comparison *c,const int16_t *p,unsigned n){
    for(unsigned i=0;i<n;i++)if(p[i]>=32760 || p[i]<=-32760)c->near_rail++;
    for(unsigned b=0;b<c->old.bands;b++){
        LinkRx *r=c->old.rx+b;
        for(unsigned i=0;i<n;i++)if(link_mix(r,p[i])){
            series_accept(&c->full,b,long_vote(&c->tone[b],r));
            series_accept(&c->old,b,link_vote(r));
        }
    }
}
