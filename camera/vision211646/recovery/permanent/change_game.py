"""Install the fixed RC1 return path only in release game builds."""
from pathlib import Path
import shutil

def edit(s,a,b):
    if s.count(a)!=1:
        raise RuntimeError(f"Expected one occurrence of {a}")
    return s.replace(a,b)

def prepare(app,s,game,verifier,extra=''):
    shutil.copyfile(Path(__file__).with_name('switch.c'),app/'switch.c')
    shutil.copyfile(verifier,app/'verify.h')
    mk=app/'Makefile'
    body=edit(mk.read_text(),'SDK_S   := clock_pair.S','SDK_S   := app_launch_tramp.S clock_pair.S')
    mk.write_text(edit(body,'APP_SRCS := main.c','APP_SRCS := main.c switch.c'))
    ld=app/'printer5.ld'
    ld.write_text(edit(ld.read_text(),' .extra_bss (NOLOAD)', ''' .switch : ALIGN(4) { *switch.o(.text .text.* .rodata .rodata.*) } > EXTRA_RAM
 .extra_bss (NOLOAD)'''))
    path=app/game
    anchor='''        poll();
        if(state==RUNNING)preview_poll();'''
    path.write_text(edit(path.read_text(),anchor,'''        extern int pd_switch_open, pd_switch_ack(void);
        extern void pd_launch_updater(void);
        pd_switch_open=!power_step && (state==RUNNING || state==FAILED)'''+extra+'''
            && !pst_supply_high() && !pst_strobe_reads_high() && !pst_phases_now();
'''+anchor+'''
        pd_switch_open=0;
        if(pd_switch_ack()){
            lamp_off();capture_stop();display_idle();
            pd_launch_updater();
        }'''))
    s=edit(s,r'\"protocol\":1,',r'\"protocol\":1,\"return_to_updater\":\"51bd03acc6aec954\",')
    s=edit(s,'static uint32_t cookie,','extern int pd_switch_pending, pd_request_switch(void);\nstatic uint32_t cookie,')
    s=edit(s,'if(cmd==1 && n==4){','''if(cmd==5 && n==20 && report!=1 && !memcmp(p+4,APX_BUILD_ID,16)){
        if(!pd_request_switch())return 1;
        pd_cancel();cookie=challenge;
    }else if(cmd==1 && n==4){''')
    s=edit(s,'if(cmd==4){pd_cancel();report=2;}','if(cmd==5)pd_cancel();else if(cmd==4){pd_cancel();report=2;}')
    s=edit(s,'if(apx_usb_send(response,24+output)!=0)pending_action=0;',
           'if(apx_usb_send(response,24+output)!=0){pending_action=0;pd_switch_pending=0;}')
    s=edit(s,'void apx_debug_reset(void) { pd_cancel();','void apx_debug_reset(void) { pd_switch_pending=0;pd_cancel();')
    return edit(s,'    apx_usb_poll();','    apx_usb_poll();\n    if(pd_switch_pending)return;')
