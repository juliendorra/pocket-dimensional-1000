"""Pack only the trial game, validate the linked receiver, and pin the exact bytes in the offline tool."""
from pathlib import Path
import base64, hashlib, json, os, re, struct, subprocess, sys
here=Path(__file__).resolve().parent
solo=sys.argv[3:]==['--standalone']
if sys.argv[3:] and not solo:raise ValueError('Unknown packaging mode')
build=here.parent/'out'/('standalone' if solo else 'rehearsal')/'printer5/build'
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((build/'pd1000.manifest.json').read_text())
def require(ok,why):
    if not ok: raise ValueError(why)
def digest(data):
    return hashlib.sha256(data).hexdigest()
require(manifest['board']=='vision-211646' and manifest['entry']==0x02180000,'Wrong board or entry')
elf=build/'pd1000.elf'
require(digest(elf.read_bytes())==manifest['elf_sha256'],'ELF mismatch')
dis=subprocess.check_output([sys.argv[2],'-d',elf],text=True)
require(not re.search(r'<apx_spi_(program|erase|write)',dis),'Flash operations in a trial release')
if solo:
    require(not re.search(r'<(pst_|stk_|sensor_|capture_|photo_|apx_sd_|apx_bootrom>|apx_audio_|encounter|game_|ticket>|species>)',dis),'Unexpected peripheral or game code')
    require('PD1000 standalone receiver' in (build/'pd1000.elf').read_bytes().decode('latin1'),'Wrong target')
segments=[]
require(len(manifest['segments'])==2,'Unexpected segment count')
for row,(addr,size) in zip(manifest['segments'],[(0x2180000,131072),(0x2220000,786432)]):
    name=row['file']
    require(Path(name).name==name and row['address']==addr,'Invalid segment mapping')
    raw=(build/name).read_bytes()
    require(0<len(raw)==row['bytes']<=row['memory_bytes']<=size and digest(raw)==row['sha256'],'Segment mismatch')
    segments.append(raw)
# Match executable segment bytes against the actual disassembly, including calls.
def body(name):
    m=re.search(r'^([0-9a-f]+) <'+name+r'>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)',dis,re.M|re.S)
    require(m,'Missing '+name)
    lines=re.findall(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} ){3}[0-9a-f]{2})\s+',m[2],re.M)
    require(lines,'No code for '+name)
    for address,ops in lines:
        offset=int(address,16)-0x2180000
        require(offset>=0 and segments[0][offset:offset+4]==bytes.fromhex(ops),'Code mismatch')
    return m[2]
route=['main','poll','apx_debug_poll','dispatch','pd_receiver']
for name,target in zip(route,route[1:]):
    require(re.search(r'l\.jal\s+[0-9a-f]+ <'+target+'>',body(name)),'Call missing from '+name+' to '+target)
body('pd_receiver')
bid=manifest['build_id']
require(re.fullmatch('[a-f0-9]{16}',bid) and bid.encode() in segments[0] and b'PD1000-USB-RAM1\0' in segments[0],'Missing identity')
data=struct.pack('<8sII16sII',b'PD1TRIAL',211646,1,bid.encode(),*map(len,segments))+b''.join(segments)
release=dict(build=bid,size=len(data),sha=digest(data))
if solo: release['standalone']=True
zig=os.environ.get('ZIG','zig')
subprocess.run([zig,'cc','-target','wasm32-freestanding','-Oz','-nostdlib','-Wl,--no-entry','-Wl,--export=buffer','-Wl,--export=receive','proof.c','-o',str(out/'receiver.wasm')],cwd=here,check=True)
(out/'trial.pd1').write_bytes(data)
(out/'release.json').write_text(json.dumps(release))
def enc(buf):return base64.b64encode(buf).decode()
html=(here/'tool.html').read_text().replace('/*TRANSPORT*/',(here/'transport.js').read_text())
html=html.replace('/*RELEASE*/',json.dumps(release)).replace('PACKAGE_BASE64',enc(data)).replace('WASM_BASE64',enc((out/'receiver.wasm').read_bytes()))
(out/'PD1000-USB.html').write_text(html)
print(release)
