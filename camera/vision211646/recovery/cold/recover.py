"""Re-enter BLDR from the paired PD1000 or catch a waiting cold stage.
No stock USB commands, SD access, arbitrary payload or flash operation."""
import hashlib,os,struct,sys,time
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base/'tools'),str(base/'apxtool/src'),str(base/'pyusb-1.3.1-py3-none-any.whl')]
import camusb as U,doomlaunch as D
from apxtool.debug import physical_port,wait_for_sdk
MANIFEST='@MANIFEST@'
STAGE='@STAGE@'
PROBE='@PROBE@'
PREVIOUS='d4cc6404a45b9fd9'

def check(ok,why):
    if not ok:raise SystemExit(why)

def paired(info,build):
    check(info.get('board')=='vision-211646-jt5295' and info.get('protocol')==1 and
          info.get('build_id')==build,'Unexpected board or build. Use the paired package.')

def probe_bytes():
    code=(base/'ram/stage-ram.bin').read_bytes()
    check(0<len(code)<=65536 and hashlib.sha256(code).hexdigest()==PROBE,'Wrong RAM stage')
    return code

def jump(cam,entry,probe=None):
    try:
        D.read(cam,D.RAM_BASE,0x2000)
    except U.UsbError:
        if not probe:raise
        # The jump has NOT been issued. Revalidate the exact ROM, physical
        # port, loaded code and blank result before a single retry of the read.
        port,code,blank=probe
        cam.release()
        print('USB read interrupted. Checking the same loader and RAM again.')
        loader(cam,port)
        check(D.read(cam,0x02180000,len(code))==code and
              D.read(cam,0x02220000,len(blank))==blank,'RAM changed. Stopping.')
        D.read(cam,D.RAM_BASE,0x2000)
    cmd=bytes([0xcb])+struct.pack('<III',U.ROM_FN,D.RAM_BASE,entry)+b'\xff'*3
    try:cam.cmd(cmd,16,timeout=3000)
    except (U.UsbError,U.ReplyError):pass # require fresh evidence after each disconnect

def loader(cam,port,timeout=25):
    cam.wait_loader(U.reference_rom(),timeout)
    actual=physical_port(cam.b.dev)
    check(actual and (port is None or actual==port),'USB port changed')
    check(cam.read_all(U.ROM_BASE,65536)==U.reference_rom(),'Unexpected BootROM')
    return actual

def rehearsal(cam,port):
    code=probe_bytes()
    # Displace both game segments. No game code executes during either test.
    D.write(cam,0x02180000,bytes(0x20000),'clear game entry')
    D.write(cam,0x02220000,bytes(0xc0000),'clear game data and stage metadata')
    passed=True
    for reason in (2,1):
        D.write(cam,0x02180000,code,'RAM recovery stage')
        blank=bytes(16)+struct.pack('<I',0x32504154 if reason==1 else 0)
        D.write(cam,0x02220000,blank,'reset result and select test')
        if reason==2:
            print('1/2 · No game. Leave all buttons released.')
        else:
            print('2/2 · In a moment, press and release the top shutter once.')
        jump(cam,0x02180000,(port,code,blank))
        cam.release()
        time.sleep(0.65)
        if reason==1:print('TAP SHUTTER ONCE now. Release normally. No countdown to follow.')
        loader(cam,port,35 if reason==1 else 25)
        report=cam.read_all(0x02220000,16)
        magic,route,inverse,board=struct.unpack('<4I',report)
        check(magic==0x32524450 and board==211646 and inverse==route^0xffffffff and route in (1,2,4),
              'Missing or invalid stage result. Stop. No installation.')
        print('ROM verified via', {1:'SHUTTER',2:'MISSING GAME',4:'STUCK KEY'}[route])
        if route!=reason:
            passed=False
            print('Unexpected button state. Restoring the game to RAM.')
            break
    return passed

def transfer(cam,mode,manifest,images,port):
    passed=False
    try:
        check(mode=='--loader' or port,'Cannot identify the USB port')
        actual=loader(cam,port)
        if mode=='--loader':
            first=cam.read_all(0x02010418,1024)
            check(hashlib.sha256(first).hexdigest()==STAGE,'Cold-stage identity mismatch')
        if mode=='--stage':passed=rehearsal(cam,actual)
        print('BLDR VERIFIED. Uploading the paired game to RAM.')
        for address,size in manifest['reservations']:
            D.write(cam,address,bytes(size),'clear RAM')
        for address,data in images:
            D.write(cam,address,data,'game segment')
        D.write(cam,D.WAD_END-D.FOOTER,bytes(D.FOOTER),'RAM footer')
        jump(cam,manifest['entry'])
    finally:
        cam.release()
    transport,info=wait_for_sdk(actual,timeout=25,build_id=manifest['build_id'])
    try:paired(info,manifest['build_id'])
    finally:transport.close()
    if mode=='--stage':
        check(passed,'STAGE TEST INCOMPLETE. Game restored in RAM. Repeat with correct button timing.')
        print('BOTH STAGE ROUTES VERIFIED IN RAM',manifest['build_id'])
    else:print('RECOVERY VERIFIED IN RAM',manifest['build_id'])

def main(args):
    p=base/'ram/pd1000.manifest.json'
    check(hashlib.sha256(p.read_bytes()).hexdigest()==MANIFEST,'Unexpected manifest')
    m,images=D.load_manifest(p)
    check(m['entry']==0x02180000 and b'PD1000-USB-RAM1\0' in b''.join(b for _,b in images),'Missing receiver')
    U.reference_rom()
    probe_bytes()
    if args in ([],['--dry-run']):
        print('Checked RAM recovery package',m['build_id'],'without USB access.')
        return
    check(args in (['--rehearse'],['--loader'],['--stage']) and sys.platform=='darwin' and os.geteuid()==0,'Use Recover.command on macOS.')
    lib=next((str(Path(d)/'libusb-1.0.dylib') for d in ['/opt/homebrew/lib','/usr/local/lib'] if (Path(d)/'libusb-1.0.dylib').is_file()),None)
    check(lib,'Install libusb first.')
    os.environ['KDC_LIBUSB']=U.LIBUSB=lib
    check(not U.SOCKET.exists(),'Close the USB broker first.')
    import apxd
    cam=U.Cam(U.Direct())
    port=None
    if args in (['--rehearse'],['--stage']):
        check(cam.seen()==['1908:3319'],'Expected exactly one running PD1000. No request sent.')
        client=apxd.client()
        try:
            info=client.info()
            previous=args==['--stage'] and info.get('build_id')==PREVIOUS
            paired(info,PREVIOUS if previous else m['build_id'])
            port=client.transport.port
            check(port,'Cannot identify the USB port')
            print('Game verified. Requesting the ROM loader.')
            client.bootrom()
        finally:client.transport.close()
    transfer(cam,args[0],m,images,port)

if __name__=='__main__':
    try:main(sys.argv[1:])
    except U.Error as exc:
        sys.exit(f'USB stopped. No installation. {exc}\nOnce Terminal exits, power off and restart from stock with Launch.command.')
