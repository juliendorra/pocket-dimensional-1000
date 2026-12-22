"""Private 211646 backup. Derived from Jonathan Perret's tools/camdump.py (MIT)."""
import hashlib,json,os,pwd,struct,sys,tempfile
from pathlib import Path
from datetime import datetime

base=Path(__file__).resolve().parent
size=0x200000
ranges={'Bootstrap':(0,0x2200),'Application':(0x2200,0x7e600),
        'Settings routines':(0x5258,0x5590),'Key table region':(0x7aa94,0x7aad4),
        'Panel region':(0x7e600,0x7ec54),'Sensor profiles':(0x7ec54,0x80000),
        'Stock prefix':(0,0x7e600),'Settings sector':(0x1f8000,0x1f9000),
        'Photo region':(0x1f9000,0x1ff000),'Final sector':(0x1ff000,size)}
def sha(data):
    return hashlib.sha256(data).hexdigest()

def inventory(data):
    if len(data)!=size:raise ValueError('Expected 2 MiB')
    return {'flash':sha(data),'regions':{k:sha(data[a:b]) for k,(a,b) in ranges.items()},
            'sectors':[sha(data[i:i+4096]) for i in range(0,size,4096)]}

def compare(data,ref,chip,rom):
    if data[4:8]!=b'BLDR':raise ValueError('Unexpected boot header, keep files for investigation')
    inv=inventory(data)
    lines=['PD1000 / Vision 211646 / local audit','JEDEC '+chip,'BootROM verified '+sha(rom),
           'Two matching 2097152-byte reads','SHA256 '+inv['flash'],'Reference '+ref['flash']]
    for k,(a,b) in ranges.items():
        state='MATCH' if inv['regions'][k]==ref['regions'][k] else 'DIFF'
        lines.append(f'{a:06X}-{b-1:06X} {state} {k}')
    changed=[i*4096 for i,v in enumerate(inv['sectors']) if v!=ref['sectors'][i]]
    lines.append(f'{len(changed)} of 512 sectors differ')
    lines+=[' '.join(f'{v:06X}' for v in changed[i:i+8]) for i in range(0,len(changed),8)]
    words=struct.unpack_from('<128I',data,0x1f8000)
    valid=words[-1]!=0 and sum(words[:-1])&0xffffffff==words[-1]
    used=sum(b!=255 for b in data[0x1f8200:0x1f9000])
    lines.extend(['Candidate settings checksum '+('OK' if valid else 'UNVERIFIED'),
                  f'Candidate tail non-FF bytes {used} of 3584',
                  'Read comparison only. No write or recovery test.'])
    return '\n'.join(lines)+'\n'

def read_chip(cam,rom,blob):
    cam.stock_session()
    cam.enter_loader(rom)
    if cam.read_all(0x100000,65536)!=rom:raise ValueError('Full BootROM mismatch')
    entry,req=0x2000,0x3400
    if not 0<len(blob)<0x1200:raise ValueError('Reader size')
    cam.sram_write(entry,blob)
    if cam.rom_read(entry,len(blob))!=blob:raise ValueError('Reader verification failed')
    def request(cmd,addr,n):
        if not (cmd in (0,1) and 0<n<=480 and 0<=addr<=size-n):raise ValueError('Range')
        cam.sram_write(req,struct.pack('<7I',0x52585041,1,cmd,addr,n,1,0))
        cam.launch(entry,req)
        if cam.rom_read(req+20,4)!=bytes(4):raise ValueError(f'SPI error at {addr:06X}')
        part=cam.rom_read(req+28,n)
        if len(part)!=n:raise ValueError('Short read')
        return part
    chip=request(0,0,3).hex()
    if chip not in ('856015','5e4015'):raise ValueError('Unexpected JEDEC '+chip)
    print('JEDEC',chip,flush=True)
    copies=[]
    for i in (1,2):
        data=bytearray()
        while len(data)<size:
            data.extend(request(1,len(data),min(480,size-len(data))))
            if len(data)%0x20000<480:print(f'Pass {i}   {len(data)//1024} / 2048 KiB',flush=True)
        copies.append(bytes(data))
    if copies[0]!=copies[1]:raise ValueError('Read passes disagree. No verified backup.')
    return chip,copies

def main():
    sys.path[:0]=[str(base),str(base/'tools'),str(base/'pyusb-1.3.1-py3-none-any.whl')]
    import usb_mode,usb.core
    import camusb as U
    ref=json.loads((base/'reference.json').read_text())
    blob=(base/'reader.bin').read_bytes()
    if sha(blob)!=ref['reader']:raise ValueError('Wrong reader')
    rom=U.reference_rom()
    if sys.argv[1:] in ([],['--dry-run']):
        print('Read-only audit files ready. No device opened.')
        return
    if sys.argv[1:]!=['--audit'] or sys.platform!='darwin' or os.geteuid()!=0 or not int(os.environ.get('SUDO_UID',0)):
        sys.exit('Use Audit.command as a regular Mac user')
    user=pwd.getpwuid(int(os.environ['SUDO_UID']))
    if U.SOCKET.exists():sys.exit('Close any USB broker first.')
    U.LIBUSB=next(str(lib) for d in ['/opt/homebrew/lib','/usr/local/lib'] if (lib:=Path(d)/'libusb-1.0.dylib').is_file())
    cam=U.Cam(U.Direct())
    if usb_mode.report(cam.seen(),'libusb'):sys.exit('Check USB mode.')
    try:
        chip,copies=read_chip(cam,rom,blob)
    finally:
        cam.release()
    # Write only as the calling user. Never modify earlier backup folders.
    os.setgroups([])
    os.setgid(user.pw_gid)
    os.setuid(user.pw_uid)
    os.umask(0o077)
    root=Path(user.pw_dir)/'Backups'/'print-camera-211646'
    root.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(prefix=datetime.now().strftime('audit-%Y%m%d-%H%M%S-'),dir=root))
    print('Private backup folder',out)
    for name,data in zip(['bootrom.bin','flash-1.bin','flash-2.bin'],[rom,*copies]):
        path=out/name
        path.write_bytes(data)
        if path.read_bytes()!=data:raise IOError('Local backup verification failed')
    report=compare(copies[0],ref,chip,rom)
    (out/'report.txt').write_text(report)
    print(report+'COMPLETE. Power-cycle to restart stock. Keep both dumps private.')
if __name__=='__main__':main()
