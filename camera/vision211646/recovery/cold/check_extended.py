"""Integration tests with Jonathan's stock-mode emulator. Public inputs only."""
from pathlib import Path
import struct, subprocess, sys, tempfile, zlib
from extended import APP, META, SAVE, CAPACITY, GAME, manifest, compose, BANKS
from review_install import fixtures
from stage import CAM, digest, require
from webusb import WORK, ID

ROM = 'f5b68ff45bff5f4f21c49008ed0a4bcbab01f2a2cb5aeff8f832ee41be460e39'


def cases(base):
    bid, parts = manifest(GAME)
    test = parts.copy()
    # Deterministic test material. Keep the executable exactly as shipped.
    pattern = bytes(range(251))*8000
    test[1] = test[1].ljust(BANKS[1][1], b'\x96')
    test[2] = pattern[:CAPACITY-len(test[0])-len(test[1])]
    full = compose(base,bid,test)
    require(full[SAVE-1] == test[2][-1] and full[SAVE:]==base[SAVE:], 'last byte')
    try:
        compose(base,bid,test,b'x')
    except ValueError as e:
        require(str(e)=='flash capacity', 'guard')
    else:
        raise AssertionError('accepted overflow')
    yield 'ram-full',full,'game',test
    high = compose(base,bid,parts,pattern[:CAPACITY-sum(map(len,parts))])
    yield 'assets-full',high,'game',parts
    yield 'manual-full',high,'tap',None
    for name, pos in [('past-bootstrap',0x7e600),('last-ram',SAVE-1),('last-resource',SAVE-1)]:
        damaged=(high if name=='last-resource' else full).copy()
        damaged[pos]^=1
        yield name,damaged,'dock',None
    for name, offset, value in [('bad-bank',44,0xffffffff),('bad-tail',48,0xffffffff),
                                ('overflow',48,1),('bad-data',20,0xc0001),('wrong-board',4,0)]:
        faulty=full.copy()
        struct.pack_into('<I',faulty,META+offset,value)
        struct.pack_into('<I',faulty,META+52,zlib.crc32(faulty[META:META+52]))
        yield name,faulty,'dock',None


def check(bench,rom,scene,work,base,launcher=ID):
    require(digest(rom.read_bytes())==ROM,'BootROM')
    def run(job):
        name,image,route,parts=job
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            d=Path(tmp)
            (d/'src.bin').write_bytes(image)
            args=[str(bench),'stock','--root',str(work),'--flash',str(d/'src.bin'),
                  '--bootrom',str(rom),'--trace','--sensors','--dvp','--timer3',
                  '--te-ms','16.7','--adc1','812','--paper-sensor','present',
                  '--scene',str(scene),'--head-log','head','--seconds',
                  '7' if route=='game' else '5' if name.startswith(('last','past')) else '3.7']
            if route=='tap': args+=['--key','1:SHUTTER:0.23']
            result=subprocess.run(args,cwd=d,capture_output=True,timeout=140,check=True)
            log=result.stderr.decode(errors='replace')
            (work/(name+'.log')).write_text(log)
            require('EXCEPTION' not in log and 'SD command' not in log and 'entry 02010418' in log
                    and 'entry 02180000' in log and not (d/'head').read_bytes(),name)
            require(('PD1000 '+launcher in log)==(route!='game'),name+' route')
            require(('first frame' in log)==(route=='game'),name+' game')
            if parts:
                ram=(d/'entry.ddr').read_bytes()
                for (address,size),blob in zip(BANKS,parts):
                    start=address-0x2000000
                    require(ram[start:start+size]==blob.ljust(size,b'\0'),name+' RAM')
            require('flash write attempt' not in log,name)
            if route=='tap':require('stage read' not in log,name)
            print(name,route,'passed',flush=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run,cases(base)))


if __name__=='__main__':
    import bench
    root,rom,scene=[Path(p).resolve() for p in sys.argv[1:]]
    work=CAM/'out/extended-bench'
    work.mkdir(exist_ok=True)
    bench.build(root,work,inspect=True)
    check(work/'bench',rom,scene,work,fixtures()[1],'RAM DOCK '+ID)
