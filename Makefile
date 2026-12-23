ZIG ?= zig
SIM_EXPORTS = buffer scan expose encounter forget matched lcd palette audio_buffer synth morphology
SIM_FLAGS = -target wasm32-freestanding -Oz -nostdlib -Wl,--no-entry $(foreach symbol,$(SIM_EXPORTS),-Wl,--export=$(symbol))
SIM_CORE = core/hunt.c core/hunt.h core/sound.h core/lcd.h core/glyphs.h
.PHONY: simulator
simulator: web/zone.wasm web/landmarks.wasm

web/zone.wasm: $(SIM_CORE) core/catalogue.h core/names.h core/relief.h core/fusion.h core/specimens.h core/anatomy.h core/zone.h core/zone_features.h core/zone_axes.h core/chroma.h
	$(ZIG) cc $(SIM_FLAGS) -Wl,--export=species -Wl,--export=codename -Wl,--export=encounter_color -Wl,--export=chroma_buffer -DPD_ZONE -o $@ $<

web/hunt.wasm: $(SIM_CORE) core/place.h
	$(ZIG) cc $(SIM_FLAGS) -o $@ $<

web/landmarks.wasm: $(SIM_CORE) lab/recognition/local.h
	$(ZIG) cc $(SIM_FLAGS) -DPD_LANDMARKS -o $@ $<

test:
	$(CC) -std=c11 -Wall -Wextra -Werror -Icore core/hunt.c camera/test.c -o test-core
	./test-core

SDK ?= ../scratch/sdk
check-sdk:
	$(CC) -std=c11 -Wall -Wextra -Werror -fsyntax-only -Icore -I$(SDK)/src -I$(SDK)/include -I$(SDK)/boards/silvergear-3222882 -I$(SDK)/examples/printer-camera-demo camera/main.c
	$(CC) -std=c11 -Wall -Wextra -Werror -ffunction-sections -Wl,--gc-sections -Icore -I$(SDK)/src -I$(SDK)/include -I$(SDK)/boards/silvergear-3222882 -I$(SDK)/examples/printer-camera-demo camera/test_sdk.c -o test-sdk
	./test-sdk

lab/lab.wasm: core/hunt.c core/anatomy.h core/hunt.h core/sound.h core/place.h
	$(ZIG) cc -target wasm32-freestanding -Oz -nostdlib -DPD_LAB -Wl,--no-entry -Wl,--export=buffer -Wl,--export=scan -Wl,--export=expose -Wl,--export=encounter -Wl,--export=forget -Wl,--export=matched -Wl,--export=tune -Wl,--export=morphology -o $@ $<

preview: lab/lab.wasm
	python3 lab/build.py

# Proofing override is isolated from the game binary.
web/atlas/proof.wasm: $(SIM_CORE) core/catalogue.h core/names.h core/relief.h core/fusion.h core/specimens.h core/anatomy.h core/zone.h core/zone_axes.h core/zone_features.h core/chroma.h
	$(ZIG) cc $(SIM_FLAGS) -Wl,--export=species -Wl,--export=codename -Wl,--export=proof -Wl,--export=material -Wl,--export=attachments -Wl,--export=encounter_color -Wl,--export=chroma_buffer -DPD_ZONE -DPD_PROOF -o $@ $<
