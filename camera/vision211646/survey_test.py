"""Integration test. All sensor, paper and temperature inputs are simulated."""
import argparse
import ctypes
import os
from pathlib import Path
import re
import subprocess
import sys
from PIL import Image, ImageOps
from survey import HERE, CORE, OUT, DEFAULT, replace_one, clean_revision, UPSTREAM

BUILD=OUT/'build'

def simulator(root):
    # Merge the two upstream test-only peripheral models in an ignored file.
    # The firmware ELF and upstream source trees remain untouched.
    src=root/'preview/emu-copy/src'
    p=(root/'printer4/emu-copy/src/soc.c').read_text()
    s=(src/'soc.c').read_text()
    def part(a,b):
        i=p.index(a)
        return p[i:p.index(b,i)]
    def insert(mark,code):
        nonlocal s
        s=replace_one(s,mark,code+mark)
    insert('static unsigned adc_convert',part('static int adc1_value','static unsigned adc_convert'))
    insert('    if (channel == 9)',part('    if (channel == 1 &&','    if (channel == 9)'))
    insert('uint32_t spr_read(uint32_t s)',part('static uint64_t timer3_base_cycles','uint32_t spr_read(')
           +part('/* printer3 copy: VPCEMU_PAPER','static int i2c_model'))
    insert('    case 0x9804:', '    case 0x9834: return timer3_count();\n    case 0x8000: return paper_level(SPRV[s]);\n')
    insert('    e = getenv("VPCEMU_I2C");',part('    e = getenv("VPCEMU_ADC1");','    e = getenv("VPCEMU_I2C");')
           +'    atexit(soc_head_finish);\n')
    insert('    if (s == 0x90a0 && i2c_model', '''    head_write(s, old, v);
    if (s == 0x8004 && (v & 64) && !(old & 64)) {
        if ((SPRV[0x8000]&512) || (SPRV[0x9094]&128) || (SPRV[0x8348]&7) ||
            (SPRV[0xb000]&1) || (SPRV[0xb018]&0x40000) || dma_busy) abort();
    }
    if ((SPRV[0x8004]&64) && (s == 0x90a0 || s == 0xb018)) abort();
    if ((s==0x8010 || s==0x8050 || s==0x8110) && ((old^v)&0x8000)) abort();
''')
    insert('    case 0x8858:',part('    case 0x9830:', '    case 0x9170:'))
    # Observe the power-down pulse even when the same lens is reselected
    # between two I2C transactions (the upstream model samples on reads).
    insert('    if (!known_storage(s)) { if (log_once(2, s)',
           '    if (sensor_model && (s==0x800c || s==0x804c || s==0x8868)) sensors_update();\n')
    # Replace only the test ramp with a deterministic frame. Keep the DVP
    # timing, mirror direction, resolution and register-driven DMA model.
    insert('    int mirror = !(sensor_reg', '''    static unsigned char photo[320*240]; static int loaded;
    if (!loaded) {
        FILE *f=fopen("scene.y8","rb");
        if (!f || fread(photo,1,sizeof photo,f)!=sizeof photo || w!=320 || h!=240) abort();
        fclose(f); loaded=1;
    }
''')
    s=replace_one(s,'luma[y * pitch + x] = (uint8_t)value;', 'luma[y * pitch + x] = photo[y*w+sx];')
    (BUILD/'combined.c').write_text(s)
    subprocess.run(['cc','-O3','-I',src,BUILD/'combined.c',
                    *(src/(file+'.c') for file in ('main','cpu','panel','png')),'-lz','-o',BUILD/'combined'],check=True)
    subprocess.run(['cc','-shared','-fPIC','-O2','-Wall','-Wextra','-Werror','-I',CORE,
                    CORE/'hunt.c',HERE/'receipt.c',HERE/'strip.c','-o',BUILD/'reference.so'],check=True)
    # Upstream checker, replacing only the fixed HELLO data with the host's
    # expected game strip. All latch, motion, timing and dot tests still run.
    checker=(root/'printer4/check_head.py').read_text()
    checker=replace_one(checker,'img = gen_pattern.pattern()',"""raw = Path('expected.bin').read_bytes()
    img = [raw[k*48:k*48+48] for k in range(384)]""")
    (BUILD/'check_game.py').write_text(checker)

