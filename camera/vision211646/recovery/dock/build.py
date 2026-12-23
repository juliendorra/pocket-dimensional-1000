from pathlib import Path
import sys
here=Path(__file__).resolve().parent
def edit(s,a,b):
    if s.count(a)!=1:raise RuntimeError('Unexpected template: '+a)
    return s.replace(a,b)
def prepare(app,s):
    known=(app.parent/'catalog/known.h').read_text()
    gate="""#include <appotech/watchdog.h>
#define DOCK_FEED() apx_watchdog_feed()
struct Game { const char *title; unsigned size[3]; uint8_t hash[32]; };
"""+known+(here/'verify.h').read_text()+"""
uint8_t dock_image[1048576] __attribute__((section(".jpeg_buffer"),aligned(32)));
static const struct Game *selected;
const char *dock_name(void){return selected?selected->title:"";}
const unsigned *dock_sizes(void){return selected?selected->size:0;}
static const struct Game *candidate(unsigned n){
    for(unsigned i=0;i<sizeof games/sizeof games[0];i++){
        const unsigned *a=games[i].size;
        if(n==40+a[0]+a[1]+a[2])return games+i;
    }
    return 0;
}
"""
    s=edit(s,'#define PD_MAX',gate+'\n#define PD_MAX')
    s=edit(s,'if(n<4||n>4096)goto fail;', '''if(selected)return 1;
    if(n<4||n>4096)goto fail;''')
    s=edit(s,'!total||total>PD_MAX','!total||total>PD_MAX||!candidate(total)')
    s=edit(s,'checksum=pd_feed','memcpy(dock_image+cursor,p+8,n-8);checksum=pd_feed')
    s=edit(s,'if(cursor!=total||~checksum!=expected_crc)goto fail;', '''if(cursor!=total||~checksum!=expected_crc)goto fail;
        const struct Game *g=candidate(total);
        if(!g||!matches(dock_image,total,g->hash))goto fail;
        selected=g;''')
    s=edit(s,'void apx_debug_reset(void) { pd_cancel();','void apx_debug_reset(void) { if(!selected)pd_cancel();')
    mk=app/'Makefile'
    mk.write_text(edit(mk.read_text(),'SDK_S   := clock_pair.S','SDK_S   := app_launch_tramp.S clock_pair.S'))
    main=app/'main.c'
    src=main.read_text().split('/* RAM rehearsal')[0]+(here/'handoff.h').read_text()+(here/'main.c').read_text()
    main.write_text(src)
    return s
