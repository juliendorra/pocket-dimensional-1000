"""Rebind the previous verified 211646 launcher to the local RAM build."""
import hashlib, json, shutil, sys, tempfile, subprocess
from pathlib import Path
src,output=map(Path,sys.argv[1:3])
mode=sys.argv[3] if len(sys.argv)>3 else 'landscape'
assert mode in ('landscape','collection','probe','diagnose')
build=Path(__file__).resolve().parents[1]/'out'/mode/'printer5/build'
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
    if mode=='diagnose':
        cmd=target/'Launch.command'
        cmd.write_text(cmd.read_text().replace('This experimental build can operate the thermal printer. No automatic print.',
            'READ ONLY V2. No flash writes, settings changes, sensor or printer jobs.'))
        launch.write_text(launch.read_text().split('\nimport apxd\n')[0]+
            '\nprint("RAM transfer complete. Check PD1000 READ ONLY V2 on screen. No USB status link.")\n')
        s=s[:s.index('Build ')]+f"Build {conf['build_id']} · READ ONLY V2. No flash writer.\n"+s[s.index('On macOS'):s.index('5. Look for VERIFIED')]+'''5. Wait for READ ONLY - DONE. Take a photo of the whole screen.
   No USB status link and no test write. Hold POWER for three seconds
   to turn off once the test has finished. No need to press DOWN.

'''+s[s.index('Source and licensing'):]
    elif mode!='landscape':
        warning = ('SETTINGS TEST. Hold DOWN for 3s on camera to program two NOR markers.' if mode=='probe'
                   else 'COLLECTION TEST. If both probe markers exist, discoveries write NOR.')
        cmd=target/'Launch.command'
        cmd.write_text(cmd.read_text().replace('This experimental build can operate the thermal printer. No automatic print.',warning))
        tools=target/'tools/ramlaunch.py'
        tools.write_text(tools.read_text().replace('Nothing goes to the flash or the card.', 'RAM transfer only. Running firmware CAN write internal flash.'))
        safety="""Experimental NOR write test for the 211646 ONLY. Fully charge before use.
Back up the camera flash first. Do not interrupt power or USB during transfer
or writing. Testing on a physical camera carries a risk of data loss. No
hardware test yet. Only use a spare, backed-up FAT32 card for USB launch.
Stock settings saves may clear both copies. No sector erase in these builds.
"""
        if mode=='probe':
            launch.write_text(launch.read_text().split('\nimport apxd\n')[0]+
                '\nprint("RAM transfer complete. Verify PD1000 SETTINGS TEST on camera. No USB status link.")\n')
            s=s[:s.index('Build ')]+f"Build {conf['build_id']} · settings probe only.\n"+safety+s[s.index('On macOS'):s.index('5. Look for VERIFIED')]+"""5. Confirm PD1000 SETTINGS TEST on screen. No USB status link. No camera
   capture or thermal printing. Leave buttons released for a second.
   BACK cancels. Only if ready to change internal flash, hold DOWN for 3 s.
   Two seven-byte markers go at 1F8200 and 1F8900. No automatic write.
6. Wait for BOTH MARKS VERIFIED. On failure stop and record the screen.
   Hold POWER 3 s when idle. Boot stock normally, then relaunch the probe
   to check BOTH MARKS PRESENT. Do not press DOWN again on a blank result.

"""+s[s.index('Source and licensing'):]
        else:
            s=s.replace('RAM only.', 'RAM game with persistent discovery writes.\n'+safety+warning+
                '\nWithout both test markers the game runs without saving. No pictures saved.')
    readme.write_text(s)
    (target/'SDK-LICENSE').write_bytes((src.parent.parent.parent/'vision-print-cam/appotech-sdk/LICENSE').read_bytes())
    files=sorted(p for p in target.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    (target/'SHA256SUMS').write_text(''.join(f'{digest(f)}  ./{f.relative_to(target)}\n' for f in files))
    subprocess.run(['zsh','Launch.command','--dry-run'],cwd=target,check=True)
    shutil.make_archive(str(output.with_suffix('')),'zip',tmp,target.name)
