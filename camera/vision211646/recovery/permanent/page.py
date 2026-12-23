"""Generate offline and local-file WebUSB pages. No telemetry or remote files."""
import base64
from firmware import *
bid,base=base_image()
require((WORK/'recovery.fixture').read_bytes()==base,'rebuild firmware')
data={'updater':bid,'apps':[]}
for name,path in [('hunt',GAME),('audio',AUDIO)]:
    identity,blob=package(base,path)
    require((WORK/(name+'.pd2')).read_bytes()==blob,'package mismatch')
    data['apps'].append(dict(id=identity,sha=digest(blob),base64=base64.b64encode(blob).decode()))
transport=(here.parent/'transport.js').read_text()
transport=transport[:transport.index('async function inspect')]+transport[transport.index('function timed'):transport.index('function simulator')]
transport=transport.replace('Run the matching test build first','Unexpected updater ID')
template=(here/'page.html').read_text().replace('/* TRANSPORT */',transport)
html=template.replace('/* DATA */',json.dumps(data))
public=template.replace('/* DATA */',json.dumps({'updater':bid,'apps':[]}))
(WORK/'local-files.html').write_text(public)
(WORK/'PD1000-Update.html').write_text(html)
