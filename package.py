"""Bundle the simulator for offline play and distribute the editable project."""
import base64
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
web = root / 'web'
def data(name, mime):
    encoded = base64.b64encode((web / name).read_bytes()).decode('ascii')
    return 'data:' + mime + ';base64,' + encoded

js = (web / 'game.js').read_text()
js = js.replace("'hunt.wasm'", repr(data('hunt.wasm','application/wasm')))
html = (web / 'index.html').read_text().replace('<script src="game.js"></script>', '<script>'+js+'</script>')
html = html.replace("vision.png",data("vision.png","image/png"))
if (web/'printer.wav').is_file():
    html = html.replace('data-printer-audio="printer.wav"', 'data-printer-audio="'+data('printer.wav','audio/wav')+'"')
html = html.replace('<link rel="stylesheet" href="style.css">', '<style>'+(web/'style.css').read_text()+'</style>')
(root.parent/'PHASME.html').write_text(html)
with ZipFile(root.parent/'PHASME.zip','w',ZIP_DEFLATED) as z:
    for folder in ('web','core','camera'):
        for src in sorted((root/folder).glob('*')):
            if src.is_file():
                z.write(src,src.relative_to(root))
    for name in ('README.md','Makefile','package.py'):
        z.write(root/name,name)
    z.writestr('PHASME.html',html)
