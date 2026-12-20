"""Rebuild the self-contained review sheet, using Commons thumbnails on disk."""
from pathlib import Path
from base64 import b64encode
from urllib.request import urlopen,Request
import argparse,json
root=Path(__file__).resolve().parent
def enc(p):return b64encode(p.read_bytes()).decode('ascii')
parser=argparse.ArgumentParser()
parser.add_argument('--places',action='store_true',help='Build the 200 additional Commons photos')
opts=parser.parse_args()
rows=json.loads((root/('places.json' if opts.places else 'credits.json')).read_text())
assert len(rows)==len({r['id'] for r in rows})==(200 if opts.places else 100)
for m in rows:
    file=root/'photos'/f"{m['id']}.jpg"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        req=Request(m['url'],headers={'User-Agent':'PocketDimensionalTest/1.0 (https://github.com/juliendorra/pocket-dimensional-1000)'})
        data=urlopen(req,timeout=25).read()
        if not data.startswith(b'\xff\xd8'):raise ValueError(m['url'])
        file.write_bytes(data)
    m['data']='data:image/jpeg;base64,'+enc(file)
thermal=(root.parent/'web/thermal.js').read_text()
page=(root/'lab.html').read_text().replace('/*THERMAL*/',thermal).replace('PRIOR64',enc(root/'previous.wasm')).replace('WASM64',enc(root/'lab.wasm')).replace('/*PHOTOS*/',json.dumps(rows,ensure_ascii=False).replace('</','<\\/'))
(root/('places.html' if opts.places else 'preview.html')).write_text(page.replace('PHOTOCOUNT',str(len(rows))))
