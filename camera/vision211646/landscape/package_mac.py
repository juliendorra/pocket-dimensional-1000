"""Rebind the previous verified 211646 launcher to the local RAM build."""
import hashlib, json, shutil, sys, tempfile, subprocess
from pathlib import Path
src,output=map(Path,sys.argv[1:])
build=Path(__file__).resolve().parents[1]/'out/landscape/printer5/build'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as tmp:
    target=Path(tmp)/output.stem
    shutil.copytree(src,target,ignore=shutil.ignore_patterns('ram','__pycache__','.DS_Store'))
    ram=target/'ram'
    ram.mkdir()
    manifest='pd1000.manifest.json'
    conf=json.loads((build/manifest).read_text())
    assert conf['board']=='vision-211646' and conf['entry']==0x02180000
    for name in [manifest]+[seg['file'] for seg in conf['segments']]:
        assert Path(name).name==name
        shutil.copyfile(build/name,ram/name)
    launch=target/'launch.py'
    old=json.loads((src/'ram'/manifest).read_text())['build_id']
    launch.write_text(launch.read_text().replace(digest(src/'ram'/manifest),digest(ram/manifest)).replace(old,conf['build_id']))
    readme=target/'README.txt'
    s=readme.read_text()
    s=s[:s.index('Build ')]+f"""Build {conf['build_id']} · C · indexless · landscape · RAM only.
Uses the printer5 hardware drivers from Jonathan Perret 9dde170. This build
can drive the real print head despite the SDK manifest's generic printer flag.
Tested in the emulator and by launcher dry run only. No physical Mac or camera
test. Use a separate backed-up card, not a console card with valuable data.
Do not format or hot-swap. Never disconnect during transfer or printing.
French by default. Tap M for English, hold M for sound. Hold BACK to switch
lens. UP toggles the experimental steady lamp while aiming. It turns off
after 30 s or after exposure. Switch it off if the camera gets warm.
Capture with SHUTTER or PRINT. Wait for the analysis. Press BACK to
discard, or press and release SHUTTER or PRINT again to print on real paper.
The receipt expires after 60 seconds. Printouts are landscape. Rotate to read.

"""+s[s.index('On macOS'):]
    s=s.replace('Only try PRINT','Only confirm printing').replace('from\nrust-sdk/pd1000/build.', 'built with\nhttps://github.com/juliendorra/pocket-dimensional-1000/tree/main/camera/vision211646/landscape.')
    readme.write_text(s)
    (target/'SDK-LICENSE').write_bytes((src.parent.parent.parent/'vision-print-cam/appotech-sdk/LICENSE').read_bytes())
    files=sorted(p for p in target.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    (target/'SHA256SUMS').write_text(''.join(f'{digest(f)}  ./{f.relative_to(target)}\n' for f in files))
    subprocess.run(['zsh','Launch.command','--dry-run'],cwd=target,check=True)
    shutil.make_archive(str(output.with_suffix('')),'zip',tmp,target.name)
