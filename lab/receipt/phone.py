"""Bundle the private phone proof page using both emulator runs and standalone builds."""
from pathlib import Path
from shutil import copyfile
import sys
here=Path(__file__).resolve().parent
web=here.parents[1]/'web'
atlas=web/'atlas'
out,shots,receipts,game,studio,pdf=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
for resource in [web/'resonance.js',web/'slip.js',atlas/'render.js',atlas/'proof.wasm',atlas/'sources.json',
                 *(atlas/f'{n}.bin' for n in range(1,13))]:
    copyfile(resource,out/resource.name)
for lang in ['fr','en']:
    copyfile(shots/f'{lang}.png',out/f'{lang}.png')
    copyfile(Path(f'{receipts}-{lang}.png'),out/f'paper-{lang}.png')
for source,name in [(game,'game.html'),(studio,'studio.html'),(pdf,'Receipts.pdf'),(here/'phone.html','index.html')]:
    copyfile(source,out/name)
