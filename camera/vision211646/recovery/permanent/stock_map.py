"""Public stock image only. Inventory media signatures and trace stock SPI reads."""
from firmware import *
import bench, re, io, wave
from PIL import Image
root,rom=[Path(v).resolve() for v in sys.argv[1:3]]
p=(root/'dumps/stock-flash.bin').read_bytes()
require(digest(p)==PUBLIC,'reference')
directory=0x7fa00
first=struct.unpack_from('<I',p,directory)[0]
require(first%8==0 and first//8==77,'asset count')
cursor=directory+first
groups={}
for i in range(first//8):
    offset,size=struct.unpack_from('<II',p,directory+8*i)
    require(directory+offset==cursor and 0<size<=SAVE-cursor,'asset bounds')
    blob=p[cursor:cursor+size]
    kind='other'
    if blob.startswith((b'BM', b'\xff\xd8\xff')):
        with Image.open(io.BytesIO(blob)) as im:
            im.load()
            kind=im.format
    elif blob.startswith(b'RIFF'):
        with wave.open(io.BytesIO(blob)) as wav:
            require(wav.getcomptype()=='NONE','PCM')
        kind='WAVE'
    groups.setdefault(kind,[]).append(size)
    cursor+=size
require(cursor==0x1f7d60,'asset end')
for name,sizes in groups.items():
    print(name,len(sizes),sum(sizes),'bytes')
erased=[i for i in range(0,SAVE,4096) if p[i:i+4096]==b'\xff'*4096]
require(len(erased)==12 and all(0x1475bb<=i and i+4096<=0x17f9f1 for i in erased),'BMP')
print('All 12 erased sectors inside the 320 x 240 BMP')
def observe(src):
    soc=src/'soc.rs'
    code=soc.read_text()
    anchor='self.flash_address = self.flash_address << 8 | out;'
    soc.write_text(code.replace(anchor,anchor+'''
                    if n==3 && self.flash_address>=0x7e600 {
                        crate::elog!(self,"asset read {:06x}",self.flash_address);
                    }''',1))
work=CAM/'out/stock-map'
work.mkdir(exist_ok=True)
bench.build(root,work,instrument=observe)
import subprocess
log=subprocess.run(['./bench','stock','--root',str(root),'--bootrom',str(rom),'--trace','--seconds','4'],
        capture_output=True,check=True,cwd=work,timeout=140).stderr.decode(errors='replace')
(work/'boot.log').write_text(log)
addresses=re.findall('asset read (......)',log)
print(len(addresses),'asset reads',list(dict.fromkeys(addresses))[:50])
