#ifndef PD_BOOT_POLICY
#define PD_BOOT_POLICY
/* Single-slot model. No real flash driver or offsets. Callers must authenticate
 * the complete image and receipt for the same generation before passing OK. */
enum pd_receipt {PD_INCOMPLETE, PD_STAGED, PD_ATTEMPTED, PD_CONFIRMED};
enum pd_route {PD_USB, PD_MARK_ATTEMPT, PD_GAME};
static enum pd_route pd_route(int held,int verified,enum pd_receipt record){
    if(held||!verified)return PD_USB;
    switch(record){
        case PD_CONFIRMED:return PD_GAME;
        case PD_STAGED:return PD_MARK_ATTEMPT;
        default:return PD_USB;
    }
}
/* A failed or torn attempt receipt must never hand off to the game.
 * After a reboot, ATTEMPTED goes to USB until explicitly recovered. */
static inline enum pd_route pd_after_mark(int written_and_verified){
    return written_and_verified?PD_GAME:PD_USB;
}
#endif