def scene(photo):
    if photo:
        with Image.open(photo) as im:return ImageOps.fit(ImageOps.exif_transpose(im).convert('L'),(320,240))
    return Image.frombytes('L',(320,240),bytes(42+132*((x//6+y//9)&1)+(x//5)
                                               for y in range(240) for x in range(320)))

def run(root,im,case,seconds,keys,**inputs):
    log=BUILD/(case+'.log')
    head=BUILD/(case+'.head')
    stock=re.search(r'^STOCKLIKE="(.+)"', (root/'printer4/run_emu_checks.sh').read_text(),re.M)[1]
    env={k:v for k,v in os.environ.items() if not k.startswith('VPCEMU_')}
    env.update(VPCEMU_SPR=stock,VPCEMU_SENSOR='1',VPCEMU_DVP='1',VPCEMU_DVP_MS='83.3',
               VPCEMU_TE_MS='19.04',VPCEMU_ADC1='812',VPCEMU_PAPER='present',VPCEMU_HEAD=str(head))
    for k,v in inputs.items():
        if v is None:env.pop(k,None)
        else:env[k]=v
    (BUILD/'scene.y8').write_bytes(im.tobytes())
    args=[BUILD/'combined','doom','--manifest',BUILD/'pd.manifest.json','--headless','--no-flash',
          '--no-wad','--seconds',str(seconds),'--shot','2.8:'+case+'.png']
    if seconds>=8:
        args+=['--shot','3.7:'+case+'-hold.png','--shot',str(seconds-.4)+':'+case+'-after.png']
    for key in keys:args+=['--key',key]
    with log.open('w') as f:
        subprocess.run(args,cwd=BUILD,env=env,stdout=f,stderr=f,check=True)
    report=log.read_text()
    assert 'still running' in report,report[-600:]
    events=head.read_text().splitlines()
    assert not any(e.startswith('X ') for e in events)
    power=[e.split()[2] for e in events if e.startswith('P ')]
    pulses=[e.split()[-1] for e in events if e.startswith('S ')]
    print(case, 'supply',power,'pulses',len(pulses),flush=True)
    return report,power,pulses

def check(root,im,case,fr=0):
    rgb=subprocess.check_output(['node',CORE.parent/'lab/test-panel.cjs',str(fr)],input=im.tobytes())
    assert rgb==Image.open(BUILD/(case+'-after.png')).convert('RGB').tobytes(),'LCD differs from simulator'
    lib=ctypes.CDLL(str(BUILD/'reference.so'))
    lib.forget()
    buf=ctypes.create_string_buffer(384*48)
    work=ctypes.create_string_buffer(320*240)
    assert lib.strip(buf,work,im.tobytes(),120,fr)>0,'fixture needs detail near center'
    (BUILD/'expected.bin').write_bytes(buf.raw)
    assert min(buf.raw)>=20 and sum(32-(v+7)//8 for v in buf.raw)<=384*48*32*22//100
    env=dict(os.environ,PYTHONPATH=str(root/'printer4'))
    subprocess.run([sys.executable,'check_game.py',case+'.head','--expect-lines','48','--png',case+'-head.png'],
                   cwd=BUILD,env=env,check=True)
    # The upstream checker plots dot zero first. The physical left is dot 383.
    ImageOps.mirror(Image.open(BUILD/(case+'-head.png'))).save(BUILD/(case+'-strip.png'))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=DEFAULT)
    parser.add_argument('photo',nargs='?',type=Path)
    args=parser.parse_args()
    root=args.root.resolve()
    clean_revision(root,UPSTREAM,['preview','printer4'])
    simulator(root)
    im=scene(args.photo)
    report,power,pulses=run(root,im,'front',9,['3:SHUTTER:1.55'])
    assert power==['1','0'] and len(pulses)==3072 and 'lines 48 feed 80' in report
    check(root,im,'front')
    assert report.count('lens 0 ready')==2
    assert (BUILD/'front.png').read_bytes()==(BUILD/'front-after.png').read_bytes()
    assert (BUILD/'front.png').read_bytes()!=(BUILD/'front-hold.png').read_bytes()
    duration=float((BUILD/'front.head').read_text().splitlines()[0].split()[1])+.35
    report,power,pulses=run(root,im,'selfie',12,['2.1:BACK:0.4','3.5:M:0.4','5:PRINT:6.9'])
    assert power==['1','0'] and len(pulses)==3072 and report.count('lens 1 ready')==2
    check(root,ImageOps.mirror(im),'selfie',1)

    press=['3:PRINT:1.55']
    for case,data,keys,options in [
        ('cancel',im,['3:PRINT:0.45'],{}),
        ('flat',Image.new('L',(320,240),100),press,{}),
        ('unsafe',im,press,dict(VPCEMU_SPR='8004=62')),
        ('wrong-id',im,press,dict(VPCEMU_I2C='42:01:38',VPCEMU_SENSOR=None))
    ]:
        report,power,pulses=run(root,data,case,5,keys,**options)
        assert not power and not pulses
        if case in ('wrong-id','unsafe'):assert 'ready' not in report
    for case,options in [
        ('empty',dict(VPCEMU_PAPER='none')),
        ('hot',dict(VPCEMU_ADC1='400')),
        ('open',dict(VPCEMU_ADC1='1010')),
        ('short',dict(VPCEMU_ADC1='30')),
        ('empty-mid',dict(VPCEMU_PAPER=f'out:{duration}')),
        ('hot-mid',dict(VPCEMU_ADC1_AT=f'{duration}:740'))
    ]:
        report,power,pulses=run(root,im,case,8,press+['6.2:SHUTTER:1.6'],**options)
        assert power==['1','0'] and report.count('lens 0 ready')==1
        if case.endswith('-mid'):assert 0<len(pulses)<3072
        else:assert not pulses
    print('Both lenses, hold, recovery, capture gate and fault cases passed.')
