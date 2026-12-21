/* Vision 211646 stock "ir" table 0x02078864, open 0x02002540,
 * ioctl 0x02002894. Bank B, mask 1, active high output latch.
 * Only claim PB0 after a deliberate press. Never light it during a job. */
#include <appotech/gpio.h>
static int lamp_on;
static uint32_t lamp_start;
static void lamp_off(void){
    if(!lamp_on)return;
    apx_gpio_write(APX_GPIO_B,1u,0);
    lamp_on=0;
    printf("PD1000 lamp off\n");
}
static void lamp_check(void){
    if(lamp_on && apx_ticks()-lamp_start>=30u*TICKS_PER_S)lamp_off();
}
static void lamp_toggle(void){
    if(lamp_on){lamp_off();return;}
    if(pst_supply_high()||pst_strobe_reads_high()||pst_phases_now())return;
    if(apx_gpio_configure(APX_GPIO_B,1u,APX_GPIO_OUTPUT,APX_GPIO_FLOATING,0))return;
    lamp_start=apx_ticks();
    if(!apx_gpio_write(APX_GPIO_B,1u,1u)){
        lamp_on=1;
        printf("PD1000 lamp on\n");
    }
}
