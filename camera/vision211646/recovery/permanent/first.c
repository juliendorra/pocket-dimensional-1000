/* One-time RAM installer. No USB write command, no game and no settings.
 * This is the only program allowed to change the factory application entry.
 * Never erase its sector. A power cut here may require an external programmer. */
#include <appotech/spi.h>
#include "bundle.h"
#define START 0x12000u
#define END 0x26000u
#define ENTRY 0x2618u
static uint8_t before[END-START] __attribute__((section(".jpeg_buffer"),aligned(32)));
static uint8_t sector[4096],verify[4096];
static uint32_t checks[512];
static uint32_t tab[256];
static uint32_t sum(const uint8_t *p,unsigned n){
    uint32_t crc=~0u;
    while(n--)crc=(crc>>8)^tab[(crc^*p++)&255];
    return ~crc;
}
static void expected(unsigned base){
    memcpy(sector,before+(base-START),4096);
    for(unsigned j=0;j<2;j++){
        unsigned a=patches[j].start,b=a+patches[j].len;
        unsigned l=a>base?a:base,r=b<base+4096?b:base+4096;
        if(l<r)memcpy(sector+l-base,patches[j].bytes+(l-a),r-l);
    }
}
static int scan(void){
    for(unsigned i=0;i<256;i++){
        uint32_t x=i;
        for(int k=0;k<8;k++)x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        tab[i]=x;
    }
    for(unsigned pos=0;pos<0x200000;pos+=4096){
        if(apx_spi_read(pos,sector,4096)||apx_spi_read(pos,verify,4096)||memcmp(sector,verify,4096))return 0;
        checks[pos/4096]=sum(sector,4096);
        if(pos<0x1f8000 && checks[pos/4096]!=stock_crc[pos/4096])return 0;
        if(pos>=START && pos<END)memcpy(before+(pos-START),sector,4096);
        apx_maintenance();
    }
    for(unsigned pos=START;pos<END;pos+=4096){
        expected(pos);
        if(sum(sector,4096)!=target_crc[(pos-START)/4096])return 0;
    }
    return 1;
}
static int same(unsigned pos,const uint8_t *src){
    return !apx_spi_read(pos,verify,4096) && !memcmp(verify,src,4096);
}
static int replace(unsigned pos,const uint8_t *src){
    if(pos<START || pos>=END || pos%4096 || apx_spi_erase_sector(pos))return 0;
    if(apx_spi_read(pos,verify,4096))return 0;
    for(unsigned i=0;i<4096;i++)if(verify[i]!=255)return 0;
    for(unsigned i=0;i<4096;i+=256){
        if(apx_spi_program(pos+i,src+i,256))return 0;
        apx_maintenance();
    }
    return same(pos,src);
}
static int check_all(int patched,int active){
    for(unsigned pos=0;pos<0x200000;pos+=4096){
        if(patched && pos>=START && pos<END){
            expected(pos);
            if(!same(pos,sector))return 0;
        }else{
            uint32_t ref=active && pos==0x2000 ? ENTRY_CRC : checks[pos/4096];
            if(apx_spi_read(pos,verify,4096)||sum(verify,4096)!=ref)return 0;
        }
        apx_maintenance();
    }
    return 1;
}
static const char *install(void){
    unsigned touched=START;
    if(!check_all(0,0))return "BLOCKED";
    while(touched<END){
        unsigned pos=touched;
        expected(pos);
        touched+=4096;
        if(!replace(pos,sector))goto restore;
    }
    if(!check_all(1,0))goto restore;
    /* Activation is a separate, four-byte page program on a previously
     * programmed page. This is not guaranteed atomic or qualified on silicon. */
    const uint32_t old=0xd7e14ffc,branch=0x4000;
    uint32_t word;
    if(apx_spi_read(ENTRY,&word,4) || word!=old || (word&branch)!=branch)goto restore;
    if(apx_spi_program(ENTRY,&branch,4) || !check_all(1,1))return "ENTRY ERROR";
    return "INSTALLED";
restore:
    for(unsigned pos=START;pos<touched;pos+=4096){
        const uint8_t *src=before+(pos-START);
        if(!same(pos,src) && !replace(pos,src))return "RESTORE ERROR";
    }
    return check_all(0,0)?"STOCK RESTORED":"RESTORE ERROR";
}
static int show(const char *state,const char *action){
    printf("FIRST %s\n",state);
    screen_clear();
    screen_line(0,"PD1000  FIRST INSTALL");
    screen_line(1,"211646  856015");
    screen_line(4,"%s",state);
    screen_line(6,"%s",action);
    screen_line(9,"PERMANENT CHANGE");
    screen_line(10,"POWER LOSS CAN BRICK");
    screen_line(12,"KEEP POWER CONNECTED");
    unsigned frame=apx_display_dma_transfers();
    screen_show();
    return frame!=apx_display_dma_transfers() && !apx_display_timeouts() &&
           apx_display_status()==APX_DISPLAY_READY;
}
static int gesture(unsigned button){
    int arm=0;
    uint32_t end=apx_ticks()+90*TICKS_PER_S;
    while(!apx_deadline_expired(end)){
        poll();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if(keys.state==APX_BUTTON_EXIT || keys.state==APX_BUTTON_POWER)return 0;
        if(!keys.state && arm==2)return 1;
        if(!keys.state)arm=1;
        else if(arm==1 && keys.state==button)arm=2;
        else if(keys.state!=button)arm=0;
    }
    return 0;
}
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();apx_buttons_init();apx_display_init();
    const char *result="BLOCKED";
    uint32_t end=apx_ticks()+4*TICKS_PER_S;
    while(apx_display_status()!=APX_DISPLAY_READY && !apx_deadline_expired(end))poll();
    if(apx_display_status()!=APX_DISPLAY_READY || apx_display_set_rotation(APX_DISPLAY_ROTATE_0) ||
       apx_display_set_te_sync(1) || !show("READ ONLY","CHECKING STOCK"))goto done;
    if(apx_spi_init())goto done;
    struct apx_spi_info info;
    apx_spi_get_info(&info);
    if(info.jedec!=0x856015 || info.status!=0 || !scan())goto done;
    result="CANCELLED";
    if(!show("STOCK OK  NO WRITES","PRINT TO ARM  BACK EXIT") ||
       !gesture(APX_BUTTON_PRINT) || !show("ERASE STOCK APP","SHUTTER YES  BACK EXIT") ||
       !gesture(APX_BUTTON_SHUTTER) || !show("INSTALLING","DO NOT DISCONNECT"))goto done;
    result=install();
done:
    int failure=strstr(result,"ERROR")!=NULL;
    uint8_t status=0;
    int rescue=failure && !apx_spi_status(&status) && !(status&1u);
    apx_spi_shutdown();
    show(result,rescue?"BACK 3S TO USB ROM":failure?"STOP  KEEP POWER ON":"POWER 3S TO TURN OFF");
    uint32_t since=apx_ticks();
    for(;;){
        poll();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        if((failure && !rescue) || keys.state!=(failure?APX_BUTTON_EXIT:APX_BUTTON_POWER))since=apx_ticks();
        else if(apx_ticks()-since>=3*TICKS_PER_S){
            if(rescue)apx_bootrom();
            apx_power_off();
        }
    }
}
