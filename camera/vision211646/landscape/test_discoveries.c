/* Host fault injection. No USB, hardware, or output image. */
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#define PD_HOST 1
static uint8_t nor[2097152],base[4096];
static int budget,writes;
static void apx_maintenance(void){}
static int apx_spi_read(unsigned a,void *buf,unsigned n){
    assert(a+n<=sizeof nor);memcpy(buf,nor+a,n);return 0;
}
static int apx_spi_program(unsigned a,const void *buf,unsigned n){
    assert(a>=0x1f8200 && a+n<=0x1f9000 && n==7 && (a%256)+n<=256);
    writes++;
    for(unsigned i=0;i<n;i++){
        if(!budget--)return 1;
        assert(nor[a+i]==255);
        nor[a+i]=((const uint8_t *)buf)[i];
    }
    return 0;
}
#include "discoveries.h"
int main(int argc,char **argv){
    assert(argc==2);
    FILE *f=fopen(argv[1],"rb");assert(f&&fread(nor,1,sizeof nor,f)==sizeof nor);fclose(f);
    assert(stock_match()&&read_settings()&&blank(prior+512,3584));
    nor[1]^=1;assert(!stock_match());nor[1]^=1;
    nor[SETTINGS+4]^=1;assert(!read_settings());nor[SETTINGS+4]^=1;
    nor[SETTINGS+888]=1;assert(!read_settings());nor[SETTINGS+888]=255;
    assert(read_settings());memcpy(base,prior,SECTOR);
#ifdef PD_PROBE
    assert(!write_pair(1)&&!writes);
    for(int cut=0;cut<=14;cut++){
        memcpy(nor+SETTINGS,base,SECTOR);assert(read_settings());
        budget=cut;assert(write_pair(0)==(cut==14));
        assert(read_settings()&&markers()==(cut==14?3:cut>=7?1:0));
        assert(!memcmp(base,prior,512));
    }
#else
    assert(!write_pair(1)&&!writes);
    for(int b=0;b<2;b++)codeword(nor+SETTINGS+slot(b,0),b,0);
    assert(read_settings()&&markers()==3);
    assert(!write_pair(0)&&!write_pair(238)&&!writes);
    for(unsigned id=1;id<=FAMILIES;id++){
        memcpy(base,nor+SETTINGS,SECTOR);
        for(int cut=0;cut<=14;cut++){
            memcpy(nor+SETTINGS,base,SECTOR);assert(read_settings()&&!found_id(id));
            budget=cut;assert(write_pair(id)==(cut==14));
            assert(read_settings()&&found_id(id)==(cut>=7));
            assert(!memcmp(base,prior,512));
            for(unsigned k=1;k<id;k++)assert(found_id(k));
            budget=14;assert(write_pair(id)&&read_settings()&&found_id(id));
            writes=0;assert(write_pair(id)&&!writes);
        }
    }
    for(unsigned id=1;id<=FAMILIES;id++)assert(record(0,id)==1&&record(1,id)==1);
    memset(nor+SETTINGS+512,255,1792);
    assert(read_settings()&&markers()==2);
    for(unsigned id=1;id<=FAMILIES;id++)assert(found_id(id));
#endif
    puts("All byte cuts and bounds passed");
}
