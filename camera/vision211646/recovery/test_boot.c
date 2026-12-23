/* Host model only. The RAM build contains no persistent metadata driver. */
#include <assert.h>
#include <stdio.h>
#include "boot.h"

int main(void){
    for(int state=0;state<256;state++){
        assert(pd_route(1,1,state)==PD_USB);
        assert(pd_route(0,0,state)==PD_USB);
        if(state!=PD_STAGED && state!=PD_CONFIRMED)assert(pd_route(0,1,state)==PD_USB);
    }
    assert(pd_route(0,1,PD_CONFIRMED)==PD_GAME);
    assert(pd_route(0,1,PD_STAGED)==PD_MARK_ATTEMPT);
    assert(pd_after_mark(0)==PD_USB);
    assert(pd_after_mark(1)==PD_GAME);
    /* A reset before startup or with no USB acknowledgement must come back to recovery. */
    assert(pd_route(0,1,PD_ATTEMPTED)==PD_USB);
    /* Model any failure before publishing a fully checked one-slot image. */
    for(unsigned pages=0;pages<=4096;pages++)
        assert(pd_route(0,pages==4096,PD_INCOMPLETE)==PD_USB);
    puts("Boot decision tests passed. No persistent driver or hardware exercised.");
}
