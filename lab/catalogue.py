"""Rebuild the controlled frames used in the web atlas from the photo corpus."""
from pathlib import Path
import json,sys
from PIL import Image,ImageOps
sys.path.insert(0,str(Path(__file__).parent/'recognition'))
from colour import planes
root=Path(__file__).resolve().parents[1]
src=root/'lab'
target=root/'web/atlas'
credits={i['id']:i for file in ('credits','places') for i in json.loads((src/(file+'.json')).read_text())}
pages=[]
for n,key in enumerate([53865276,196349932,145182348,91703788,141537463,21812183,
                        42916351,3431845,21110545,133062846,118235806,56244351],1):
    with Image.open(src/'photos'/f'{key}.jpg') as photo:
        frame=ImageOps.fit(ImageOps.exif_transpose(photo).convert('RGB'),(800,600)).crop((80,60,720,540))
        y,vu=planes(frame)
        (target/f'{n}.bin').write_bytes(y.tobytes()+vu.tobytes())
    pages.append({k:credits[key][k] for k in ('title','author','source','terms','license')})
(target/'sources.json').write_text(json.dumps(pages,indent=2,ensure_ascii=False)+'\n')
