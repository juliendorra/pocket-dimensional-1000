/* Catalogue v1. Keep survey numbers and their names stable across upgrades.
 * Nine plans with twenty entries, three with nineteen. */
static int last_species;
int species(void){return last_species;}
static int base_id(int plan){return (plan-1)*20-(plan>10?plan-10:0);}
static int growth;
#ifdef PD_PROOF
static int specimen,filaments;
void proof(int id,int old){specimen=clamp(id,1,237);filaments=old;}
#endif
const char *codename(int id,int french){
    /* All French nouns are masculine. @ is the panel's accented E. */
    static const char *const nouns[2][19]={
        {"BUREAU","MOTH","TENANT","ANNEX","CENSUS","PELICAN","ABSENCE","PARCEL","WITNESS","SIPHON",
         "COURIER","SPOON","DISTRICT","AUDITOR","CORRIDOR","TREATY","GUEST","VOUCHER","CUSTODIAN"},
        {"BUREAU","SPHINX","LOCATAIRE","APPENDICE","CADASTRE","P@LICAN","VIDE","COLIS","T@MOIN","SIPHON",
         "COURSIER","COUVERT","DISTRICT","INSPECTEUR","COULOIR","TRAIT@","CONVIVE","TICKET","GARDIEN"}};
    static const char *const mods[2][13]={
        {"FOLDED","TIDAL","UNCLAIMED","CIVIC","INVERTED","NOCTURNAL","PENDING","ELASTIC","LATENT",
         "TWIN","DISPLACED","HOLLOW","ORBITAL"},
        {"PLI@","COTIDAL","VACANT","CIVIQUE","INVERS@","NOCTURNE","EN ATTENTE","@LASTIQUE","LATENT",
         "DOUBLE","D@CAL@","CREUX","ORBITAL"}};
    static char name[24];
    if(id<1||id>237)return "";
    unsigned n=(id*103u+43u)%247;
    const char *a=nouns[!!french][n%19],*b=mods[!!french][n/19];
    if(!french){const char *swap=a;a=b;b=swap;}
    char *d=name;
    while(*a)*d++=*a++;
    *d++=' ';
    while(*b)*d++=*b++;
    *d=0;
    return name;
}
