"""Verify the ad hoc code page hashes on both architectures."""
import hashlib
import struct
import sys
import zipfile

def check_binary(data):
    read=lambda fmt,b,i:struct.unpack_from(fmt,b,i)
    assert read('>II',data,0)==(0xcafebabe,2)
    assert {read('>I',data,8+20*i)[0] for i in range(2)}=={0x01000007,0x0100000c}
    for i in range(2):
        off,n=read('>II',data,16+i*20)
        image=data[off:off+n]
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


def verify_runtime(z):
    rt='PD1000-Mac/Support/Runtime/'
    assert z.getinfo(rt+'bin/python3.12').external_attr >> 16 & 0o111
    for part in ('lib/python3.12/os.py','lib/python3.12/encodings/__init__.py',
                 'lib/python3.12/lib-dynload/_ctypes.cpython-312-darwin.so',
                 'lib/libusb-1.0.dylib', 'libusb-COPYING.txt'):
        assert z.getinfo(rt+part).file_size
    binaries=[name for name in z.namelist() if name.startswith(rt) and name.endswith(('.so','.dylib','/bin/python3.12'))]
    for name in binaries:
        check_binary(z.read(name))
    return len(binaries)


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as z:
        print(f'PASS {verify_runtime(z)} runtime binaries, both architectures')
