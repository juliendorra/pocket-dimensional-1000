/* One screen, no USB server. The diagnostic build omits write-enable,
 * program and erase, including the SDK's flash command dispatcher. */
#include <appotech/spi.h>
#define SECTOR 4096
#define SETTINGS 0x1f8000
static uint8_t sample[SECTOR] __attribute__((section(".jpeg_buffer"),aligned(32)));
static uint8_t repeat[SECTOR] __attribute__((section(".jpeg_buffer"),aligned(32)));
static void fingerprint(unsigned row,const char *label,unsigned start,unsigned end,uint32_t expected){
    uint32_t h=2166136261u;
    for(unsigned a=start;a<end;a+=SECTOR){
        unsigned n=end-a<SECTOR?end-a:SECTOR;
        int e=apx_spi_read(a,sample,n);
        if(e){screen_line(row,"%s ERR %d AT %06lx",label,e,(unsigned long)a);return;}
        for(unsigned j=0;j<n;j++)h=(h^sample[j])*16777619u;
        apx_maintenance();
    }
    screen_line(row,"%-6s %08lx %s",label,(unsigned long)h,h==expected?"OK":"DIFF");
}
static uint32_t little(unsigned i){
    return sample[i]|((uint32_t)sample[i+1]<<8)|((uint32_t)sample[i+2]<<16)|((uint32_t)sample[i+3]<<24);
}
static void settings_test(void){
    int a=apx_spi_read(SETTINGS,sample,SECTOR);
    int b=apx_spi_read(SETTINGS,repeat,SECTOR);
    int same=!a&&!b&&!memcmp(sample,repeat,SECTOR);
    screen_line(6,"DMA %d %d  %s",a,b,a||b?"ERROR":same?"STABLE":"UNSTABLE");
    int e=0;
    for(int i=0;i<SECTOR&&!e;i+=16){
        e=apx_spi_read(SETTINGS+i,repeat+i,16);
        if(!(i%256))apx_maintenance();
    }
    if(e){screen_line(7,"BYTE READ ERROR %d",e);return;}
    screen_line(7,"BYTE READ %s",a?"OK":memcmp(sample,repeat,SECTOR)?"DIFF FROM DMA":"MATCHES DMA");
    memcpy(sample,repeat,SECTOR);
    uint32_t sum=0,stored=little(508);
    unsigned used=0,first=0;
    for(unsigned i=0;i<508;i+=4)sum+=little(i);
    for(unsigned i=512;i<SECTOR;i++)if(sample[i]!=255){if(!used)first=SETTINGS+i;used++;}
    screen_line(8,"SUM    %08lx %s",(unsigned long)sum,!sum?"ZERO":sum==stored?"OK":"DIFF");
    screen_line(9,"STORED %08lx",(unsigned long)stored);
    screen_line(10,"TAIL   %u BYTES USED",used);
    if(used)screen_line(11,"FIRST  %06lx",(unsigned long)first);
}
static void probe(void){
    if(apx_display_status()!=APX_DISPLAY_READY)for(;;)poll();
    screen_clear();
    screen_line(0,"PD1000  READ ONLY  V3");
    screen_line(1,"READING...");
    screen_show();
    int e=apx_spi_init();
    struct apx_spi_info info;
    apx_spi_get_info(&info);
    screen_line(1,"SPI %d ID %06lx SR %02x",e,(unsigned long)info.jedec,info.status);
    int stable=!e;
    for(int i=1;i<3 && stable;i++){
        struct apx_spi_info next;
        apx_spi_shutdown();
        e=apx_spi_init();
        apx_spi_get_info(&next);
        stable=!e && next.jedec==info.jedec;
    }
    if(stable){
        screen_line(13,"ID STABLE X3");
        fingerprint(2,"PREFIX",0,0x7e600,0xd110cb1fu);
        fingerprint(3,"BOOT",0,0x2200,0xb25da12du);
        fingerprint(4,"APP",0x2200,0x7e600,0x43764dc7u);
        fingerprint(5,"SAVER",0x5258,0x5590,0xabd505e6u);
        settings_test();
    }
    apx_spi_shutdown();
    if(!stable)screen_line(2,"ID CHECK FAILED");
    screen_line(12,stable?"READ ONLY - DONE":"READ ONLY - BLOCKED");
    screen_line(14,"POWER 3S TO TURN OFF");
    screen_show();
    unsigned since=ms_now();
    for(;;){
        poll();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if(keys.state!=APX_BUTTON_POWER)since=ms_now();
        else if(ms_now()-since>=POWER_OFF_MS)apx_power_off();
    }
}
