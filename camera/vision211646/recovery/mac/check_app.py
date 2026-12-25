"""Offline preflight and universal executable page hashes. No attached USB device."""
import sys, zipfile, struct, hashlib, plistlib
from pathlib import Path
import bridge
def check_launcher_layout(image):
    """Check the linked Objective-C offsets in one unstripped Mach-O slice."""
    pos=32
    segments=[]
    for _ in range(struct.unpack_from('<I',image,16)[0]):
        cmd,size=struct.unpack_from('<II',image,pos)
        if cmd==0x19:  # LC_SEGMENT_64
            addr,_,fileoff,length=struct.unpack_from('<4Q',image,pos+24)
            segments.append((addr,fileoff,length))
        elif cmd==2:  # LC_SYMTAB
            symoff,count,strings=struct.unpack_from('<3I',image,pos+8)
        pos+=size
    offsets={}
    for i in range(count):
        nameoff,_,_,_,address=struct.unpack_from('<IBBHQ',image,symoff+16*i)
        name=image[strings+nameoff:image.index(b'\0',strings+nameoff)]
        if name.startswith(b'_OBJC_IVAR_$_Launcher.'):
            pos=next(f+address-a for a,f,n in segments if a<=address<a+n)
            offsets[name.split(b'.')[-1]]=struct.unpack_from('<I',image,pos)[0]
    # The first word belongs to NSObject. ARC will release the old
    # value of window during its very first assignment.
    assert offsets[b'window']==8 and offsets[b'body']==16, offsets
    assert min(offsets.values())==8 and len(set(offsets.values()))==len(offsets)

def check_binary(data, launcher=False):
    read=lambda fmt,b,i:struct.unpack_from(fmt,b,i)
    assert read('>II',data,0)==(0xcafebabe,2)
    assert {read('>I',data,8+20*i)[0] for i in range(2)}=={0x01000007,0x0100000c}
    for i in range(2):
        off,n=read('>II',data,16+i*20)
        image=data[off:off+n]
        if launcher: check_launcher_layout(image)
        pos=32
        for _ in range(read('<I',image,16)[0]):
            cmd,size=read('<II',image,pos)
            if cmd==29:break
            pos+=size
        assert cmd==29
        at=read('<I',image,pos+8)[0]
        assert read('>I',image,at)[0]==0xfade0cc0
        # Libraries targeting older macOS also carry a legacy directory.
        # Verify the SHA-256 directory regardless of its slot.
        slots=read('>I',image,at+8)[0]
        dirs=[at+read('>I',image,at+16+j*8)[0] for j in range(slots)]
        directory=next(d for d in dirs if read('>I',image,d)[0]==0xfade0c02 and image[d+37]==2)
        start,_,_,count,limit=read('>5I',image,directory+16)
        length,kind,_,exp=read('4B',image,directory+36)
        assert length==32 and kind==2 and limit==at
        page=1<<exp
        assert count==(limit+page-1)//page
        for j in range(count):
            digest=hashlib.sha256(image[j*page:min(limit,(j+1)*page)]).digest()
            k=directory+start+j*32
            assert digest==image[k:k+32]
with zipfile.ZipFile(Path(sys.argv[1])) as z:
    root='Pocket Dimensional.app/Contents/'
    info=plistlib.loads(z.read(root+'Info.plist'))
    assert hashlib.sha256(z.read(root+'Resources/Kit.zip')).hexdigest()==bridge.ARCHIVE
    check_binary(z.read(root+'MacOS/'+info['CFBundleExecutable']), launcher=True)
    assert z.getinfo(root+'Resources/Terminal.command').external_attr >> 16 & 0o111
    assert z.read(root+'Resources/bridge.py')==Path(bridge.__file__).read_bytes()
    rt=root+'Resources/Runtime/'
    assert z.getinfo(rt+'bin/python3.12').external_attr >> 16 & 0o111
    for part in ('lib/python3.12/os.py','lib/python3.12/encodings/__init__.py',
                 'lib/python3.12/lib-dynload/_ctypes.cpython-312-darwin.so',
                 'lib/libusb-1.0.dylib', 'libusb-COPYING.txt'):
        assert z.getinfo(rt+part).file_size
    binaries=[name for name in z.namelist() if name.startswith(rt) and name.endswith(('.so','.dylib','/bin/python3.12'))]
    for name in binaries:
        check_binary(z.read(name))
print(f'PASS kit, Launcher layout, {len(binaries)} runtime binaries and code page hashes, both architectures')
