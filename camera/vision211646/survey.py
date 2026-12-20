"""Stage pinned upstream components and build the camera + printer RAM image."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
from board import CORE, HERE, SDK

UPSTREAM='deb2e4a50cd49de1e221a24f09d73756dcc551cb'
STANDALONE='2ba7db60d9759cf46881cdc783196a923cfa2bc7'
DEFAULT=HERE.parents[2]/'vision-print-cam'
OUT=HERE/'out/survey'

def clean_revision(path,sha,files):
    def git(*args):
        return subprocess.check_output(['git','-C',path,*args],text=True).strip()
    if git('rev-parse','HEAD')!=sha or git('diff','--name-only','HEAD','--',*files):
        raise ValueError(f'Expected unmodified sources at {sha} in {path}')

def replace_one(s,old,new):
    if s.count(old)!=1:
        raise ValueError(f'Unexpected upstream text near {old!r}')
    return s.replace(old,new)

def prefix(root):
    installed=root/'appotech-sdk/toolchain/install'
    if installed.is_dir():return installed
    return root/SDK/'toolchain/install'

def stage(root):
    clean_revision(root,UPSTREAM,['preview','printer4','dumps/stock-flash.bin','appotech-sdk'])
    clean_revision(root/'appotech-sdk',STANDALONE,['src','include','boards','third_party/tinyusb','tools'])
    if not (root/'appotech-sdk/third_party/tinyusb/src/tusb.c').is_file():
        raise ValueError('Initialize appotech-sdk/third_party/tinyusb first')
    OUT.mkdir(exist_ok=True,parents=True)
    ref=root/'preview'
    printer=root/'printer4'
    for f in ('capture_stock.c','capture_stock.h','sensor_stock.c','sensor_stock.h','preview.ld','stubs.c'):
        shutil.copyfile(ref/f,OUT/f)
    for f in ('stock_loops.S','printer_stock.c','printer_stock.h'):
        shutil.copyfile(printer/f,OUT/f)
    for path in [CORE/'hunt.c',*CORE.glob('*.h'),HERE/'receipt.c',HERE/'receipt.h',HERE/'strip.c',HERE/'strip.h']:
        shutil.copyfile(path,OUT/path.name)
    shutil.copyfile(HERE/'survey.c',OUT/'main.c')
    # Only the test picture declaration changes. Retain all of printer4's
    # checks, budgets, assembly delays, pin setup, restore and stop logic.
    for name in ('printer_stock.c','printer_stock.h'):
        path=OUT/name
        s=replace_one(path.read_text(),'const uint8_t pst_pattern','uint8_t pst_pattern')
        if name.endswith('.c'):
            s=replace_one(s,' = {\n#include "pattern.inc"\n};',' __attribute__((section(".screen_buffer"),aligned(32)));')
        path.write_text(s)
    recipe=(ref/'Makefile').read_text()
    recipe=recipe[recipe.index('ROOT    :='):]
    recipe=replace_one(recipe,'$(abspath ..)',str(root))
    recipe=replace_one(recipe,'stubs.c\nAPP_OBJS','stubs.c printer_stock.c hunt.c strip.c receipt.c\nAPP_OBJS')
    recipe=replace_one(recipe,'$(BUILD)/app/%.o,$(APP_SRCS))','$(BUILD)/app/%.o,$(APP_SRCS)) $(BUILD)/app/stock_loops.o')
    recipe=recipe.replace('sensor_stock.h capture_stock.h font.inc','$(wildcard *.h) stock_loops.S')
    recipe=recipe.replace('gen_tables.py','$(ROOT)/preview/gen_tables.py')
    recipe=recipe.replace('preview.','pd.').replace('pd.ld','preview.ld')
    recipe+='\n$(BUILD)/app/stock_loops.o: stock_loops.S | $(BUILD)/app\n\t$(CC) -g $(COMMON) -c $< -o $@\n'
    (OUT/'Makefile').write_text(recipe)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=DEFAULT)
    args=p.parse_args()
    root=args.root.resolve()
    stage(root)
    subprocess.run(['make','-j3','PREFIX='+str(prefix(root)),'EXTRA_CFLAGS=-DPD_COOPERATIVE'],cwd=OUT,check=True)
