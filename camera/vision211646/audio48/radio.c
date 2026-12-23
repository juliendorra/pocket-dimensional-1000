/* Included after the clock probe in the acoustic build. Half-duplex, one
 * attempt per button press. No path from received data to camera controls. */
static int16_t block[2][24960] __attribute__((section(".jpeg_buffer"),aligned(32)));
static int link_open,link_state;
enum { MENU, SENDING, LISTENING, SENT, SCORED, CANCELLED, FAILED };
static Comparison rx;
static unsigned link_rate(int mic){
    unsigned i=mic?2:0;
    return !pass(i)?0:pass(i+1)?48000u:32000u;
}
static void link_screen(void){
    unsigned tx=link_rate(0),rc=link_rate(1);
    screen_clear();
    screen_line(0,"PD1000  %s",TR("LIAISON","ACOUSTIC LINK"));
    screen_line(1,"DAC %u KHZ   MIC %u KHZ",tx/1000,rc/1000);
    if(link_state==SENDING||link_state==LISTENING){
        if(link_state==SENDING)screen_line(5,TR("EMISSION...","SENDING..."));
        else{
            screen_line(5,TR("ECOUTE 8 S","LISTENING 8 S"));
            screen_line(7,TR("ENVOYEZ DEPUIS LE MAC","SEND FROM MAC NOW"));
        }
        screen_line(11,TR("RETOUR  STOP","BACK  STOP"));
    }else{
        if(link_state==SCORED){
            screen_line(3,TR("KHZ  V1  V2   PICS","KHZ  V1  V2  PEAKS"));
            for(unsigned b=0;b<3;b++){
                const char *name=b==0?" 2":b==1?"12":"20";
                if(b>=rx.old.bands){screen_line(4+b,"%s    -   -",name);continue;}
                unsigned cell=rx.old.rx[b].cell;
                screen_line(4+b,"%s   %u/3 %u/3 %5u %5u",name,
                    series_score(&rx.old,b),series_score(&rx.full,b),
                    rx.tone[b].peak[0]/cell,rx.tone[b].peak[1]/cell);
            }
            screen_line(7,TR("PRES LIMITE  %u","NEAR LIMIT   %u"),rx.near_rail);
        }else if(link_state==SENT){
            screen_line(4,TR("ENVOYE  VOIR LE MAC","SENT  CHECK THE MAC"));
            screen_line(6,"%u %s",tx==48000?9u:6u,TR("MESSAGES","PACKETS"));
        }else if(link_state==FAILED)screen_line(5,TR("ERREUR AUDIO","AUDIO ERROR"));
        else if(link_state==CANCELLED)screen_line(5,TR("ARRET","STOPPED"));
        else{
            screen_line(4,TR("SANS CASQUE","NO HEADPHONES"));
            screen_line(5,TR("LOIN DES OREILLES","KEEP AWAY FROM EARS"));
            screen_line(6,TR("ET DES ANIMAUX","AND PETS"));
        }
        screen_line(8,TR("HAUT   %s","UP     %s"),tx?TR("EMETTRE","SEND"):"-");
        screen_line(9,TR("BAS    %s","DOWN   %s"),rc?TR("ECOUTER","LISTEN"):"-");
        screen_line(11,TR("RETOUR  HORLOGES","BACK  CLOCKS"));
        screen_line(13,"M  FR/EN    POWER 3S");
    }
    screen_show();
}
static int aborted(void){
    struct apx_buttons_info keys;
    apx_buttons_get_info(&keys);
    return keys.state==APX_BUTTON_EXIT||keys.state==APX_BUTTON_POWER||pd_report()==1;
}
static int transmit(unsigned rate){
    if(apx_audio_init()||apx_audio_volume(20)||apx_audio_mute(0))return FAILED;
    for(unsigned b=0;b<(rate==48000?3u:2u);b++)for(unsigned j=0;j<3;j++){
        unsigned n=link_send(block[0],24960,rate,b,series_id(b,j));
        if(aborted())return CANCELLED;
        if(!n||apx_audio_play(block[0],n*2,rate))return FAILED;
        struct apx_audio_info a;
        do{
            poll();apx_audio_poll();apx_audio_get_info(&a);
            if(aborted())return CANCELLED;
        }while(a.state==APX_AUDIO_PLAYING||a.state==APX_AUDIO_DRAINING);
        if(a.state!=APX_AUDIO_DONE)return FAILED;
    }
    return SENT;
}
static int receive(unsigned rate){
    compare_start(&rx,rate);
    unsigned n=rate/4;
    if(apx_mic_capture_start_continuous(block[0],2*n,rate))return FAILED;
    uint32_t start=apx_ticks();
    for(unsigned i=0;i<32;i++){
        struct apx_mic_info m;
        do{
            poll();apx_mic_poll();apx_mic_get_info(&m);
            if(aborted())return CANCELLED;
            if(apx_ticks()-start>9*TICKS_PER_S)return FAILED;
        }while(m.state==APX_MIC_CAPTURING);
        if(m.state!=APX_MIC_DONE)return FAILED;
        /* Separate aligned buffers. Arm the next one before decoding. */
        if(i<31){
            if(apx_mic_rearm_prepared(block[(i+1)&1],n*2))return FAILED;
        }else apx_mic_stop();
        for(unsigned j=0;j<n;j+=400){
            compare_feed(&rx,block[i&1]+j,400);
            poll();
            if(aborted())return CANCELLED;
        }
        if(i<31 && (apx_spr_read(0x9114)&1))return FAILED; /* decoder too slow */
    }
    return SCORED;
}
static int link_key(unsigned key){
    if(!link_open){
        if(key!=APX_BUTTON_SHUTTER)return 0;
        link_open=1;link_state=MENU;
    }else if(key==APX_BUTTON_EXIT){
        link_open=0;draw(-1);return 1;
    }else if(key==APX_BUTTON_MODE)fr=!fr;
    else if(key==APX_BUTTON_UP||key==APX_BUTTON_DOWN){
        int mic=key==APX_BUTTON_DOWN;
        unsigned rate=link_rate(mic);
        if(!rate)return 1;
        link_state=mic?LISTENING:SENDING;
        link_screen();
        apx_cache_flush_range(block,block+2);
        link_state=mic?receive(rate):transmit(rate);
        apx_mic_shutdown();apx_audio_shutdown();
        apx_dma_invalidate(block,sizeof block);
        memset(block,0,sizeof block);
        apx_dma_clean(block,sizeof block);
        printf("LINK %u %u %d\n",(unsigned)mic,rate,link_state);
    }else return 1;
    link_screen();return 1;
}
