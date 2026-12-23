enum { REPORT_BG=0x44, REPORT_FG=0xbfe9, REPORT_ACCENT=0x5fff, REPORT_WHITE=0xffff };
/* UI outside the powered printer loop. The raster stays in RAM during a bounded retry prompt.
 * A completed command cannot prove ink transfer or physical paper travel. */
enum print_issue { PRINT_NONE, PRINT_DRIVER, PRINT_UNAVAILABLE, PRINT_BUSY,
                   PRINT_DARK, PRINT_COUNT, PRINT_FEED, PRINT_LAYOUT };
static enum print_issue issue;
static unsigned report_part;
static void print_rejected(enum print_issue why,unsigned number,unsigned feed){
    memset(&last,0,sizeof last);
    last.lines_asked=SLIP_WIDTH;
    last.asked_feed=feed;
    report_part=number;
    issue=why;
}
static void print_result(unsigned number,unsigned feed,unsigned lines){
    report_part=number;
    issue=PRINT_DRIVER;
    if(last.outcome!=PST_DONE)return;
    if(last.lines_asked!=lines || last.lines_printed!=lines ||
       last.half_steps_print!=4u*lines || last.strobes!=2u*PST_PASSES*lines ||
       last.strobes_refused || last.dot_strobes!=(lines?photo_info.heated:0u) ||
       last.therm_line_reads!=lines || last.paper_halflines_checked!=2u*lines)
        issue=PRINT_COUNT;
    else if(last.asked_feed!=feed || last.lines_fed!=feed || last.half_steps_feed!=4u*feed)
        issue=PRINT_FEED;
}
static int print_problem(void){
    return issue!=PRINT_NONE && (issue!=PRINT_DRIVER || last.outcome!=PST_DONE);
}
enum retry_action { CLOSE_ONLY, FINISH_ROWS, FINISH_FEED, TRY_FIRST, NEW_ROLL };
static enum retry_action recovery_action(unsigned feed){
    unsigned n=last.lines_printed;
    if(issue!=PRINT_DRIVER || last.lines_asked!=SLIP_WIDTH || last.asked_feed!=feed ||
       n>SLIP_WIDTH || last.lines_fed>feed || last.strobes_refused ||
       last.half_steps_feed!=4u*last.lines_fed)return CLOSE_ONLY;
    if(last.outcome==PST_PAPER_OUT && n<SLIP_WIDTH)return NEW_ROLL;
    if(last.strobes!=2u*PST_PASSES*n || last.half_steps_print!=4u*n ||
       last.paper_halflines_checked!=2u*n || last.therm_line_reads!=n)return CLOSE_ONLY;
    if(!n && !last.lines_fed && (last.outcome==PST_REFUSED_NO_PAPER ||
       last.outcome==PST_REFUSED_HOT))return TRY_FIRST;
    if(last.outcome!=PST_STOPPED_HOT && last.outcome!=PST_CAPPED &&
       last.outcome!=PST_PAPER_OUT)return CLOSE_ONLY;
    if(n==SLIP_WIDTH && last.lines_fed<feed && last.dot_strobes==photo_info.heated)
        return FINISH_FEED;
    return n && n<SLIP_WIDTH && !last.lines_fed?FINISH_ROWS:CLOSE_ONLY;
}
static void print_status(enum retry_action action,int ready){
    const char *why=LANG("IMPRIMANTE INDISPONIBLE","PRINTER NOT READY");
    const char *tip=LANG("RED@MARREZ LA CAM@RA","RESTART THE CAMERA");
    if(issue==PRINT_DARK || last.outcome==PST_REFUSED_BUFFER){
        why=LANG("IMAGE TROP SOMBRE","IMAGE TOO DARK");
        tip=LANG("@CLAIREZ DAVANTAGE","ADD MORE LIGHT");
    }else if(issue==PRINT_LAYOUT){
        why=LANG("IMAGE TRONQU@E","IMAGE INCOMPLETE");
        tip=LANG("REPRENEZ LA PHOTO","RETAKE THE PHOTO");
    }else if(issue==PRINT_BUSY){
        why=LANG("IMPRIMANTE OCCUP@E","PRINTER BUSY");
        tip=LANG("PATIENTEZ UN INSTANT","WAIT A MOMENT");
    }else if(issue==PRINT_COUNT)why=LANG("TIRAGE INCOMPLET","PRINT COUNT ERROR");
    else if(issue==PRINT_FEED)why=LANG("AVANCE INSUFFISANTE","FEED COUNT ERROR");
    else if(issue==PRINT_DRIVER)switch(last.outcome){
    case PST_REFUSED_NO_PAPER:case PST_PAPER_OUT:
        why=LANG("PAS DE PAPIER","OUT OF PAPER");
        tip=action==NEW_ROLL?LANG("CHANGEZ LE ROULEAU","REPLACE THE ROLL"):
            LANG("V@RIFIEZ LE ROULEAU","CHECK THE ROLL");break;
    case PST_REFUSED_HOT:case PST_STOPPED_HOT:
        why=LANG("TROP CHAUD","PRINTER TOO HOT");
        tip=LANG("LAISSEZ REFROIDIR","LET IT COOL DOWN");break;
    case PST_REFUSED_THERM:case PST_STOPPED_THERM:
        why=LANG("ERREUR DE SONDE","TEMPERATURE SENSOR");
        tip=LANG("SUSPENDEZ LES TIRAGES","STOP PRINTING");break;
    case PST_CAPPED:
        why=last.lines_printed<SLIP_WIDTH?LANG("D@LAI IMPRESSION","PRINT TIMEOUT"):
                                          LANG("D@LAI AVANCE","FEED TIMEOUT");
        tip=LANG("V@RIFIEZ LE TIRAGE","CHECK THE PRINT");break;
    case PST_STOPPED_BUDGET:case PST_STOPPED_STROBE:
        why=LANG("CHAUFFE INTERROMPUE","HEATING STOPPED");
        tip=LANG("SUSPENDEZ LES TIRAGES","STOP PRINTING");break;
    default:break;
    }
    char s[32];
    box(rgb,0,0,320,240,REPORT_BG);
    const char *phase=last.lines_printed==SLIP_WIDTH&&last.lines_fed<last.asked_feed?
        LANG("AVANCE INTERROMPUE","FEED STOPPED"):
        (last.strobes||last.lines_printed)?LANG("TIRAGE INTERROMPU","PRINT STOPPED"):
                     LANG("TIRAGE REFUS@","PRINT REFUSED");
    if(report_part)snprintf(s,sizeof s,LANG("%s %u SUR 3","%s %u OF 3"),phase,report_part);
    else snprintf(s,sizeof s,"%s",phase);
    center(9,s,REPORT_ACCENT);
    center(37,why,REPORT_FG);
    center(60,tip,REPORT_WHITE);
    box(rgb,12,84,296,2,REPORT_ACCENT);
    snprintf(s,sizeof s,LANG("LIGNES %u SUR %u","ROWS %u OF %u"),last.lines_printed,last.lines_asked);
    label(rgb,12,96,s,REPORT_WHITE);
    snprintf(s,sizeof s,LANG("AVANCE %u SUR %u","FEED %u OF %u"),last.lines_fed,last.asked_feed);
    label(rgb,12,119,s,REPORT_WHITE);
    snprintf(s,sizeof s,"ADC %u    E%u",(unsigned)last.therm_line_last,
             issue==PRINT_DRIVER?(unsigned)last.outcome:20u+(unsigned)issue);
    label(rgb,12,142,s,REPORT_ACCENT);
    if(action!=CLOSE_ONLY){
        const char *verb=action==FINISH_ROWS?LANG("FINIR LE TIRAGE","FINISH PRINT"):
            action==FINISH_FEED?LANG("FINIR L'AVANCE","FINISH FEED"):
            action==NEW_ROLL?LANG("R@IMPRIMER LA PHOTO","REPRINT PHOTO"):
            LANG("R@ESSAYER","TRY AGAIN");
        if(!ready)center(174,LANG("PATIENTEZ...","PLEASE WAIT..."),REPORT_ACCENT);
        else{
            int x=145-6*(int)strlen(verb);
            // Lower right key, printer with a sheet above and below.
            box(rgb,x+5,169,14,6,REPORT_FG);
            box(rgb,x,176,24,10,REPORT_FG);
            box(rgb,x+3,181,18,5,REPORT_BG);
            box(rgb,x+5,183,14,8,REPORT_FG);
            label(rgb,x+32,174,verb,REPORT_FG);
            if(fr&&action==FINISH_FEED)box(rgb,x+32+7*12+4,174,3,5,REPORT_FG);
        }
    }
    // Match the curved arrow on the upper right key. No job is resumed.
    const char *dismiss=LANG("FERMER L'ALERTE","DISMISS ALERT");
    int cx=150-6*(int)strlen(dismiss);
    for(int y=-15;y<=15;y++)for(int x=-15;x<=15;x++){
        int r=x*x+y*y;
        if(r>=13*13 && r<=15*15)box(rgb,cx+x,215+y,1,1,REPORT_FG);
    }
    static const unsigned arrow[]={0x10,0x30,0x7e,0xff,0x73,0x33,0x13,0x67,0x3e};
    for(int y=0;y<9;y++)for(int x=0;x<8;x++)
        if(arrow[y]&(128u>>x))box(rgb,cx-8+x*2,206+y*2,2,2,REPORT_FG);
    label(rgb,cx+24,208,dismiss,REPORT_FG);
    // The compact LCD alphabet has no apostrophe.
    if(fr){
        box(rgb,cx+24+8*12+4,208,3,4,REPORT_FG);
        box(rgb,cx+24+8*12+2,212,3,2,REPORT_FG);
    }
    present();display_idle();
}
/* Prompt only with power off. Require a fresh PRINT after the rest.
 * Closing, timeout and all other keys leave the printer off. */
