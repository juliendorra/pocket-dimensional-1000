"""Bundle the pinned first-launch kit alongside an offline game chooser."""
import os,sys,shutil,subprocess,tempfile,zipfile,plistlib,hashlib
from pathlib import Path
import bridge, runtime
from PIL import Image
kit,page,dest=map(lambda x:Path(x).resolve(),sys.argv[1:])
os.chdir(Path(__file__).parent)
assert bridge.execute(kit,False)=='CHECKED'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='cd4d00e22f666eaf5b53d51a43a917639b612623cfe2a0ea61aa07a09993ec06'
with tempfile.TemporaryDirectory() as td:
    work=Path(td)
    bundle=work/'Pocket Dimensional.app'
    exe=bundle/'Contents/MacOS/PD1000'
    res=bundle/'Contents/Resources'
    res.mkdir(parents=True)
    runtime.bundle(work,res)
    exe.parent.mkdir()
    (work/'Embedded.h').write_text('static const char bridge_source[]={'+','.join(map(str,Path('bridge.py').read_bytes()))+',0};')
    info=dict(CFBundleIdentifier='org.pocketdimensional.launcher',CFBundleExecutable='PD1000',
              CFBundleName='Pocket Dimensional',CFBundleVersion='6',CFBundleShortVersionString='1.5',
              CFBundlePackageType='APPL',CFBundleIconFile='Camera.icns',LSMinimumSystemVersion='12.0',
              NSPrincipalClass='NSApplication',NSHighResolutionCapable=True)
    (bundle/'Contents/Info.plist').write_bytes(plistlib.dumps(info))
    (res/'Kit.zip').write_bytes(bridge.checked(kit))
    shutil.copyfile(page,res/'PD1000-Update.html')
    shutil.copyfile('bridge.py',res/'bridge.py')
    shutil.copyfile('Terminal.command',res/'Terminal.command')
    (res/'Terminal.command').chmod(0o755)
    shutil.copyfile('../permanent/RC1.pdf',res/'RC1.pdf')
    subprocess.run(['inkscape','camera.svg','--export-filename='+str(work/'icon.png')],check=True)
    Image.open(work/'icon.png').convert('RGBA').save(res/'Camera.icns')
    if sys.platform=='darwin':
        subprocess.run(['xcrun','clang','-Os','-fobjc-arc','-framework','Cocoa','-arch','arm64','-arch','x86_64',
            '-mmacosx-version-min=12.0','-I'+td,'Launcher.m','-o',exe],check=True)
        subprocess.run(['codesign','--force','--sign','-',bundle],check=True)
        subprocess.run(['codesign','--verify','--strict',bundle],check=True)
    else:
        import cross
        cross.compile_app(work,exe)
        subprocess.run([os.environ['RCODESIGN'],'sign',bundle],check=True)
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for file in sorted(bundle.rglob('*')):
            if file.is_file():
                file.chmod(0o755 if file==exe or file==res/"Terminal.command" or file==res/"Runtime"/runtime.PYTHON else 0o644)
                z.write(file,file.relative_to(work))
    with zipfile.ZipFile(dest) as z:
        assert not z.testzip() and z.getinfo(str(exe.relative_to(work))).external_attr>>16 & 0o111
        assert z.read(str((res/'Kit.zip').relative_to(work)))==bridge.checked(kit)
        assert z.read(str((res/'PD1000-Update.html').relative_to(work)))==page.read_bytes()
