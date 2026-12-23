"""Generate one self-contained updater with a curated set of application packages."""
import base64, hashlib, json, pathlib, sys
root=pathlib.Path(__file__).resolve().parent
def render(source, dest):
    config=json.loads(source.read_text())
    for game in config['apps']:
        blob=(source.parent/game.pop('file')).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=game['sha'] or blob[28:44]!=game['id'].encode():
            raise ValueError('Package differs from reviewed release')
        game['base64']=base64.b64encode(blob).decode()
    config['licenses']=(source.parent/'licenses.txt').read_text()
    transport=(root.parent/'transport.js').read_text()
    transport=transport[:transport.index('async function inspect')]+transport[transport.index('function timed'):transport.index('function simulator')]
    transport=transport.replace('Run the matching test build first','Unexpected updater ID')
    output=(root/'page.html').read_text().replace('/* TRANSPORT */',transport)
    output=output.replace('/* COVER */',(source.parent/'covers.js').read_text())
    dest.write_text(output.replace('/* DATA */',json.dumps(config,ensure_ascii=False).replace('<',r'\u003c')))
if __name__=='__main__':
    render(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
