/* Catalogue v2. Stable survey numbers, revised field designations.
 * Nine plans with twenty entries, three with nineteen. */
static int last_species;
int species(void){return last_species;}
static int base_id(int plan){return (plan-1)*20-(plan>10?plan-10:0);}
static int growth;
#ifdef PD_PROOF
static int specimen,filaments;
void proof(int id,int old){specimen=clamp(id,1,237);filaments=old;}
#endif
#include "names.h"
const char *codename(int id,int french){
    return id<1||id>237?"":registry[id-1][!!french];
}
