#ifndef PD_SERIES
#define PD_SERIES
#include "link.h"
/* Three different IDs per band. Only correct CRCs with a matching test ID
 * count. A duplicated packet cannot substitute for the next trial. */
typedef struct {LinkRx rx[3]; unsigned mask[3],bands;} Series;
static unsigned series_id(unsigned b,unsigned trial){
    static const unsigned ids[3][3]={{19,87,162},{35,92,181},{49,105,213}};
    return ids[b][trial];
}
static void series_start(Series *s,unsigned rate){
    s->bands=rate==48000?3:2;
    for(unsigned b=0;b<3;b++){
        s->mask[b]=0;
        link_init(&s->rx[b],rate,b);
    }
}
static void series_accept(Series *s,unsigned b,unsigned id){
    if(id)for(unsigned j=0;j<3;j++)
        if(id==series_id(b,j))s->mask[b]|=1u<<j;
}
static inline void series_feed(Series *s,const int16_t *p,unsigned n){
    for(unsigned b=0;b<s->bands;b++)for(unsigned i=0;i<n;i++){
        unsigned id=link_sample(&s->rx[b],p[i]);
        series_accept(s,b,id);
    }
}
static unsigned series_score(const Series *s,unsigned b){
    unsigned m=s->mask[b];
    return (m&1)+((m>>1)&1)+((m>>2)&1);
}
#endif
