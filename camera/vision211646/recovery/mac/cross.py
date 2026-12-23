"""Cross-link native slices using frameworks supplied by macOS at runtime."""
import os,subprocess
from pathlib import Path
def compile_app(work,exe):
    def stub(name,path,symbols,classes=''):
        symbols=symbols.split()+['_OBJC_CLASS_$_NS'+c for c in classes.split()]
        (work/f'lib{name}.tbd').write_text(f"""--- !tapi-tbd
tbd-version: 4
targets: [ arm64-macos, x86_64-macos ]
install-name: '{path}'
exports:
  - targets: [ arm64-macos, x86_64-macos ]
    symbols: {symbols}
...
""")
    for name,version,classes in [('Foundation','C','Array URL FileManager Bundle Locale Task Pipe CharacterSet FileHandle String'),('AppKit','C','Alert Application Box Window Button Color Font ImageView ProgressIndicator TextField'),('CoreFoundation','A','')]:
        stub(name,f'/System/Library/Frameworks/{name}.framework/Versions/{version}/{name}','___CFConstantStringClassReference' if not classes else '',classes)
    stub('objc','/usr/lib/libobjc.A.dylib','_OBJC_METACLASS_$_NSObject _objc_alloc_init _objc_alloc _objc_release _objc_retain _objc_autoreleasePoolPush _objc_autoreleasePoolPop _objc_msgSend _objc_msgSendSuper2 _objc_storeStrong _objc_retainAutoreleasedReturnValue _objc_autoreleaseReturnValue _objc_enumerationMutation __objc_empty_cache _objc_retainAutoreleaseReturnValue _objc_opt_new _objc_retainAutorelease _objc_unsafeClaimAutoreleasedReturnValue _objc_claimAutoreleasedReturnValue','Object')
    for arch in ['aarch64','x86_64']:
        subprocess.run([os.environ['ZIG'],'cc','-target',arch+'-macos.12.0','-DPD_CROSS','-Os','-Wl,-headerpad,0x1000','-fobjc-arc','-I'+str(work),'-L'+str(work),'Launcher.m','-lAppKit','-lFoundation','-lCoreFoundation','-lobjc','-o',work/arch],check=True)
    subprocess.run([os.environ['RCODESIGN'],'macho-universal-create','--output',exe,work/'aarch64',work/'x86_64'],check=True)
    exe.chmod(0o755)
