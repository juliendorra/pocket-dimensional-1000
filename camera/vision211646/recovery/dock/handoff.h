/* Use the pinned SDK's position-independent app_launch trampoline. Its
 * scratch (0x02000000..0x0207ffff) never overlaps the application. */
#include <appotech/exception.h>
extern uint32_t apx_boot_context[6];
extern unsigned char apx_app_trampoline_start[],apx_app_trampoline_end[];
extern const char *dock_name(void);
extern const unsigned *dock_sizes(void);
extern uint8_t dock_image[];
static void launch_game(void){
    const unsigned *s=dock_sizes();
    if(!s)return;
    const unsigned a=s[0],b=s[1],c=s[2];
    const uint32_t jobs[]={
      6,0x02180000,0x20000,0x02200000,0x4000,0x02210000,0x10000,
      0x02220000,0xc0000,0x02080000,0x80000,0x022e0000+c,0x120000-c,
      2,0x02180000,0x02000000,a,0x02220000,0x02000000+a,b
    };
    unsigned len=apx_app_trampoline_end-apx_app_trampoline_start;
    if(len>4096 || a+b>0x7e000 || (uintptr_t)dock_image!=0x022e0000)return;
    printf("DOCK START %s\n",dock_name());
    display_idle();
    apx_watchdog_stop();
    apx_exception_restore();
    apx_buttons_shutdown();apx_display_shutdown();apx_uart_shutdown();
    apx_spr_write(0xa004,apx_spr_read(0xa004)&~0x40u);
    apx_delay_ms(100);
    memcpy((void *)0x02000000,dock_image+40,a+b);
    if(c)memmove(dock_image,dock_image+40+a+b,c);
    memcpy((void *)0x0207e000,jobs,sizeof jobs);
    memcpy((void *)0x0207f000,apx_app_trampoline_start,len);
    apx_cache_flush_range(dock_image,dock_image+c);
    apx_cache_flush_range((void *)0x02000000,(void *)0x02080000);
    if(apx_clock_restore())apx_watchdog_reset();
    if(apx_spr_read(0x2000)&1){
        apx_spr_write(0x2000,apx_spr_read(0x2000)&~1u);
        apx_spr_write(0x2008,0);
        apx_spr_write(0x2000,apx_spr_read(0x2000)|1u);
    }
    void (*jump)(const void *,uint32_t,uint32_t)=(void (*)(const void *,uint32_t,uint32_t))0x0207f000;
    jump((void *)0x0207e000,apx_boot_context[0],0x02180000);
    for(;;){}
}
