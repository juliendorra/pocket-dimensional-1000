"""python3 package.py PD1000-USB luxorparts-kdc030d-re stock-flash.bin"""
import sys,shutil,tempfile,subprocess,json
from pathlib import Path
from audit import sha,inventory
src,lux,ref=map(Path,sys.argv[1:])
sys.path.insert(0,str(lux/'tools'))
import reader
here=Path(__file__).resolve().parent
raw=ref.read_bytes()
if sha(raw)!='10a80f9bdc0a1333d26387b8885d9f05381e58f366f6cab7aa3cb02969e7987c':
    raise ValueError('Use the published Jonathan Perret 211646 reference dump')
with tempfile.TemporaryDirectory() as tmp:
    target=Path(tmp)/'PD1000-Audit-Mac'
    target.mkdir()
    for name in ['tools/camusb.py','usb_mode.py','Check-USB.command','LICENSE','apxtool/LICENSE',
                 'apxtool/research/jt5295-rom-00100000-64k.bin','pyusb-1.3.1-py3-none-any.whl']:
        (target/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src/name,target/name)
    for name in ['audit.py','README.md','LICENSE-luxorparts']:
        shutil.copy2(here/name,target/name)
    blob=reader.build()
    (target/'reader.bin').write_bytes(blob)
    (target/'reference.json').write_text(json.dumps(dict(inventory(raw),reader=sha(blob))))
    cmd=target/'Audit.command'
    text=(src/'Launch.command').read_text().split('echo "Only Vision')[0].replace('launch.py','audit.py')
    cmd.write_text(text+'''echo "Vision 211646 only. Two full flash reads. No erase, program or printer."
echo "Only connect this camera in stock storage mode with a spare backed-up FAT32 card."
echo "Unmount the card volumes in Disk Utility. Do not eject the USB device."
echo "Keep USB connected until COMPLETE. Screen may stay black. Watch Terminal."
echo "Backup files are private and stay under ~/Backups/print-camera-211646/."
read -r "answer?Press Return to read and compare, or Ctrl-C to cancel. "
sudo "$python_bin" -I -B -S audit.py --audit
''')
    cmd.chmod(0o755)
    files=sorted(p for p in target.rglob('*') if p.is_file())
    (target/'SHA256SUMS').write_text(''.join(f'{sha(p.read_bytes())}  ./{p.relative_to(target)}\n' for p in files))
    subprocess.run(['zsh','Audit.command','--dry-run'],cwd=target,check=True)
    shutil.make_archive(str(here/target.name),'zip',tmp,target.name)
