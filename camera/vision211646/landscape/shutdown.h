/* Display only. The regular preview loop still services capture and USB.
 * Count from the first debounced POWER sample, never from a previous key. */
static unsigned power_step;
static uint32_t power_start;
static int shutdown_hold(uint32_t key, uint32_t now, unsigned bg, unsigned fg, unsigned accent){
    if(key!=APX_BUTTON_POWER)return 0;
    if(!power_step)power_start=now;
    unsigned elapsed=now-power_start;
    if(elapsed>POWER_OFF_MS)elapsed=POWER_OFF_MS;
    unsigned step=elapsed*30u/POWER_OFF_MS;
    if(power_step!=step+1){
        power_step=step+1;
        char line[24];
        box(rgb,0,0,320,240,bg);
        center(54,LANG("@TEINDRE","POWER OFF"),fg);
        snprintf(line,sizeof line,LANG("MAINTENIR POWER  %u S","HOLD POWER  %u S"),
                 (POWER_OFF_MS-elapsed+999)/1000);
        center(88,step==30?LANG("RELACHEZ POWER","RELEASE POWER"):line,accent);
        for(unsigned i=0;i<30;i++){
            int x=40+8*i;
            box(rgb,x,119,6,20,fg);
            if(i>=step)box(rgb,x+1,120,4,18,bg);
        }
        if(step<30)center(168,LANG("RELACHER POUR ANNULER","RELEASE TO CANCEL"),fg);
        present();
        if(step==30)display_idle();
    }
    return elapsed>=POWER_OFF_MS;
}
