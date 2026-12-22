"""Exercise the host protocol without a camera. Pass the public stock dump path."""
import struct,sys,contextlib,io
from pathlib import Path
import audit
raw=Path(sys.argv[1]).read_bytes()
rom=bytes(65536)
class Device:
    calls=0
    def __init__(self,mode):self.mode=mode
    def stock_session(self):pass
    def enter_loader(self,ref):assert ref==rom
    def read_all(self,a,n):return b'' if self.mode=='rom' else rom
    def sram_write(self,a,b):
        if a==0x2000:self.blob=b
        else:
            assert a==0x3400
            magic,_,self.cmd,self.addr,self.n,_,_=struct.unpack('<7I',b)
            assert magic==0x52585041 and self.cmd in (0,1)
    def launch(self,e,q):
        assert (e,q)==(0x2000,0x3400)
        if self.cmd==1 and not self.addr:self.calls+=1
    def rom_read(self,a,n):
        if a==0x2000:return self.blob
        if a==0x3414:return bytes(4)
        assert a==0x341c and n==self.n
        if not self.cmd:return bytes.fromhex('ffff15' if self.mode=='id' else self.mode if self.mode=='5e4015' else '856015')
        if self.mode=='partial':return b''
        if self.mode=='unstable' and self.calls==2 and self.addr==0:return b'X'*n
        return raw[self.addr:self.addr+n]
with contextlib.redirect_stdout(io.StringIO()):
    for mode in ['rom','id','partial','unstable','856015','5e4015']:
        dev=Device(mode)
        try:
            chip,copies=audit.read_chip(dev,rom,b'reader')
        except ValueError:
            assert mode in ('rom','id','partial','unstable')
            if mode in ('id','rom'):assert dev.calls==0
        else:
            assert mode==chip and copies==[raw,raw]
inv=audit.inventory(raw)
report=audit.compare(raw,inv,chip,rom)
assert '0 of 512 sectors differ' in report and 'checksum OK' in report
alt=bytearray(raw)
alt[0x1f8000]^=1
alt[0x1f8200]=0
alt[0x5258]^=1
text=audit.compare(alt,inv,chip,rom)
assert '2 of 512 sectors differ' in text and 'DIFF Settings routines' in text and 'checksum UNVERIFIED' in text and 'bytes 1 of' in text
print('Full read loops, ROM and ID mismatch, truncation, unstable reads and sector comparison passed.')
