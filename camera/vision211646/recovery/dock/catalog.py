"""Pack exact reviewed RAM apps. No arbitrary file or target address in the UI."""
import hashlib,json,struct,sys,re
from pathlib import Path
cam=Path(__file__).resolve().parents[2]
dest=cam/'out/dock/catalog'
dest.mkdir(exist_ok=True,parents=True)
apps=[]
for name,folder,bid,label in [('hunt','rehearsal','6426507d7f1e20f1','POCKET DIMENSIONAL'),('audio','audio-link','792cca214d05a8a5','AUDIO V2')]:
    b=cam/'out'/folder/'printer5/build'
    m=json.loads((b/'pd1000.manifest.json').read_text())
    def require(ok):
        if not ok: raise ValueError('Different or invalid release '+name)
    sha=lambda data:hashlib.sha256(data).hexdigest()
    require(m['board']=='vision-211646' and m['entry']==0x2180000 and m['build_id']==bid)
    require(sha((b/'pd1000.elf').read_bytes())==m['elf_sha256'])
    rows=m['segments']
    require(len(rows)==2)
    parts=[]
    for row,(addr,size) in zip(rows,[(0x2180000,131072),(0x2220000,786432),(0x22e0000,1179648)]):
        require(row['address']==addr and Path(row['file']).name==row['file'])
        part=(b/row['file']).read_bytes()
        require(sha(part)==row['sha256'] and 0<len(part)==row['bytes']<=row['memory_bytes']<=size)
        parts.append(part)
    require(len(parts[0])+len(parts[1])<=0x7e000)
    require(bid.encode() in parts[0] and b'PD1000-USB-RAM1\0' in parts[0])
    dis=(b/'pd1000.disasm').read_text()
    require(not re.search(r'<apx_spi_(program|erase|write)',dis))
    for fn,target in zip(['main','poll','apx_debug_poll','dispatch','pd_receiver'],['poll','apx_debug_poll','dispatch','pd_receiver',None]):
        body=re.search(r'^([0-9a-f]+) <'+fn+r'>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)',dis,re.M|re.S)[2]
        if target:require(re.search(r'l\.jal\s+[0-9a-f]+ <'+target+'>',body))
        ops=re.findall(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} ){3}[0-9a-f]{2})\s+',body,re.M)
        require(ops)
        for pc,inst in ops:
            i=int(pc,16)-0x2180000
            require(i>=0 and parts[0][i:i+4]==bytes.fromhex(inst))
    a=len(parts[0]);extra=len(parts[1]);codec=len(parts[2]) if len(parts)==3 else 0
    data=struct.pack('<8sII16sII',b'PD1TRIAL',211646,1,bid.encode(),a,extra+codec)+b''.join(parts)
    require(len(data)<=1048576)
    (dest/(name+'.pd1')).write_bytes(data)
    apps.append(dict(id=name,build=bid,size=len(data),sha=sha(data),label=label,a=a,b=extra,c=codec))
(dest/'catalog.json').write_text(json.dumps(apps))
(dest/'known.h').write_text('static const struct Game games[]={\n'+''.join(
    '{"%s",{%s,%s,%s},{%s}},\n'%(g['label'],g['a'],g['b'],g['c'],','.join(map(str,bytes.fromhex(g['sha'])))) for g in apps)+'};\n')
print([(a['id'],a['size'],a['sha']) for a in apps])
