/* Emulator-only benchmark. The fixture manifest populates the unused base
 * of emulated DDR. No capture, display or printer code is linked. */
#include <stdio.h>
#include <appotech/soc.h>
#include <appotech/debug.h>
#include <appotech/uart.h>
#include <appotech/usb.h>
#include "probe.c"

void pd_service(void){
    (void)apx_ticks();apx_debug_poll();apx_maintenance();
}
static const uint8_t *image(int i){return (const uint8_t *)0x02000000+i*320*240;}
static void measure(int frame,int id){
    uint32_t t=apx_ticks();
    int found=probe(image(frame),1,160,120,id);
    uint32_t dt=apx_ticks()-t;
    printf("test %d key %d root %d %d ticks %lu\n",frame,found,result[1],result[2],(unsigned long)dt);
    apx_delay_ms(10);
}
int main(void){
    if(!apx_uart_init(115200,6,-1))apx_uart_console_enable(1);
    apx_usb_init();
    printf("cache %u\n",(unsigned)sizeof places);
    measure(0,1);
    measure(1,2);
    /* Populate slots independently. The following two queries pay for
     * the entire search. Normal captures are tested on the host. */
    for(int i=0;i<PLACES;i++){
        forget();
        probe(image(2+i),1,160,120,i+1);
        ((Place *)0x02130000)[i]=places[0];
    }
    for(int i=0;i<PLACES;i++){
        places[i]=((Place *)0x02130000)[i];places[i].used=i+1;
    }
    tick=PLACES;
    measure(1,100);
    measure(15,102);
    measure(14,101);
    printf("end benchmark\n");
    for(;;)pd_service();
}
