"""Build only. Derive a RAM image from the pinned upstream sensorid recipe."""
from pathlib import Path
import argparse
import hashlib
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
CORE=HERE.parents[1]/'core'
SDK='Action_Digital_Kids_Camera_DOOM'
CAMERA_SHA='0d7c923c01c9dff2e52b1237813f4549572c534eec70595dcfd724095261b11f'

def driver(src):
    # Refuse to transform a different SDK. No changes to the upstream checkout.
    if hashlib.sha256(src.read_bytes()).hexdigest()!=CAMERA_SHA:
        raise ValueError('Unexpected SDK camera.c, review the driver before changing revisions')
    s=src.read_text()
    i=s.index('#if APX_BOARD_SILVERGEAR\n /* 02050c60')
    j=s.index(' for(unsigned n=0;n+1<sizeof(sensor_setup)',i)
    s='#include "sensor_stock.h"\n'+s[:i]+"""
 /* Vision 211646 index 0. No PD0 pulse, no generic sensor pin setup.
  * Probe at 16 MHz, then select the 39 resource, 24 MHz at 200 kHz I2C. */
 if(stk_printer_supply_high())return failure(APX_CAMERA_BUSY);
 struct stk_phase first;
 struct stk_id_read probe;
 stk_select(0);
 stk_bus_setup(&first);
 if(first.result==STK_TIMEOUT)return failure(APX_CAMERA_TIMEOUT);
 stk_id_read(&stk_profiles[3],&probe);
 info.sensor_id=probe.value;
 if(probe.address_w.result!=STK_ACK||probe.address_r.result!=STK_ACK||
    probe.reg.result!=STK_ACK||probe.data.result>STK_NACK||
    probe.stop1.result==STK_TIMEOUT||probe.stop2.result==STK_TIMEOUT||
    info.sensor_id!=0x39||stk_printer_supply_high())return failure(APX_CAMERA_UNSUPPORTED);
 apx_delay_ms(1);
 update(0x8868,0x3f,0x2e);
 apx_delay_ms(1);
 update(0x884c,0x1f00,0x0b00);
 int error=0;
#if !APX_BOARD_SILVERGEAR
"""+s[j:]
    s=s.replace('0xcb,0x3c,0xcc,0x3c','0xcb,0x30,0xcc,0x30')
    # DVP pad setup is already in stk_bus_setup. The redundant SDK writes
    # include PD0 on the other model. Never restore the motor phase either.
    i=s.index(' update(0x81cc,0xffff,0);')
    j=s.index('#if APX_BOARD_SILVERGEAR',i)
    s=s[:i]+s[j:]
    s=s.replace('0xfffcu:0xffffu','0xfffcu:0xfffeu')
    if 'apx_gpio_write(3,1' in s or 'apx_gpio_configure(3,3' in s:
        raise ValueError('Unexpected motor pin access')
    return s

def prepare(root,live):
    folder=HERE/'out'/('sensor' if live else 'emu')
    folder.mkdir(parents=True,exist_ok=True)
    ref=root/'sensorid'
    sources=['main.c','receipt.c','hunt.c','stubs.c']
    for path in [HERE/'main.c',HERE/'receipt.c',HERE/'receipt.h',CORE/'hunt.c',*CORE.glob('*.h'),
                 ref/'sensorid.ld',ref/'stubs.c',ref/'sensor_stock.h',ref/'sensor_stock.c']:
        shutil.copyfile(path,folder/path.name)
    if live:
        (folder/'sensor.c').write_text(driver(root/SDK/'firmware/sdk/src/camera.c'))
        sources+=['sensor_stock.c','sensor.c']
    recipe=(ref/'Makefile').read_text()
    recipe=recipe.replace('$(abspath ..)',str(root)).replace('main.c sensor_stock.c stubs.c',' '.join(sources))
    recipe=recipe.replace('sensor_stock.h font.inc','$(wildcard *.h)').replace('sensorid.','pd.').replace('pd.ld','sensorid.ld')
    recipe=recipe.replace('EXTRA_CFLAGS ?=', 'EXTRA_CFLAGS := -I. -DPD_COOPERATIVE'+(' -DLIVE' if live else ''))
    (folder/'Makefile').write_text(recipe)
    return folder

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('emu','sensor'))
    parser.add_argument('--root',type=Path,default=HERE.parents[2]/'vision-print-cam')
    parser.add_argument('--prepare-only',action='store_true')
    args=parser.parse_args()
    folder=prepare(args.root.resolve(),args.mode=='sensor')
    if not args.prepare_only:
        subprocess.run(['make','-j3'],cwd=folder,check=True)
