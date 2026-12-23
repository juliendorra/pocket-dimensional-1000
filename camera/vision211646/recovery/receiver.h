/* PD1000 USB transfer rehearsal. No flash, executable buffer, addresses or jump.
 * APXD op 16. Wire commands are offsets in this protocol, never memory.
 * This module is compiled into both the experimental game and the offline test. */
#include <stdint.h>
#define PD_MAX (1024u*1024u)
#define PD_BOARD 211646u
#define PD_VERSION 1u
#define PD_REPLY 40u
static uint32_t cookie, cursor, total, expected_crc, checksum;
static uint32_t report;
uint32_t pd_report(void){return report;}
static const char capability[]="PD1000-USB-RAM1";
static void pd_cancel(void){report=0;cookie=cursor=total=expected_crc=checksum=0;}
static uint32_t pd_get(const uint8_t *p){
    return p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static void pd_put(uint8_t *p,uint32_t v){
    for(int i=0;i<4;i++){p[i]=(uint8_t)v;v>>=8;}
}
static uint32_t pd_feed(uint32_t c,const uint8_t *p,unsigned n){
    while(n--){
        c^=*p++;
        for(int i=0;i<8;i++)c=(c>>1)^((0u-(c&1u))&0xedb88320u);
    }
    return c;
}
__attribute__((noinline,used))
uint32_t pd_receiver(uint32_t cmd,const uint8_t *p,uint32_t n,uint8_t *out){
    if(n<4||n>4096)goto fail;
    uint32_t challenge=pd_get(p);
    if(!challenge)goto fail;
    if(cmd==1 && n==4){
        pd_cancel();
        cookie=challenge;
    }else if(challenge!=cookie)goto fail;
    else if(cmd==2 && n==16 && !total){
        if(pd_get(p+4)!=PD_BOARD)goto fail;
        total=pd_get(p+8);
        if(!total||total>PD_MAX)goto fail;
        expected_crc=pd_get(p+12);
        checksum=~0u;
    }else if(cmd==3 && n>8 && total){
        if(pd_get(p+4)!=cursor||n-8>total-cursor)goto fail;
        checksum=pd_feed(checksum,p+8,n-8);
        cursor+=n-8;
    }else if(cmd==4 && n==4 && total){
        if(cursor!=total||~checksum!=expected_crc)goto fail;
    }else goto fail;
    for(unsigned i=0;i<16;i++)out[i]=capability[i];
    pd_put(out+16,PD_BOARD);pd_put(out+20,PD_VERSION);
    pd_put(out+24,cookie);pd_put(out+28,cursor);
    pd_put(out+32,~checksum);pd_put(out+36,cmd);
    if(cmd==4){pd_cancel();report=2;}
    else if(cmd>=2)report=1;
    return 0;
fail:
    pd_cancel();report=3;
    return 1;
}
