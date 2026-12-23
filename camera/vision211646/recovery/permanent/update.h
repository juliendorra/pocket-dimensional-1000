/* V2 flash updater. Called only after exact transfer + release, press, release
 * on the device. Host commands cannot specify NOR addresses or request a write. */
#include "resources.h"
#include <appotech/watchdog.h>
#define PD_MAX (PD_CAPACITY+56u)
#define SPLIT 0x100000u
static uint8_t front[SPLIT] __attribute__((section(".jpeg_buffer"),aligned(32)));
/* Between the low DMA/boot scratch and the runtime bank. A fixed linker
 * reservation is checked by the updater build. No DMA into either buffer. */
#define BACK_BASE 0x020a0000u
_Static_assert(BACK_BASE+PD_MAX-SPLIT<=0x0217fff0u,"staging bank");
static uint8_t *at(unsigned pos){
    return pos<SPLIT ? front+pos : (uint8_t *)(BACK_BASE+(pos-SPLIT));
}
static void move_chunk(unsigned pos,void *block,unsigned len,int receive){
    unsigned first=pos<SPLIT && len>SPLIT-pos ? SPLIT-pos : len;
    uint8_t *a=block;
    if(receive)memcpy(at(pos),a,first);
    else memcpy(a,at(pos),first);
    if(first<len)move_chunk(pos+first,a+first,len-first,receive);
}
static uint8_t page[256], readback[4096];
static struct pd_image image;
static unsigned staged;
static uint8_t locked;
static uint32_t fingerprint[2];
#include "fingerprint.h"
static int check_package(unsigned n){
    if(n<=sizeof image || n>PD_MAX)return 0;
    memcpy(&image,front,sizeof image);
    if(image.magic!=0x31434450u || image.board!=211646 || image.version!=2 ||
       image.state!=3 || !pd_sizes_valid(&image) ||
       n!=sizeof image+image.code+image.data+image.media+image.resources ||
       ~pd_feed(~0u,front,52)!=image.header_crc)return 0;
    for(unsigned i=0;i<16;i++){
        unsigned ch=image.build[i];
        if(!(ch>='0'&&ch<='9')&&!(ch>='a'&&ch<='f'))return 0;
    }
    const char marker[]="PD1000-USB-RAM1";
    int tag=0,id=0;
    for(unsigned i=0;i+16<=image.code;i++){
        const uint8_t *s=front+sizeof image+i;
        if(!memcmp(s,marker,16))tag=1;
        if(!memcmp(s,image.build,16))id=1;
        if(tag&&id)break;
    }
    if(!tag || !id)return 0;
    uint32_t crc=~0u;
    for(unsigned i=sizeof image;i<n;){
        unsigned len=n-i<4096?n-i:4096;
        move_chunk(i,readback,len,0);
        crc=pd_feed(crc,readback,len);
        i+=len;
        apx_maintenance();
    }
    if(~crc!=image.body_crc)return 0;
    package_hash(n,fingerprint);
    return 1;
}
int pd_review(uint32_t *hash,char *id){
    if(!locked || !check_package(staged))return 0;
    memcpy(hash,fingerprint,8);
    memcpy(id,image.build,16);
    return 1;
}
static int blank_sector(unsigned address){
    if(address<PD_META_AT || address>=PD_SAVE_AT || address%4096)return 0;
    if(apx_spi_erase_sector(address)||apx_spi_read(address,readback,4096))return 0;
    for(unsigned i=0;i<4096;i++)if(readback[i]!=255)return 0;
    return 1;
}
static int write_checked(unsigned address,const void *data,unsigned len){
    if(address<PD_META_AT || address>=PD_SAVE_AT || len>PD_SAVE_AT-address ||
       address%256 || !len || len>256)return 0;
    return !apx_spi_program(address,data,len) && !apx_spi_read(address,readback,len)
        && !memcmp(readback,data,len);
}
static int replace_game(void){
    struct apx_spi_info info;
    apx_spi_get_info(&info);
    uint32_t word;
    if(info.jedec!=0x856015u || info.status!=0 ||
       apx_spi_read(0x2618,&word,4) || word!=0x4000u)return 0;
    /* Only the game record and game payload can be erased. The commit
     * is the first 56 bytes of an erased page, programmed exactly once. */
    if(!blank_sector(PD_META_AT))return 0;
    unsigned n=staged-sizeof image;
    for(unsigned i=0;i<n;i+=256){
        unsigned len=n-i<256?n-i:256;
        if(!(i%4096) && !blank_sector(PD_SLOT_AT+i))return 0;
        move_chunk(sizeof image+i,page,len,0);
        if(!write_checked(PD_SLOT_AT+i,page,len))return 0;
        apx_maintenance();
    }
    /* Independent second pass catches later corruption and address aliasing. */
    uint32_t crc=~0u;
    for(unsigned i=0;i<n;i+=4096){
        unsigned len=n-i<4096?n-i:4096;
        if(apx_spi_read(PD_SLOT_AT+i,readback,len))return 0;
        crc=pd_feed(crc,readback,len);
        apx_maintenance();
    }
    return ~crc==image.body_crc && write_checked(PD_META_AT,&image,sizeof image);
}
int pd_commit(const uint32_t *approved){
    if(!locked || !check_package(staged) || memcmp(approved,fingerprint,8))return 0;
    if(apx_spi_init())return 0;
    int ok=replace_game();
    apx_spi_shutdown();
    return ok;
}
