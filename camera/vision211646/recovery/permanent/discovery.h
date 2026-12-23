/* Hunt on RC1. Each sector is a journal of complete, monotonically growing
 * DID sets. Never erase the only verified copy, even after an interrupted save. */
#ifndef PD_DISCOVERY_HOST
#include "resources.h"
#endif
enum { DID_COUNT=237, DID_BYTES=30, DID_BASE=0x1fa000, DID_END=0x1fc000,
       DID_PAGE=256, DID_SECTOR=4096, DID_PAGES=DID_SECTOR/DID_PAGE };
_Static_assert(DID_BASE>=PD_SAVE_AT+8192 && DID_END==DID_BASE+2*DID_SECTOR &&
               DID_END<=APX_SPI_OVERLAY_TABLE && DID_PAGE==APX_SPI_PAGE &&
               DID_SECTOR==APX_SPI_SECTOR && DID_BASE%DID_SECTOR==0,"DID banks");

struct did_bank {
    uint8_t bits[DID_BYTES];
    unsigned next,valid;
};
static uint8_t did_raw[DID_SECTOR] BANK, did_verify[DID_SECTOR] BANK;
static uint32_t did_crc(const uint8_t *p,unsigned n){
    uint32_t v=~0u;
    while(n--){
        v^=*p++;
        for(int i=0;i<8;i++)v=(v>>1)^((0u-(v&1u))&0xedb88320u);
    }
    return ~v;
}
static int did_blank(const uint8_t *p,unsigned n){
    while(n--)if(*p++!=255)return 0;
    return 1;
}
static int did_contains(const uint8_t *a,const uint8_t *b){
    for(int i=0;i<DID_BYTES;i++)if((a[i]&b[i])!=b[i])return 0;
    return 1;
}
static void did_encode(uint8_t *p,unsigned bank,unsigned slot,const uint8_t *bits){
    memset(p,255,DID_PAGE);
    memcpy(p,"PDID",4);
    p[4]=1;p[5]=bank;p[6]=slot;p[7]=DID_COUNT;
    memcpy(p+8,bits,DID_BYTES);
    uint32_t crc=did_crc(p,38);
    for(unsigned i=0;i<4;i++)p[38+i]=crc>>(8*i);
    memcpy(p+248,p,8);
}
/* A short programmed prefix, or the end of a tag after a partial erase.
 * Skip these pages. Never count them, and never program a page twice. */
static int did_fragment(const uint8_t *p,const uint8_t *tag){
    for(unsigned n=1;n<8;n++){
        if(!memcmp(p,tag,n)&&did_blank(p+n,DID_PAGE-n))return 1;
        if(!memcmp(p+DID_PAGE-n,tag+8-n,n)&&did_blank(p,DID_PAGE-n))return 1;
    }
    return 0;
}
static int did_read(unsigned bank,struct did_bank *b){
    if(bank>1)return 0;
    unsigned addr=DID_BASE+bank*DID_SECTOR;
    if(apx_spi_read(addr,did_raw,DID_SECTOR)||apx_spi_read(addr,did_verify,DID_SECTOR)||
       memcmp(did_raw,did_verify,DID_SECTOR))return 0;
    memset(b,0,sizeof *b);
    for(unsigned i=0;i<DID_PAGES;i++){
        uint8_t *p=did_raw+i*DID_PAGE;
        if(did_blank(p,DID_PAGE))continue;
        b->next=i+1;
        did_encode(did_verify,bank,i,p+8);
        if(memcmp(p,did_verify,DID_PAGE)){
            if(!did_blank(p+42,206))return 0;
            if(memcmp(p,did_verify,8)&&memcmp(p+248,did_verify,8)&&
               !did_fragment(p,did_verify))return 0; /* foreign data */
            continue;
        }
        if((p[37]&0xe0)||!did_contains(p+8,b->bits))return 0;
        memcpy(b->bits,p+8,DID_BYTES);
        b->valid=1;
    }
    apx_maintenance();
    return 1;
}
/* The older bank is written first. Its peer must contain every previous
 * discovery before recycling a full sector. Verify the whole sector. */
