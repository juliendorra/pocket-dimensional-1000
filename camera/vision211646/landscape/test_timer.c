/* Compile against a staged printer5 header. A long but advancing job must
 * have no elapsed-time cutoff. Keep bounds on work and energy per line. */
#include "printer_stock.h"
#include <assert.h>
#if defined(PST_PRINT_CAP_MS) || defined(PST_SUPPLY_CAP_MS) || defined(PST_MOTION_CAP_MS)
#error "Do not bound a progressing job by cumulative time"
#endif
int main(void) {
    assert(PST_PRINT_LINES_MAX==736u && PST_POST_FEED_LINES==80u);
    assert(PST_POST_FEED_LINES<=PST_LINES_MAX);
    assert(PST_STROBE_UNITS_MAX==120u && PST_LINE_UNITS_MAX==7680u);
    assert(PST_HEAT_PERCENT_MAX==75u && PST_WINDOW_WATCHDOG==4u);
    assert(PST_STOPPED_HOT==9 && PST_STOPPED_THERM==10);
}
