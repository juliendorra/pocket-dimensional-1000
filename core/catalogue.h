/* Catalogue v2. Stable survey numbers, revised field designations.
 * Nine plans with twenty entries, three with nineteen. */
static int last_species;
int species(void){return last_species;}
static int base_id(int plan){return (plan-1)*20-(plan>10?plan-10:0);}
/* 0 relief, 1 the original filament anatomy, 2 relief with filament fans.
 * Relative indices within each division are fixed, independent of framing. */
int material(int id){
    static const unsigned char variants[12][4]={
        { 7, 0,11,17},{12, 3, 9,16},{ 2, 1,13,19},{ 8, 0, 6,14},
        {13, 3,10,17},{ 6, 1,12,16},{17, 4, 8,12},{ 3, 0, 8,16},
        {11, 3, 7,18},{ 7, 2,10,14},{12, 0, 6,17},{ 2, 5,11,15}
    };
    if(id<1||id>237)return -1;
    int plan=id<=180?(id-1)/20:9+(id-181)/19;
    int v=id-1-base_id(plan+1);
    const unsigned char *map=variants[plan];
    return v==map[0]?1:(v==map[1]||v==map[2]||v==map[3])?2:0;
}
static int growth;
#ifdef PD_PROOF
static int specimen,filaments;
void proof(int id,int old){specimen=clamp(id,1,237);filaments=old;}
#endif
#include "names.h"
const char *codename(int id,int french){
    return id<1||id>237?"":registry[id-1][!!french];
}
