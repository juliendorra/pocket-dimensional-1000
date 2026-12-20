/* In-process comparison. Supply distinct test keys so the exact-byte
 * shortcut can never turn a similar frame into a "match". */
#include "hunt.c"
int result[5];
int probe(const uint8_t *image,int s,int x,int y,int id){
    Edge c=anchor(image,s*320,s*240,s*x,s*y,34*s);
    unsigned key=id;
    int band=2;
    reused=0;
    if(!c.strength)return -1;
    int z=locate(image,s,&c,&key,&band,x,y);
    result[0]=key;result[1]=c.x/s;result[2]=c.y/s;result[3]=z;result[4]=reused;
    return key;
}
static Place saved[PLACES];
void snapshot(void){
    for(int i=0;i<PLACES;i++)saved[i]=places[i];
}
void restore(void){
    for(int i=0;i<PLACES;i++)places[i]=saved[i];
}
