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
for module in ('zone.wasm','landmarks.wasm'):
    js = js.replace(repr(module), repr(data(module,'application/wasm')))
html = (web / 'index.html').read_text().replace('<script src="game.js"></script>', '<script>'+js+'</script>')
html = html.replace('<script src="thermal.js"></script>', '<script>'+(web/'thermal.js').read_text()+'</script>')
html = html.replace('<script src="panel.js"></script>', '<script>'+(web/'panel.js').read_text()+'</script>')
html = html.replace('<script src="resonance.js"></script>', '<script>'+(web/'resonance.js').read_text()+'</script>')
html = html.replace("camera.png",data("camera.png","image/png"))
if (web/'printer.wav').is_file():
    html = html.replace('data-printer-audio="printer.wav"', 'data-printer-audio="'+data('printer.wav','audio/wav')+'"')
html = html.replace('<link rel="stylesheet" href="style.css">', '<style>'+(web/'style.css').read_text()+'</style>')
(root.parent/'Pocket-Dimensional-1000.html').write_text(html)
with ZipFile(root.parent/'Pocket-Dimensional-1000.zip','w',ZIP_DEFLATED) as z:
    for folder in ('web','core','camera','lab','art'):
        for src in sorted((root/folder).rglob('*')):
            if src.is_file() and 'out' not in src.parts and 'photos' not in src.parts and '__pycache__' not in src.parts and src.name not in ('preview.html','places.html'):
                z.write(src,src.relative_to(root))
    for name in ('README.md','DEVLOG.md','Makefile','package.py'):
        z.write(root/name,name)
    z.writestr('Pocket-Dimensional-1000.html',html)
