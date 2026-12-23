/* Diagnostic build only. Draw before the normal heat preflight.
 * All reporting runs after the driver has de-energized the head and motor. */
static int report_open;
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
static unsigned elapsed_ms(uint32_t a,uint32_t b){
    return (unsigned)(((b-a)*1000u)/32768u);
}
static void print_report(void){
    const char *why;
    switch(last.outcome){
    case PST_DONE: why=LANG("CYCLE COMPLET","CYCLE COMPLETE");break;
    case PST_CAPPED: why=last.lines_printed<SLIP_WIDTH?
        LANG("D@LAI IMPRESSION","PRINT TIMEOUT"):LANG("D@LAI AVANCE","FEED TIMEOUT");break;
    case PST_REFUSED_HOT:case PST_STOPPED_HOT:why=LANG("TROP CHAUD","TOO HOT");break;
    case PST_REFUSED_THERM:case PST_STOPPED_THERM:why=LANG("SONDE","THERMISTOR");break;
    case PST_REFUSED_NO_PAPER:case PST_PAPER_OUT:why=LANG("PAPIER","PAPER");break;
    case PST_REFUSED_PINS:why="GPIO";break;
    case PST_REFUSED_BUFFER:why=LANG("IMAGE REFUS@E","IMAGE REFUSED");break;
    case PST_STOPPED_BUDGET:why=LANG("LIMITE LIGNE","LINE LIMIT");break;
    case PST_STOPPED_STROBE:why="STROBE";break;
    default: why=LANG("CYCLE ABSENT","NO JOB");break;
    }
    char s[34];
    box(rgb,0,0,320,240,0x44);
    center(7,why,last.outcome==PST_DONE?0xbfe9:0xfd60);
    box(rgb,10,27,300,2,0x126b);
    snprintf(s,sizeof s,LANG("LIGNES %u SUR %u","ROWS %u OF %u"),last.lines_printed,last.lines_asked);
    label(rgb,12,39,s,0xffff);
    snprintf(s,sizeof s,LANG("AVANCE %u SUR %u","FEED %u OF %u"),last.lines_fed,last.asked_feed);
    label(rgb,12,62,s,0xffff);
    snprintf(s,sizeof s,LANG("IMPULSIONS %u","PULSES %u"),last.strobes);
    label(rgb,12,85,s,0x5fff);
    unsigned run=last.therm_trace[0]?elapsed_ms(last.t_print_start,last.t_print_end):0;
    snprintf(s,sizeof s,LANG("IMAGE %u MS","PRINT %u MS"),run);
    label(rgb,12,108,s,0x5fff);
    snprintf(s,sizeof s,LANG("AVANCE %u MS","FEED %u MS"),elapsed_ms(last.t_feed_start,last.t_feed_end));
    label(rgb,12,131,s,0x5fff);
    snprintf(s,sizeof s,LANG("ALIM %u MS  E%u","POWER %u MS  E%u"),elapsed_ms(last.t_on,last.t_off),(unsigned)last.outcome);
    label(rgb,12,154,s,0x5fff);
    snprintf(s,sizeof s,"ADC %u %u %u",(unsigned)last.therm_print,(unsigned)last.therm_line_min,(unsigned)last.therm_line_last);
    label(rgb,12,177,s,0x5fff);
    center(212,LANG("RETOUR POUR CONTINUER","BACK TO CONTINUE"),0xbfe9);
    present();display_idle();
}
