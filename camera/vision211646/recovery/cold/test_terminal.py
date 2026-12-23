"""Exercise the unpacked Mac recovery command with a memory-only BLDR model."""
import sys,struct
from pathlib import Path
from types import SimpleNamespace
import contextlib,io
here=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import recover as r
stage=(here.parents[1]/'out/cold/printer5/cold.bin').read_bytes()
m,parts=r.D.load_manifest(r.base/'ram/pd1000.manifest.json')
info=dict(board='vision-211646-jt5295',protocol=1,build_id=m['build_id'])
class Cam:
    def __init__(self,fault):
        self.b=SimpleNamespace(dev=SimpleNamespace(bus=1,port_numbers=(3,)))
        self.mem=bytearray(b'\x11'*0x400000)
        self.mem[0x10418:0x10818]=stage[:1024]
        self.fault=fault
        self.jumped=self.released=False
        self.writes=0
    def wait_loader(self,reference,seconds):
        assert reference==r.U.reference_rom() and seconds in (25,35)
    def read_all(self,addr,n,*args):
        if addr==r.U.ROM_BASE:
            return bytes(n) if self.fault=='rom' else r.U.reference_rom()
        if addr==0x02010418 and self.fault=='stage':return bytes(n)
        if self.fault=='readback' and self.writes:return b'\x88'*n
        return self.mem[addr-0x2000000:addr-0x2000000+n]
    def cmd_out(self,cmd,data):
        fn,addr,mode=struct.unpack_from('<III',cmd,1)
        assert fn==r.U.ROM_FN and mode==0xffffffff and cmd[0]==0xcb
        assert any(a<=addr and addr+len(data)<=a+n for a,n in m['reservations']+[[0x217fff0,16]])
        self.writes+=1
        self.mem[addr-0x2000000:addr-0x2000000+len(data)]=data
    def cmd(self,cmd,*args,**kw):
        assert struct.unpack_from('<III',cmd,1)==(r.U.ROM_FN,0x2000000,0x2180000)
        for a,b in parts:assert self.read_all(a,len(b))==b
        self.jumped=True
    def release(self):self.released=True

r.wait_for_sdk=lambda *a,**kw:(SimpleNamespace(close=lambda:None),info)
for mode,fault in [('--loader','rom'),('--loader','stage'),('--rehearse','readback'),
                   ('--rehearse','port'),('--loader',None),('--rehearse',None)]:
    c=Cam(fault)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r.transfer(c,mode,m,parts,'1-2' if fault=='port' else '1-3')
    except (SystemExit,r.U.Error):
        assert fault and not c.jumped
        if fault!='readback':assert c.writes==0
    else:
        assert not fault and c.jumped
    assert c.released
print('RAM-only transfer, stage and port identification, ROM check and readback passed')

# Reattach on the same physical port twice. Neither leg may depend on the
# game image remaining in either of its windows.
class StageCam(Cam):
    tests=0
    lost=False
    def read_all(self,addr,n,*args):
        if self.tests==1 and addr==r.D.RAM_BASE and self.fault in ('recover','lost') and not self.lost:
            self.lost=True
            if self.fault=='lost':self.mem[0x180000]^=1
            raise r.U.UsbError('[Errno 19] No such device')
        return super().read_all(addr,n,*args)
    def cmd(self,cmd,*args,**kw):
        assert struct.unpack_from('<III',cmd,1)==(r.U.ROM_FN,0x2000000,0x2180000)
        code=r.probe_bytes()
        if self.read_all(0x2180000,len(code))!=code:
            return super().cmd(cmd,*args,**kw)
        marker=struct.unpack('<I',self.read_all(0x2220010,4))[0]
        assert marker==(0x32504154 if self.tests else 0)
        assert not any(self.read_all(0x2220000,16)) and not any(self.read_all(0x2220014,0xc0000-20))
        assert not any(self.read_all(0x2180000+len(code),0x20000-len(code)))
        self.tests+=1
        reason=2 if self.tests==1 or self.fault=='miss' else 1
        if self.fault=='moved':self.b.dev.port_numbers=(4,)
        if self.fault!='stale':
            struct.pack_into('<4I',self.mem,0x220000,0x32524450,reason,reason^0xffffffff,211646)
r.time.sleep=lambda n:None
for fault in [None,'miss','stale','moved','recover','lost']:
    c=StageCam(fault)
    with contextlib.redirect_stdout(io.StringIO()) as log:
        try:r.transfer(c,'--stage',m,parts,'1-3')
        except SystemExit as exc:
            assert fault and c.jumped==(fault=='miss'),exc
        else:assert fault in (None,"recover") and c.jumped
    assert c.released and c.tests==(1 if fault in ('moved','stale','lost') else 2)
    assert ('BOTH STAGE ROUTES VERIFIED IN RAM' in log.getvalue())==(fault in (None,"recover"))
print('Two RAM stage routes, missed key, stale response, port change and game reload passed')
