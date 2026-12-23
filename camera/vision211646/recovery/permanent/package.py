"""Private per-model bundle. Excludes ROM/flash backups and full-chip fixtures."""
from firmware import *
import tempfile, shutil, subprocess, zipfile
template,root,output=(Path(p).resolve() for p in sys.argv[1:])
def sha(path):
    return digest(path.read_bytes())
def put(path,text):
    path.write_text(text)
    path.chmod(0o755)
build=CAM/'out/first/printer5/build'
mf='pd1000.manifest.json'
m=json.loads((build/mf).read_text())
bid,base=base_image()
require(m['build_id']=='c9d650f3ea2dc15b' and bid=='51bd03acc6aec954','RC1 identity')
require(sha(template/'SHA256SUMS')=='cd1c281f33c2f3967de605e372a44766af23f061e44eb04b2f546ac96c8f2459','template')
with tempfile.TemporaryDirectory() as tmp:
    target=Path(tmp)/output.stem
    ram=target/'ram'
    ram.mkdir(parents=True)
    for row in (template/'SHA256SUMS').read_text().splitlines():
        checksum,name=row.split()
        require(sha(template/name)==checksum,'template item')
        if not name.startswith('./ram/') and name not in ('./README.txt','./Launch.command'):
            (target/name).parent.mkdir(exist_ok=True,parents=True)
            shutil.copy(template/name,target/name)
    for name in [mf]+[seg['file'] for seg in m['segments']]:
        require(name==Path(name).name,'path')
        shutil.copyfile(build/name,ram/name)
    old=json.loads((template/'ram'/mf).read_text())['build_id']
    launch=target/'launch.py'
    launch.write_text(launch.read_text().replace(sha(template/'ram'/mf),sha(ram/mf))
                      .replace(old,m['build_id']).replace('Pocket Dimensional 1000','First installer')
                      .replace('Launch.command','First-Install.command'))
    cmd=(template/'Launch.command').read_text()
    cmd=cmd.replace('echo "Only Vision Print Camera model 211646. Temporary RAM launch."',
        'echo "211646 / 856015 only. First installation can permanently brick the camera."')
    cmd=cmd.replace('This experimental build can operate the thermal printer. No automatic print.',
        'RAM launch starts read-only. Cancel on camera with BACK. PRINT then SHUTTER replaces stock.')
    cmd=cmd.replace('Press Return to launch in RAM','Read README.md and keep both flash backups. Return loads installer into RAM')
    cmd+='echo "Check the camera. RAM verification does not mean INSTALLED."\n'
    put(target/'First-Install.command',cmd)
    put(target/'Check-Files.command','#!/bin/zsh\ncd -- "${0:A:h}" || exit 1\nexec /bin/zsh ./First-Install.command --dry-run\n')
    tool=target/'tools/ramlaunch.py'
    tool.write_text(tool.read_text().replace('Nothing goes to the flash or the card.',
        'This transfer only loads RAM. The running installer can replace stock firmware after physical confirmation.'))
    mode=target/'usb_mode.py'
    mode.write_text(mode.read_text().replace('Once idle, power-cycle to return to stock.', 'Check the installer screen. Do not power-cycle after a write error.'))
    for src in [here/'README.md',here/'STOCK.md',here.parent/'cold/EXTENDED.md',
                WORK/'PD1000-Update.html',WORK/'hunt.pd2',WORK/'audio.pd2']:
        shutil.copyfile(src,target/src.name)
    shutil.copyfile(root/'appotech-sdk/LICENSE',target/'SDK-LICENSE')
    original=(template/'README.txt').read_text()
    (target/'Credits.txt').write_text(original[original.index('Source and licensing'):].replace('rust-sdk/pd1000/build','camera/vision211646/out/first/printer5/build'))
    files=sorted(f for f in target.rglob('*') if f.is_file())
    (target/'SHA256SUMS').write_text(''.join(f'{sha(f)}  ./{f.relative_to(target)}\n' for f in files))
    require(not any(f.stat().st_size>=0x200000 or 'fixture' in f.name for f in files),'private image')
    archive=shutil.make_archive(str(output.with_suffix('')),'zip',tmp,target.name)
    verify=Path(tmp)/'verified'
    subprocess.run(['unzip','-qq',archive,'-d',verify],check=True)
    subprocess.run(['zsh','Check-Files.command'],cwd=verify/target.name,check=True)
    with zipfile.ZipFile(archive) as z:
        require(not z.testzip(),'zip')
    print(output.name,sha(output))
