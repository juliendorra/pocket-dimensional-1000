/* Shared by the settings probe and the opt-in game. No erase operation.
 * Two 7-page banks after the factory's two pages in its ONE erase sector. */
#ifndef PD_HOST
#include <appotech/spi.h>
#define STORAGE __attribute__((section(".jpeg_buffer"),aligned(32)))
#else
#define STORAGE
#endif
enum { SETTINGS=0x1f8000, SECTOR=4096, RECORD=7, FAMILIES=237 };
static uint8_t prior[SECTOR] STORAGE, check[SECTOR] STORAGE;
static unsigned slot(unsigned bank,unsigned id){
    return 512+1792*bank+256*(id/34)+RECORD*(id%34);
}
static void codeword(uint8_t *p,unsigned b,unsigned id){
    p[0]='P';p[1]='D';p[2]=0x10+b;p[3]=id;p[4]=255-id;p[5]=0xa5;p[6]=0x5a;
}
static int blank(const uint8_t *p,unsigned len){
    while(len--)if(*p++!=255)return 0;
    return 1;
}
/* 1 = complete, 0 = erased, -1 = interrupted prefix, -2 = unknown */
static int record(unsigned b,unsigned id){
    const uint8_t *p=prior+slot(b,id);
    uint8_t word[RECORD];codeword(word,b,id);
    if(!memcmp(p,word,RECORD))return 1;
    if(blank(p,RECORD))return 0;
    for(unsigned i=1;i<RECORD;i++)
        if(!memcmp(p,word,i)&&blank(p+i,RECORD-i))return -1;
    return -2;
}
static int valid_settings(void){
    uint32_t sum=0;
    for(unsigned i=0;i<512;i+=4){
        uint32_t word=0;
        for(int j=3;j>=0;j--)word=(word<<8)|prior[i+j];
        if(i==508)return sum==word && sum!=0;
        sum+=word;
    }
    return 0;
}
static int read_settings(void){
    if(apx_spi_read(SETTINGS,prior,SECTOR)||!valid_settings()||
       apx_spi_read(SETTINGS,check,SECTOR)||memcmp(prior,check,SECTOR))return 0;
    for(unsigned b=0;b<2;b++){
        for(unsigned page=0;page<7;page++)
            if(!blank(prior+slot(b,page*34)+34*RECORD,18))return 0;
        for(unsigned id=0;id<=FAMILIES;id++)if(record(b,id)==-2)return 0;
    }
    return 1;
}
static int stock_match(void){
    uint32_t hash=2166136261u;
    for(unsigned a=0;a<0x7e600;a+=SECTOR){
        unsigned n=0x7e600-a;
        if(n>SECTOR)n=SECTOR;
        if(apx_spi_read(a,check,n))return 0;
        for(unsigned i=0;i<n;i++)hash=(hash^check[i])*16777619u;
        apx_maintenance();
    }
    return hash==0xd110cb1fu;
}
static int markers(void){return (record(0,0)==1)+2*(record(1,0)==1);}
static int found_id(unsigned id){return record(0,id)==1||record(1,id)==1;}
static int write_pair(unsigned id){
#ifdef PD_PROBE
    if(id!=0)return 0;
    for(unsigned i=1;i<=FAMILIES;i++)if(record(0,i)||record(1,i))return 0;
#else
    if(id<1||id>FAMILIES||markers()!=3)return 0;
#endif
    for(unsigned b=0;b<2;b++){
        if(record(b,id)==1)continue;
        /* Never reprogram an interrupted slot. Leave it for inspection. */
        if(record(b,id)<0)continue;
        unsigned off=slot(b,id);
        if(off<512||off>SECTOR-RECORD||!blank(prior+off,RECORD))return 0;
        codeword(prior+off,b,id);
        if(apx_spi_program(SETTINGS+off,prior+off,RECORD)||
           apx_spi_read(SETTINGS,check,SECTOR)||memcmp(prior,check,SECTOR))return 0;
    }
    return found_id(id);
}
