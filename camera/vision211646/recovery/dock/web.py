"""Static assets. Only the reviewed games, diagnostic and receiver simulator."""
import json,shutil,hashlib,subprocess,sys,os
from pathlib import Path
here=Path(__file__).resolve().parent
cam=here.parents[1]
out=cam/'out/dock'
site=out/'site'
site.mkdir(exist_ok=True)
catalog=json.loads((out/'catalog/catalog.json').read_text())
pin=['4c9baccf9a21f188241fd171648b20bad7d274caec895655688c108dd32ecc00','fd0f112cd9017d0680e82c4189e4b80a4dc05961d91e2cc8081a3dc16af9d665']
m=json.loads((out/'printer5/build/pd1000.manifest.json').read_text())
if m['build_id']!='98dbf0ba574e6716' or [g['sha'] for g in catalog]!=pin:raise ValueError('review release')
for g in catalog:
    data=(out/'catalog'/(g['id']+'.pd1')).read_bytes()
    if hashlib.sha256(data).hexdigest()!=g['sha']:raise ValueError('changed bytes')
    (site/(g['id']+'.pd1')).write_bytes(data)
debug=(out/'appotech-sdk/src/debug.c').read_text()
receiver=debug[debug.index('struct Game {'):debug.index('void apx_debug_reset(void)')]
(out/'sim.c').write_text('''#include <stdint.h>
#define DOCK_FEED() ((void)0)
static void *copy(void *d,const void *s,unsigned n){
  for(unsigned i=0;i<n;i++)((uint8_t*)d)[i]=((const uint8_t*)s)[i];
  return d;
}
#define memcpy copy
'''+receiver+(here.parent/'proof.c').read_text().split('\n',1)[1])
subprocess.run([os.environ['ZIG'],'cc','-target','wasm32-freestanding','-Oz','-nostdlib','-Wl,--no-entry','-Wl,--export=buffer','-Wl,--export=receive',out/'sim.c','-o',site/'receiver.wasm'],check=True)
(site/'catalog.js').write_text('const dock='+json.dumps(m['build_id'])+',games='+json.dumps(catalog)+';\n')
shutil.copyfile(here.parent/'transport.js',site/'transport.js')
root=Path(sys.argv[1])
(site/'licenses.txt').write_text('\n\n'.join(f.read_text() for f in (root/'LICENSE',root/'appotech-sdk/LICENSE')))
for name in ['index.html','ui.js']:
    if (here/name).exists():shutil.copyfile(here/name,site/name)
