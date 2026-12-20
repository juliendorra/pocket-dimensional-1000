"""Host checks for the exact board raster, independent of cross compilation."""
from pathlib import Path
import io
import tempfile
from PIL import Image
from stock import build, develop, encode


with tempfile.TemporaryDirectory() as tmp:
    lib=build(Path(tmp)/'libpd.so')
    flat=Image.new('L',(320,240),100)
    try:
        develop(lib,flat)
    except ValueError as exc:
        assert 'No resonance' in str(exc)
    else:
        raise AssertionError('Flat field was printable')
    frame=Image.frombytes('L',(320,240),bytes(42+132*((x//6+y//9)&1)+(x//5)
                                             for y in range(240) for x in range(320)))
    first=develop(lib,frame)
    assert not lib.matched()
    second=develop(lib,frame,True)
    assert lib.matched()
    assert first.tobytes()[:384*512]==second.tobytes()[:384*512]
    assert first.tobytes()[384*512:]!=second.tobytes()[384*512:]
    assert len(first.getcolors())==33
    assert first.getextrema()==(0,255)
    jpg=Image.open(io.BytesIO(encode(first)))
    assert jpg.size==(672,384) and jpg.format=='JPEG' and 'progression' not in jpg.info
    print('Flat field rejected. 33 gray levels, repeated capture, bilingual readings and JPEG passed.')