static int alert_choice(enum retry_action action){
    uint32_t start=ms_now();
    int released=0,ready=0;
    print_status(action,ready);
    for(;;){
        poll();
        struct apx_buttons_info keys;
        apx_buttons_get_info(&keys);
        uint32_t key=keys.state,now=ms_now();
        if(shutdown_hold(key,now,REPORT_BG,REPORT_FG,REPORT_ACCENT))apx_power_off();
        if(key==APX_BUTTON_POWER){released=0;continue;}
        if(now-start>=60000u)return 0;
        if(power_step){power_step=0;print_status(action,ready);}
        if(action!=CLOSE_ONLY && !ready && now-start>=5000u){
            ready=1;released=0;print_status(action,ready);
        }
        if(!key){released=1;continue;}
        if(!released)continue;
        released=0;
        if(key==APX_BUTTON_EXIT)return 0;
        if(key==APX_BUTTON_MODE){fr^=1;print_status(action,ready);}
        if(key==APX_BUTTON_PRINT && ready)return 1;
    }
}
/* One more bounded job per image, only on explicit request. Each of the
 * 384 dot lanes must be repacked at the shorter stride. The forward copy
 * cannot overwrite unread source bytes. Feed alone never heats the head. */
static void handle_print_issue(unsigned feed){
    if(!print_problem() || state==ABORTED)return;
    enum retry_action action=recovery_action(feed);
    if(!alert_choice(action) || action==CLOSE_ONLY)return;
    unsigned skip=action==FINISH_ROWS || action==FINISH_FEED?last.lines_printed:0;
    unsigned fed=action==FINISH_FEED?last.lines_fed:0;
    unsigned lines=SLIP_WIDTH-skip;
    unsigned heated=photo_info.heated;
    if(lines){
        if(skip)for(unsigned y=0;y<PST_DOTS;y++)for(unsigned x=0;x<lines;x++)
            print_buffer[y*lines+x]=print_buffer[y*SLIP_WIDTH+skip+x];
        pst_buffer_figures(print_buffer,lines,&photo_info);
        if(!photo_info.ok)issue=PRINT_DARK;
        else if(skip && last.dot_strobes+photo_info.heated!=heated)issue=PRINT_COUNT;
        if(issue!=PRINT_DRIVER){alert_choice(CLOSE_ONLY);return;}
    }
    notice(lines?LANG("IMPRESSION...","PRINTING..."):LANG("AVANCE...","FEEDING..."));
    display_idle();capture_stop();flush_uart();
    struct apx_uart_info uart;apx_uart_get_info(&uart);
    if(uart.tx_queued||apx_display_status()!=APX_DISPLAY_READY||pst_supply_high()||
       pst_strobe_reads_high()||pst_phases_now()){
        pst_strobe_low();issue=PRINT_BUSY;alert_choice(CLOSE_ONLY);return;
    }
    pst_job(&last,lines?print_buffer:NULL,lines,feed-fed);
    if(pst_supply_high()||pst_strobe_reads_high()||pst_phases_now()){
        pst_strobe_low();state=ABORTED;notice(LANG("ERREUR MAT@RIELLE","CHECK HARDWARE"));return;
    }
    printf("PD1000 retry %s skip %u lines %u feed %u strobes %u\n",
        pst_outcome_name[last.outcome],skip,last.lines_printed,last.lines_fed,last.strobes);
    print_result(report_part,feed-fed,lines);
    if(print_problem()){
        last.lines_printed+=skip;last.lines_asked=SLIP_WIDTH;
        last.lines_fed+=fed;last.asked_feed=feed;
        alert_choice(CLOSE_ONLY);
    }
}
