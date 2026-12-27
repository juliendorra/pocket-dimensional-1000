"""Apply to an exported 211646 printer5 tree only, before compilation."""
from pathlib import Path
from shutil import copyfile
from dock.build import edit

def prepare_splash(app):
    for header in ('splash.h','splash_art.h'):
        copyfile(Path(__file__).with_name(header),app/header)
    # Keep the compressed art alongside the game tables in the large bank.
    linker=app/'printer5.ld'
    linker.write_text(edit(linker.read_text(),' .extra_bss (NOLOAD)',
        ' .splash : ALIGN(4) { *(.splash) } > EXTRA_RAM\n .extra_bss (NOLOAD)'))
    main=app/'main.c'
    text=edit(main.read_text(), '#include "game.h"', '#include "game.h"\n#include "splash.h"')
    main.write_text(edit(text,'        game_init();','        game_init();\n        hunt_splash();'))
