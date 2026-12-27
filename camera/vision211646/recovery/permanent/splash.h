/* A 320 x 240 viewfinder title. High nibble = run length minus one,
 * low nibble = ink index. Reuse the viewfinder buffer during startup. */
#include "splash_art.h"
static void hunt_splash(void){
    if(!pc_splash(splash_runs,sizeof splash_runs,splash_ink,sizeof splash_ink/sizeof *splash_ink))return;
    reticle(rgb,160,174,1,0);
    reticle(rgb,160,174,0,0xbfe9);
    present();
    display_idle();  /* Sensor rail settling does not service the LCD transfer. */
}
