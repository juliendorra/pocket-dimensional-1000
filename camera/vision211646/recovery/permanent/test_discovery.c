/* Host NOR model. Exhaust all byte boundaries without touching a camera. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define PD_DISCOVERY_HOST 1
#define BANK
#define PD_SAVE_AT 0x1f8000u
#define APX_SPI_OVERLAY_TABLE 0x1fc000u
#define APX_SPI_SECTOR 4096
#define APX_SPI_PAGE 256
enum { UNSAVED, FIRST, REPEAT };
static int apx_spi_read(unsigned,void *,size_t);
static int apx_spi_program(unsigned,const void *,size_t);
static int apx_spi_erase_sector(unsigned);
static void apx_maintenance(void){}
#define printf(...) ((void)0)
#include "discovery.h"
#undef printf

static uint8_t flash[2*DID_SECTOR],before[sizeof flash];
static unsigned writes,erases;
static int budget=-1,bad_read;
static uint8_t *at(unsigned addr){
    assert(addr>=DID_BASE && addr<DID_END);
    return flash+(addr-DID_BASE);
}
static int apx_spi_read(unsigned addr,void *dst,size_t n){
    assert(n==DID_SECTOR && !(addr%DID_SECTOR));
    memcpy(dst,at(addr),n);
    if(bad_read>0 && !--bad_read)((uint8_t*)dst)[0]^=1;
    return 0;
}
static int change(uint8_t *where,const uint8_t *src,size_t n){
    for(size_t i=0;i<n;i++){
        if(budget==0)return 1;
        if(budget>0)budget--;
        where[i]=src?src[i]:255;
    }
    return 0;
}
static int apx_spi_program(unsigned addr,const void *page,size_t n){
    assert(n==DID_PAGE && !(addr%DID_PAGE) && did_blank(at(addr),n));
    writes++;
    return change(at(addr),page,n);
}
static int apx_spi_erase_sector(unsigned addr){
    assert(!(addr%DID_SECTOR));
    erases++;
    return change(at(addr),NULL,DID_SECTOR);
}
static void reset(void){
    memset(flash,255,sizeof flash);
    writes=erases=0;
}
static void both(unsigned count){
    assert(discovered_count==count);
    for(int i=0;i<2;i++){
        struct did_bank bank;
        assert(did_read(i,&bank) && bank.valid);
        for(unsigned j=0;j<DID_COUNT;j++)
            assert(!!(bank.bits[j/8]&(1u<<(j%8)))==(j<count));
    }
}
static void cuts(unsigned prior){
    reset();
    for(unsigned i=1;i<=prior;i++)assert(did_save(i)==FIRST);
    memcpy(before,flash,sizeof flash);
    int one=DID_PAGE+(prior==DID_PAGES?DID_SECTOR:0);
    for(int n=0;n<=2*one;n++){
        memcpy(flash,before,sizeof flash);
        budget=n;
        int result=did_save(prior+1);
        assert(result==(n>=one?FIRST:UNSAVED));
        budget=-1;  /* power restored. All state must come from the NOR */
        memset(did_raw,0,sizeof did_raw);
        memset(did_verify,0,sizeof did_verify);
        if(prior)assert(did_save(1)==REPEAT);
        assert(did_save(prior+1)==(n>=one?REPEAT:FIRST));
        both(prior+1);
    }
    printf("Passed %d interruption points after %u discoveries\n",2*one+1,prior);
}
int main(void){
    reset();
    assert(did_save(0)==UNSAVED && did_save(238)==UNSAVED);
    bad_read=2;
    assert(did_save(1)==UNSAVED);
    flash[4096]=0;
    assert(did_save(1)==UNSAVED && !writes && !erases);
    reset();
    for(unsigned id=1;id<=DID_COUNT;id++){
        assert(did_save(id)==FIRST);
        both(id);
        assert(did_save(id)==REPEAT && discovered_count==id);
    }
    assert(writes==474 && erases==28);
    /* A bad CRC must never manufacture discoveries. */
    reset();
    assert(did_save(1)==FIRST);
    flash[8]^=2;
    assert(did_save(1)==REPEAT && writes==3);
    both(1);
    memset(flash+DID_SECTOR,255,DID_SECTOR);
    assert(did_save(1)==REPEAT && writes==4);
    both(1);
    /* Unrelated, individually valid sets are ambiguous. Refuse to erase. */
    reset();
    uint8_t a[DID_BYTES]={1},b[DID_BYTES]={2};
    did_encode(flash,0,0,a);
    did_encode(flash+DID_SECTOR,1,0,b);
    assert(did_save(3)==UNSAVED && !writes && !erases);
    cuts(0);
    cuts(1);
    cuts(16);
    puts("PASS 237 DIDs, repeat suppression, corruption and mirror repair");
}
