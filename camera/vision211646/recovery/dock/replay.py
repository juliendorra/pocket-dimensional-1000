"""Simulate parsed APXD traffic in a throwaway build. Never package this."""
from pathlib import Path
import shutil,json,sys,subprocess,zlib
cam=Path(__file__).resolve().parents[2]
src=cam/'out/dock'
test=cam/'out/dock-emulator'
if test.exists(): raise ValueError('Use a clean output directory')
shutil.copytree(src,test,ignore=shutil.ignore_patterns('build','.git'))
app=test/'printer5'
f=app/'main.c'
f.write_text(f.read_text().replace('int main(void){','''
extern uint32_t pd_receiver(uint32_t,const uint8_t*,uint32_t,uint8_t*);
static void inject(void){
    static uint32_t buf[1024]={123,211646};
    uint8_t ack[40];
    uint32_t *fixture=(uint32_t *)0x02000000;
    unsigned n=fixture[0];buf[2]=n;buf[3]=fixture[1];
    if(n>1048576||!n||pd_receiver(1,(uint8_t*)buf,4,ack)||pd_receiver(2,(uint8_t*)buf,16,ack))return;
    for(unsigned i=0;i<n;i+=4088){
        unsigned part=n-i<4088?n-i:4088;
        buf[1]=i;
        memcpy(buf+2,(uint8_t*)(fixture+2)+i,part);
        if(pd_receiver(3,(uint8_t*)buf,8+part,ack))return;
        apx_watchdog_feed();
    }
    printf("VERIFY BEGIN\\n");
    unsigned result=pd_receiver(4,(uint8_t*)buf,4,ack);
    printf("VERIFY END %u\\n",result);
}
int main(void){''').replace('    unsigned arm=0;', '    inject();unsigned arm=0;'))
subprocess.run(['make','-j4','PREFIX='+sys.argv[1],'EXTRA_CFLAGS=-DPD_ZONE -DPD_COOPERATIVE'],cwd=app,check=True)
d=app/'build'
for key in ['hunt','audio']:
    data=(src/'catalog'/(key+'.pd1')).read_bytes()
    m=json.loads((d/'pd1000.manifest.json').read_text())
    import struct
    raw=struct.pack('<II',len(data),zlib.crc32(data))+data
    (d/(key+'.raw')).write_bytes(raw)
    m['segments'].append(dict(address=0x2000000,file=key+'.raw',bytes=len(raw)))
    (d/(key+'.json')).write_text(json.dumps(m))
