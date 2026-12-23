"""Add the terminal RAM handoff test to the paired game launcher."""
from pathlib import Path
import tempfile,json,subprocess,sys,shutil
import stage
here=Path(__file__).resolve().parent
image=stage.CAM/'out/cold/EMU-ONLY.bin'
source,output=[Path(v).resolve() for v in sys.argv[1:]]
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['unzip','-qq',source,'-d',tmp],check=True)
    target=Path(tmp)/output.stem
    (Path(tmp)/source.stem).rename(target)
    manifest=target/'ram/pd1000.manifest.json'
    data=image.read_bytes()
    stage.require(json.loads(manifest.read_text())['build_id'].encode()==data[0x1f01c:0x1f02c],'different game')
    probe=stage.CAM/'out/stage-ram/printer5/build/stage-ram.bin'
    shutil.copy2(probe,target/'ram/stage-ram.bin')
    (target/'recover.py').write_text((here/'recover.py').read_text().replace('@PROBE@',stage.digest(probe.read_bytes())).replace('@MANIFEST@',stage.digest(manifest.read_bytes())).replace('@STAGE@',stage.digest(data[0x12618:0x12a18])))
    shutil.copy2(here/'Stage.command',target)
    shutil.copy2(here/'Recover.command',target)
    with (target/'README.txt').open('a') as f:
        f.write("""
Stage.command · ROM recovery with the game removed from RAM
Start from idle build d4cc6404a45b9fd9 or this game. If stock is running,
use Launch.command first as described above. Close WebUSB. Keep the card
and USB cable in place. Start Stage.command. Do not touch the camera until
TAP SHUTTER ONCE appears in Terminal. Press and release the top key normally.
Both tests leave the screen unchanged or blank. Wait for BOTH STAGE ROUTES
VERIFIED IN RAM and the new game. If an error ends the command, save the
message. Do not unplug during transfer. No card files or NOR are written by
the stage. This test begins with a running game and RAM initialized by stock.
It cannot prove cold start or recover a damaged bootstrap.

USB recovery rehearsal (optional, RAM only)
Launch this game first. Keep the same cable, card and USB port. At the idle
viewfinder or USB TEST, close any WebUSB connection and run Recover.command.
It checks the paired build, asks the game to return to BLDR, checks the
BootROM and reloads the same game into RAM. Wait for RECOVERY VERIFIED IN RAM.
This tests a cooperative handoff. It cannot repair a broken startup or
prove the independent SHUTTER route. It does not install firmware.
""")
    files=sorted(p for p in target.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    (target/'SHA256SUMS').write_text(''.join(f'{stage.digest(p.read_bytes())}  ./{p.relative_to(target)}\n' for p in files))
    for cmd in ('Launch.command','Recover.command','Stage.command'):
        subprocess.run(['zsh',cmd,'--dry-run'],cwd=target,check=True)
    shutil.make_archive(str(output.with_suffix('')),'zip',tmp,target.name)
