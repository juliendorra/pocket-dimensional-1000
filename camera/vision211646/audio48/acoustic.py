"""Add link tests only to the separate --audio-link RAM image."""
from pathlib import Path
from clock_probe import edit

def prepare(app):
    here=Path(__file__).resolve().parent
    lab=here.parents[2]/'lab/acoustic'
    src=app/'main.c'
    edit(src,'/* JT5295 RAM-only sample timing. No tone. No transfer of samples. */',
        '/* First run the muted clock test. User actions enable sound. */')
    edit(src,'screen_line(11,TR("HORLOGES UNIQUEMENT","TIMING ONLY"));',
         'screen_line(11,TR("DECLENCHEUR  LIAISON","SHUTTER  LINK TEST"));')
    # Inline the protocol so all of its bytes are included in the build ID.
    protocol=(lab/'link.h').read_text()+'\n'+(lab/'link.c').read_text()+'\n'+(lab/'mac/series.h').read_text()
    edit(src,'int main(void){',protocol.replace('#include "link.h"','')+'\n'+(here/'compare.h').read_text()+'\n'+(here/'radio.c').read_text()+'\nint main(void){')
    edit(src,'        if(keys.state==APX_BUTTON_MODE){fr=!fr;draw(-1);}', '''        if(done && link_key(keys.state)){since=apx_ticks();continue;}
        if(keys.state==APX_BUTTON_MODE){fr=!fr;draw(-1);}''')
