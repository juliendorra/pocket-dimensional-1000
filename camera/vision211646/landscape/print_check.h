/* Diagnostic build only. Draw before the normal heat preflight.
 * All reporting runs after the driver has de-energized the head and motor. */
static void mark_tail(void){
    _Static_assert(SLIP_WIDTH==736, "update print landmarks for new layout");
    // Empty discovery badge slot on a non-saving Hunt build.
    // The four bars END at one-based paper rows 640, 672, 704 and 736.
    for(int i=0;i<4;i++){
        int end=640+32*i;
        for(int y=74;y<78+4*i;y++)
            for(int x=end-3;x<end;x++)print_buffer[y*SLIP_WIDTH+x]=0;
    }
}
