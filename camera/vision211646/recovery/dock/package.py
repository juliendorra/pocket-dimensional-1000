"""Bundle only the verified 211646 RAM launcher and the RAM dock."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, tempfile

src, upstream, output = (Path(a).resolve() for a in sys.argv[1:])
build = Path(__file__).resolve().parents[2] / 'out/dock/printer5/build'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

with tempfile.TemporaryDirectory() as tmp:
    target = Path(tmp) / output.stem
    checks = src / 'SHA256SUMS'
    assert digest(checks) == 'cd1c281f33c2f3967de605e372a44766af23f061e44eb04b2f546ac96c8f2459'
    for row in checks.read_text().splitlines():
        sha, file = row.split()
        assert digest(src / file) == sha
        if file.startswith('./ram/'):
            continue
        dest = target / file
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src / file, dest)
    ram = target / 'ram'
    ram.mkdir()
    manifest = 'pd1000.manifest.json'
    conf = json.loads((build / manifest).read_text())
    assert conf['board'] == 'vision-211646' and conf['entry'] == 0x02180000
    assert conf['capabilities'] == {'cameras': 1, 'printer': False} and conf['build_id']=='98dbf0ba574e6716'
    for name in [manifest] + [seg['file'] for seg in conf['segments']]:
        assert Path(name).name == name
        shutil.copyfile(build / name, ram / name)
    launch = target / 'launch.py'
    old = json.loads((src / 'ram' / manifest).read_text())['build_id']
    code = launch.read_text().replace(digest(src/'ram'/manifest), digest(ram/manifest))
    launch.write_text(code.replace(old, conf['build_id']).replace('Pocket Dimensional 1000', 'PD1000 WebUSB RAM'))
    readme = target / 'README.txt'
    orig = readme.read_text()
    steps = orig[orig.index('On macOS'):orig.index('6. Aim')]
    credits = orig[orig.index('Source and licensing'):].replace('rust-sdk/pd1000/build', 'camera/vision211646/out/dock/printer5/build')

    readme.write_text(f'''WebUSB RAM · 211646 ONLY · {conf["build_id"]}
Temporary. One app per power cycle. Experimental. Operational verification
on the camera is pending. No installer. Take care with real printer and audio.

{steps}
6. Wait for READY. Open the matching local selector for this build
   using desktop Chrome or Edge. Choose an app then Upload. Select JT5295 SDK Debug.
7. Wait for HASH OK and check the title on the camera. Tap and release SHUTTER
   to start. Confirm the running application on the page. Do not disconnect.
   Keep the cable and card in place. No automatic printing. PRINT can drive
   the actual print head. For Audio, keep away from ears and pets. Use low volume.
8. To switch apps, hold POWER for 3 seconds when idle, wait for shutdown, then
   repeat the RAM launch from stock with the card volumes unmounted.
   Never interrupt a transfer or printing. Do not run Stage.command in this mode.

FR · À READY, ouvrez la page locale de cette version dans Chrome sur Mac. Choisissez une
application et transférez-la. Vérifiez le nom et HASH OK, puis appuyez
et relâchez le déclencheur. Gardez le câble et la carte en place jusqu’à
l’arrêt. Aucun changement permanent.

{credits}''')
    shutil.copyfile(upstream/'appotech-sdk/LICENSE', target/'SDK-LICENSE')
    files = sorted(p for p in target.rglob('*') if p.is_file())
    (target/'SHA256SUMS').write_text(''.join(f'{digest(f)}  ./{f.relative_to(target)}\n' for f in files))
    subprocess.run(['zsh','Launch.command','--dry-run'],cwd=target,check=True)
    shutil.make_archive(str(output.with_suffix('')),'zip',tmp,target.name)
