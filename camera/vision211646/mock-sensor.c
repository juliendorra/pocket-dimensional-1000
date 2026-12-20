/* Host-only contract test, linked instead of soc.c. This models the happy
 * path and explicit faults, not the physical timing or electrical bus. */
#define spr_read real_read
#define spr_write real_write
#include <soc.c>
#undef spr_read
#undef spr_write
#include <stdlib.h>

static int dma_frames,commands,camera_done;
uint32_t spr_read(uint32_t s){
    if(s==0x90a4)return 1; /* transaction done, byte acknowledged */
    if(s==0x9098)return getenv("PD_UNKNOWN")?0x00:0x39;
    if(s==0xb00c)return camera_done?2:0;
    if(s==0xb018&&camera_done)return 0;
    if(s==0x8004&&getenv("PD_SUPPLY"))return real_read(s)|0x40;
    return real_read(s);
}
static void check(int ok,const char *why){
    if(!ok){fprintf(stderr,"Board contract failed: %s\n",why);exit(5);}
}
void spr_write(uint32_t s,uint32_t v){
    if(s==0x8004)check(!(v&0x40),"PB6 supply enabled");
    if(s==0x800c||s==0x804c||s==0x810c)check(!((v^real_read(s))&1),"PD0 changed");
    if(s==0x8010||s==0x8050||s==0x8110)check(!((v^real_read(s))&0x8000),"PE15 changed");
    if(s==0x909c){
        check(!getenv("PD_SUPPLY"),"sensor bus active with PB6 high");
        commands++;
    }
    if(s==0xb00c)camera_done=0;
    if(s==0xb018&&(v&(1u<<18))){
        check(!getenv("PD_UNKNOWN")&&!getenv("PD_SUPPLY"),"DMA after failed probe");
        check(commands>=3+349*3,"incomplete setup");
        check((real_read(0x884c)&0x1f00)==0xb00&&real_read(0x9090)==143,"clock divider");
        check(real_read(0xb180)==((240<<16)|320)&&real_read(0xb068)==320,"scaled frame geometry");
        uint32_t y=real_read(0xb060)-DDR_BASE,vu=real_read(0xb064)-DDR_BASE;
        check(y<=DDR_SIZE-115200&&vu==y+76800&&!(y&31),"NV21 bounds");
        memcpy(ddr+y,ddr,76800);
        memset(ddr+vu,128,38400);
        camera_done=1;dma_frames++;
    }
    real_write(s,v);
}
int check_frames(void){
    if(getenv("PD_UNKNOWN")||getenv("PD_SUPPLY")){
        check(!dma_frames,"unexpected frames");
        check(commands==(getenv("PD_SUPPLY")?0:3),"wrong probe termination");
        return 0;
    }
    check(dma_frames>=2,"missing continuous acquisition");
    fprintf(stderr,"Mock sensor supplied %d frames\n",dma_frames);
    return 1;
}
