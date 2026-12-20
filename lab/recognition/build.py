"""Bundle the two WebAssembly matchers and a CC0 reference in one local file."""
import argparse, base64, json, os, shutil, subprocess, tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
lab=here.parent
core=lab.parent/'core'
def encode(p):
    return base64.b64encode(p.read_bytes()).decode('ascii')
def build(path,variant):
    dest=path/variant
    dest.mkdir()
    for f in [core/'hunt.c',*core.glob('*.h')]:shutil.copyfile(f,dest/f.name)
    if variant=='local':shutil.copyfile(here/'local.h',dest/'place.h')
    exports=['buffer','encounter','matched','forget','morphology','scan']
    out=dest/'hunt.wasm'
    subprocess.run([os.environ.get('ZIG','zig'),'cc','-target','wasm32-freestanding','-Oz','-nostdlib',
                    '-Wl,--no-entry',*['-Wl,--export='+n for n in exports],'-o',out,dest/'hunt.c'],check=True)
    return encode(out)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--places',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        modules={v:build(Path(tmp),v) for v in ['old','local']}
    page=(here/'compare.html').read_text().replace('/*MODULES*/',json.dumps(modules))
    img=lab/'photos/152390327.jpg'
    rows=json.loads((lab/'places.json').read_text()) if args.places else []
    for r in rows:
        # Use the exact field.py luma input. A second JPEG resampling in
        # the browser can change an ambiguous match (e.g. the Brooklyn grid).
        from PIL import Image,ImageOps
        with Image.open(lab/'photos'/f"{r['id']}.jpg") as im:
            plane=ImageOps.fit(ImageOps.exif_transpose(im).convert('L'),(320,240))
            r['data']='y8,'+base64.b64encode(plane.tobytes()).decode('ascii')
    page=page.replace('/*PLACES*/',json.dumps(rows,ensure_ascii=False).replace('</','<\\/'))
    out=lab.parent.parent/('PD1000-Field.html' if rows else 'PD1000-Recognition.html')
    out.write_text(page.replace('PHOTO64',encode(img)))
    print(out)
