/* Vision 211646 cold-boot prototype. BLDR has read the complete stock
 * 994-sector window. No writable storage interface is linked. */
#include <appotech/soc.h>
#include <appotech/clock.h>
#include <appotech/exception.h>
#include <appotech/watchdog.h>
#include <appotech/gpio.h>
#include <stdint.h>
#include <string.h>
#include "boot.h"

extern uint32_t apx_boot_context[6];
extern void apx_app_trampoline_start(const uint32_t *,uint32_t,uint32_t);
void apx_battery_probe(unsigned n){(void)n;}
void apx_debug_poll(void){apx_watchdog_reset();}
#define MAP(off) ((const uint8_t *)(0x02000000u+(off)-0x2200u))
#ifndef META
#define META MAP(0x1f000u)
#define SLOT MAP(0x20000u)
#define SLOT_BYTES 0x5e000u
#endif
#define RUN 0x02180000u
#define EXTRA 0x02220000u
/* Addresses always come from this stage. No addresses accepted from the game. */
static const uint32_t jobs[]={
 6, RUN,0x20000, 0x02200000,0x4000, 0x02210000,0x10000,
 EXTRA,0xc0000, 0x02080000,0x80000, 0x022e0000,0x120000,
 2, RUN,(uint32_t)SLOT,0, EXTRA,0,0
};
static uint32_t crc32(const uint8_t *p,unsigned n){
 uint32_t x=~0u;
 while(n--){
    x^=*p++;
    for(int k=0;k<8;k++)x=(x>>1)^((0u-(x&1u))&0xedb88320u);
    if(!(n&4095))apx_maintenance();
 }
 return ~x;
}
static int valid(const uint32_t *h){
 if(h[0]!=0x31434450u || h[1]!=211646u || h[2]!=1u || h[3]!=PD_CONFIRMED)return 0;
 if(crc32(META,44)!=h[11])return 0;
 unsigned a=h[4],b=h[5];
 if(!a||a>0x20000||!b||b>SLOT_BYTES-a)return 0;
 if(crc32(SLOT,a+b)!=h[6])return 0;
 const char tag[]="PD1000-USB-RAM1";
 for(unsigned i=0;i+sizeof tag<=a+b;i++)
    if(SLOT[i]=='P'&&!memcmp(SLOT+i,tag,sizeof tag))return 1;
 return 0;
}
/* Stock 0204a9dc sets these idle levels before using the printer. GPIO
 * initialization is deliberately after recovery selection. Never energize
 * the head or step the motor. The game's own pst_check still has to pass. */
static void printer_idle(void){
 if(apx_gpio_configure(APX_GPIO_A,1u<<9,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,0) ||
    apx_gpio_configure(APX_GPIO_B,1u<<6,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,0) ||
    (apx_spr_read(0x8004)&64u) || (apx_spr_read(0x8000)&512u))apx_bootrom();
 if(apx_gpio_configure(APX_GPIO_D,1,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,0) ||
    apx_gpio_configure(APX_GPIO_E,3u<<10,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,0) ||
    apx_gpio_configure(APX_GPIO_A,1u<<3,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,0) ||
    apx_gpio_configure(APX_GPIO_B,1u<<5,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,1u<<5))apx_bootrom();
}
static _Noreturn void handoff(const uint32_t *plan){
 printer_idle();
 /* SDK app_launch handoff. This image, table and stack are all below
  * the lowest destination, so no trampoline relocation is needed. */
 apx_exception_restore();
 if(apx_clock_restore())apx_watchdog_reset();
 apx_watchdog_feed();
 apx_app_trampoline_start(plan,apx_boot_context[0],RUN);
 apx_watchdog_reset();
}
#ifdef WEB_DOCK
#include "extended.h"
static int requested;
void request_dock(void){requested=1;}
#endif
int main(void){
 const uint32_t *h=(const uint32_t *)META;
 const uint8_t *source=SLOT;
 unsigned a,b;
#ifdef WEB_DOCK
 /* A manual request never reads game metadata. The independent browser
  * receiver has no program/erase driver. A damaged receiver falls to ROM. */
 if(!requested && h[2]==2u){
    const struct pd_image *image=(const struct pd_image *)META;
    if(load_extended(image))handoff_extended(image);
    requested=1;
 }
 if(requested || pd_route(0,valid(h),PD_CONFIRMED)!=PD_GAME){
    source=MAP(DOCK_AT);
    a=DOCK_A;b=DOCK_B;
    if(!matches(source,a+b,expected_dock))apx_bootrom();
 }else
#else
 if(pd_route(0,valid(h),PD_CONFIRMED)!=PD_GAME)apx_bootrom();
#endif
 {a=h[4];b=h[5];}
 uint32_t plan[sizeof jobs/sizeof jobs[0]];
 memcpy(plan,jobs,sizeof plan);
 plan[15]=(uint32_t)source;plan[16]=a;plan[18]=(uint32_t)source+a;plan[19]=b;
 handoff(plan);
}
