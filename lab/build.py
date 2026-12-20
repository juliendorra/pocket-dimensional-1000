"""Rebuild the self-contained review sheet, using Commons thumbnails on disk."""
from pathlib import Path
from base64 import b64encode
from urllib.request import urlopen,Request
import json
root=Path(__file__).resolve().parent
def enc(p):return b64encode(p.read_bytes()).decode('ascii')
rows=json.loads((root/'credits.json').read_text())
assert len(rows)==100 and len({r['id'] for r in rows})==100
for m in rows:
    file=root/'photos'/f"{m['id']}.jpg"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        req=Request(m['url'],headers={'User-Agent':'PocketDimensionalTest/1.0 (https://github.com/juliendorra/pocket-dimensional-1000)'})
        data=urlopen(req,timeout=25).read()
        if not data.startswith(b'\xff\xd8'):raise ValueError(m['url'])
        file.write_bytes(data)
    m['data']='data:image/jpeg;base64,'+enc(file)
game=(root.parent/'web/game.js').read_text()
dither=game[game.index(' // Serpentine'):game.index(" canvas.getContext('2d').putImageData")]
page=(root/'lab.html').read_text().replace('/*DITHER*/',dither).replace('WASM64',enc(root/'lab.wasm')).replace('/*PHOTOS*/',json.dumps(rows,ensure_ascii=False).replace('</','<\\/'))
(root/'preview.html').write_text(page)
