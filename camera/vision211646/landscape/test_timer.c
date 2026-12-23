/* Compile against the staged printer5 header after build.py. */
#include "printer_stock.h"
#include <assert.h>
int main(void) {
    assert(PST_PRINT_CAP_MS(512u)==11264u);
    assert(PST_PRINT_CAP_MS(672u)==14784u);
    assert(PST_PRINT_CAP_MS(720u)==15840u);
    assert(PST_PRINT_CAP_MS(736u)==16192u);
    assert(PST_SUPPLY_CAP_MS==18000u && PST_MOTION_CAP_MS==3000u);
    assert(PST_POST_FEED_LINES==120u && PST_POST_FEED_LINES*14u<=PST_MOTION_CAP_MS);
    for (unsigned n=1;n<=PST_PRINT_LINES_MAX;n++) {
        unsigned ms=PST_PRINT_CAP_MS(n);
        assert(ms==22u*n && ms+14u*PST_POST_FEED_LINES+128u<=PST_SUPPLY_CAP_MS);
        assert(PST_MS_TICKS(ms)==(uint64_t)ms*32768u/1000u);
    }
}
