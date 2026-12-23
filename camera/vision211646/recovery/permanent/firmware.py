"""Offline build. Never creates a whole-chip installation file for USB."""
import json, sys, struct
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'cold'))
import stage
from stage import digest, CAM, require
from webusb import META, APP
DOCK=0x17800
from extended import compose, manifest, GAME, SAVE
from review_install import PUBLIC, SELECTOR, ENTRY

WORK=CAM/'out/permanent'
BUILD=CAM/'out/updater/printer5/build'
MANIFEST=BUILD/'pd1000.manifest.json'
AUDIO=CAM/'out/audio-link/printer5/build/pd1000.manifest.json'


def package(base,path):
    bid,parts=manifest(path)
    image=compose(base,bid,parts)
    return bid,bytes(image[META:META+56]+image[APP:APP+sum(map(len,parts))])


def base_image():
    stock=(WORK/'dumps/stock-flash.bin').read_bytes()
    require(digest(stock)==PUBLIC,'reference')
    code=(WORK/'printer5/cold.bin').read_bytes()
    bid,parts=manifest(MANIFEST)
    dock=b''.join(parts)
    require(len(code)<=DOCK-SELECTOR and len(dock)<=META-DOCK and not parts[2],'layout')
    # Reuse the checks for the original bootstrap, entry word and ROM mapping.
    image=stage.image(stock,code,meta=META)
    image[META:]=stock[META:]
    image[DOCK:DOCK+len(dock)]=dock
    require(image[:ENTRY]==stock[:ENTRY] and image[ENTRY+4:SELECTOR]==stock[ENTRY+4:SELECTOR]
            and image[META:]==stock[META:],'preservation')
    return bid,image


def build(root,prefix):
    bid,parts=manifest(MANIFEST)
    code=stage.compile_stage(root,prefix,web=parts[:2],work=WORK,dock_at=DOCK)
    _,image=base_image()
    require(digest(b''.join(parts)) in (WORK/'printer5/dock.h').read_text() or
            bytes.fromhex(digest(b''.join(parts))) in code,'unpaired recovery')
    # These are data for the stock-mode bench, never a generic flash download.
    (WORK/'recovery.fixture').write_bytes(image)
    for name,path in [('hunt',GAME),('audio',AUDIO)]:
        app,data=package(image,path)
        (WORK/(name+'.pd2')).write_bytes(data)
        print(name,app,len(data),digest(data))
    print('Selector',len(code),'Updater',bid,len(b''.join(parts)))

if __name__=='__main__':
    build(*[Path(p).resolve() for p in sys.argv[1:3]])
