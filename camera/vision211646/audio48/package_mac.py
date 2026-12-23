"""Bundle only the verified 211646 RAM launcher and this Audio build."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, tempfile

link = sys.argv[4:] == ['--link']
if sys.argv[4:] and not link: raise ValueError('Unknown package mode')
src, upstream, output = (Path(a).resolve() for a in sys.argv[1:4])
build = Path(__file__).resolve().parents[1] / ('out/audio-link' if link else 'out/audio48') / 'printer5/build'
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
    assert conf['capabilities'] == {'cameras': 2, 'printer': True}
    for name in [manifest] + [seg['file'] for seg in conf['segments']]:
        assert Path(name).name == name
        shutil.copyfile(build / name, ram / name)
    launch = target / 'launch.py'
    old = json.loads((src / 'ram' / manifest).read_text())['build_id']
    code = launch.read_text().replace(digest(src/'ram'/manifest), digest(ram/manifest))
    launch.write_text(code.replace(old, conf['build_id']).replace('Pocket Dimensional 1000', 'PD1000 Audio 48'))
    readme = target / 'README.txt'
    orig = readme.read_text()
    steps = orig[orig.index('On macOS'):orig.index('6. Aim')]
    credits = orig[orig.index('Source and licensing'):].replace('rust-sdk/pd1000/build', 'camera/vision211646/out/audio48/printer5/build')
    command = target / 'Launch.command'
    command.write_text(command.read_text().replace(
        'This experimental build can operate the thermal printer. No automatic print.',
        'Muted audio clock test. Press SHUTTER on the camera to allow brief microphone capture.'))
    readme.write_text(f"""PD1000 Audio 48 | Vision Print Camera 211646 ONLY
Build {conf['build_id']} · Experimental, RAM only. Power cycling returns to stock.
No flash, SD, image sensor or printer operations in the test. Stock startup
still needs a compatible backed-up card. Leave it inserted until power-off.
Mac USB and physical camera testing pending.

{steps}
6. Wait for the test screen. M switches between French and English.
   Press SHUTTER once to start. The probe briefly samples the microphone.
   It sends only zeros to the muted speaker. It saves and uploads no sound.
   Use a quiet space, no headphones, keep the speaker away from your ear.
7. Photograph the four result rows after the test. Keep errors in the photo.
   DAC is the speaker path. MIC is the microphone. Each runs at the normal
   32 kHz first. A failed baseline skips that path's 48 kHz trial.
   OK refers only to the sample timing, not acoustic bandwidth.
8. With results visible hold POWER for 3 seconds. Unplug after power-off.

Sur l'appareil
Attendez l'écran du test puis appuyez une fois sur le déclencheur.
Le micro est actif quelques secondes. Aucun son n'est conservé ni transmis.
Le haut-parleur reste muet. Photographiez les quatre lignes de résultats,
même en cas d'erreur. Maintenez POWER trois secondes avant de débrancher.

{credits}""")
    if link:
        assert conf['build_id']=='792cca214d05a8a5'
        shutil.copyfile(build.parents[1]/'Acoustic.html',target/'Acoustic.html')
        command.write_text(command.read_text().replace('Muted audio clock test. Press SHUTTER on the camera to allow brief microphone capture.',
            'Acoustic test. Low volume. No headphones. UP sends audible and high frequency tones in Link mode.'))
        readme.write_text("""PD1000 Acoustic · RAM only · Vision Print Camera 211646
Build 792cca214d05a8a5. Physical camera and Mac audio testing pending.
Open Acoustic.html in Chrome. Select the built-in speakers and microphone
in macOS. Low volume. No headphones. Keep away from ears and pets.
Tap Test Mac first. Every test sends or listens only after your action.
Keep the tab visible. Audio is processed locally, never saved or uploaded.

"""+steps+"""
6. Keep the card and cable connected. No printing or storage operations.
   M selects English or French. Press SHUTTER once for the silent clock
   check, which briefly samples the mic. Photograph the four result rows.
   Press SHUTTER again for the acoustic test. Place the camera 20 cm away.
7. DOWN starts eight seconds of listening. Immediately click Send on Mac.
   Photograph the camera scores. Click Listen on Mac, wait for Listening,
   then immediately press UP on the camera. Save a screenshot of the Mac.
   BACK cancels an active test. Hold POWER for three seconds when idle.
   Wait for shutdown before unplugging. No permanent installation.

Read scores left to right. V1 and V2 compare the original decoder and the
longer integration on the same samples. PEAKS gives approximate relative
levels at both tones. NEAR LIMIT counts samples close to full scale. First
press DOWN and leave the Mac silent for a baseline. Then DOWN and click A
on the Mac for the two lower bands. Skip the 20 kHz row for A and B.
Keep the Mac volume low even if the score is zero.

Three IDs per band. 2.0/2.4 and 12/12.4 kHz are audible. 20.4/20.8 kHz
only runs on a camera path that passed the 48 kHz timing test. A 32 kHz
transmitter skips that band, so ignore the last Mac column in this case.
Zero kHz means that direction was disabled. A miss can come from either
device or its filters. Do not raise the volume to compensate.

V1 et V2 comparent les deux décodeurs sur la même prise. PICS indique les
niveaux relatifs des deux fréquences. PRES LIMITE compte les échantillons
proches de la saturation. Testez d'abord BAS en silence, puis BAS et A.
Ignorez la ligne 20 kHz pour A et B. Gardez le volume faible.

Ouvrez Acoustic.html dans Chrome. Volume faible, sans casque, loin des
oreilles et des animaux. Testez le Mac. Sur la caméra, appuyez une fois
sur le déclencheur pour tester les horloges, puis une deuxième fois pour
la liaison. BAS puis Émettre sur le Mac. Dans l'autre sens, Écouter sur
le Mac puis HAUT sur la caméra. RETOUR arrête le test. Une fois au repos,
maintenez POWER trois secondes. Débranchez uniquement après extinction.

"""+credits.replace('out/audio48','out/audio-link'))
    shutil.copyfile(upstream/'appotech-sdk/LICENSE' , target/'SDK-LICENSE')
    files = sorted(p for p in target.rglob('*') if p.is_file())
    (target/'SHA256SUMS').write_text(''.join(f'{digest(f)}  ./{f.relative_to(target)}\n' for f in files))
    subprocess.run(['zsh','Launch.command','--dry-run'],cwd=target,check=True)
    shutil.make_archive(str(output.with_suffix('')),'zip',tmp,target.name)