static int did_append(unsigned bank,struct did_bank *b,const uint8_t *bits){
    if(bank>1 || !did_contains(bits,b->bits))return 0;
    unsigned addr=DID_BASE+bank*DID_SECTOR;
    struct did_bank current,peer;
    if(b->next==DID_PAGES){
        if(!did_read(1-bank,&peer)||!did_contains(peer.bits,b->bits)||
           !did_contains(bits,peer.bits)||!peer.valid)return 0;
    }
    if(!did_read(bank,&current)||current.next!=b->next||
       memcmp(current.bits,b->bits,DID_BYTES))return 0;
    if(current.next==DID_PAGES){
        if(apx_spi_erase_sector(addr)||apx_spi_read(addr,did_raw,DID_SECTOR)||
           !did_blank(did_raw,DID_SECTOR))return 0;
        current.next=0;
    }
    unsigned off=current.next*DID_PAGE;
    if(off>=DID_SECTOR||!did_blank(did_raw+off,DID_PAGE))return 0;
    did_encode(did_raw+off,bank,current.next,bits);
    if(apx_spi_program(addr+off,did_raw+off,DID_PAGE)||
       apx_spi_read(addr,did_verify,DID_SECTOR)||memcmp(did_raw,did_verify,DID_SECTOR))return 0;
    return did_read(bank,b)&&!memcmp(b->bits,bits,DID_BYTES);
}
/* Derived only from the accepted snapshot, never a separate NOR counter.
 * Read by the analysis footer only for FIRST or REPEAT. */
static unsigned discovered_count;
static int did_save(unsigned id){
    struct did_bank b[2];
    if(!id||id>DID_COUNT||!did_read(0,b)||!did_read(1,b+1))return UNSAVED;
    unsigned latest=did_contains(b[0].bits,b[1].bits)?0:1;
    if(!did_contains(b[latest].bits,b[1-latest].bits))return UNSAVED;
    uint8_t bits[DID_BYTES];
    memcpy(bits,b[latest].bits,DID_BYTES);
    unsigned byte=(id-1)/8,mask=1u<<((id-1)%8);
    int known=bits[byte]&mask;
    bits[byte]|=mask;
    for(unsigned i=0;i<2;i++){
        unsigned bank=latest^(1-i);
        if(!memcmp(b[bank].bits,bits,DID_BYTES))continue;
        if(!did_append(bank,&b[bank],bits)){
            /* A valid first copy commits the find. Repair a missing mirror on
             * the next analysis, even for an already-known species. */
            if(!known && !i)return UNSAVED;
            printf("PD1000 discovery mirror incomplete\n");
            break;
        }
    }
    discovered_count=0;
    for(unsigned i=0;i<DID_BYTES;i++)
        for(unsigned v=bits[i];v;v&=v-1)discovered_count++;
    return known?REPEAT:FIRST;
}
#ifndef PD_DISCOVERY_HOST
static int did_installed(void){
    struct apx_spi_info info;
    struct pd_image header;
    uint32_t entry;
    apx_spi_get_info(&info);
    return info.jedec==0x856015u && !info.status &&
        !apx_spi_read(0x2618,&entry,4) && entry==0x4000u &&
        !apx_spi_read(PD_META_AT,&header,sizeof header) &&
        header.magic==0x31434450u && header.board==211646 &&
        header.version==2 && header.state==3 && pd_sizes_valid(&header) &&
        header.header_crc==did_crc((const uint8_t *)&header,52) &&
        !memcmp(header.build,APX_BUILD_ID,16);
}
static int remember_family(unsigned id){
    display_idle();
    int result=UNSAVED;
    if(!apx_spi_init() && did_installed())result=did_save(id);
    apx_spi_shutdown();
    return result;
}
#endif
