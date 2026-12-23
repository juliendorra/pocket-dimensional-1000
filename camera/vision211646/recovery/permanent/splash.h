/* A 320 x 240 viewfinder title. High nibble = run length minus one,
 * low nibble = ink index. Reuse the viewfinder buffer during startup. */
#include "splash_art.h"
static void hunt_splash(void){
    unsigned dst=0;
    for(unsigned i=0;i<sizeof splash_runs;i++){
        unsigned run=splash_runs[i],n=1+(run>>4);
        if(n>320*240-dst)return;
        uint16_t ink=splash_ink[run&15];
        while(n--)rgb[dst++]=ink;
        if(!(i&1023))poll();
    }
    if(dst!=320*240)return;
    reticle(rgb,160,174,1,0);
    reticle(rgb,160,174,0,0xbfe9);
    present();
    display_idle();  /* Sensor rail settling does not service the LCD transfer. */
}
