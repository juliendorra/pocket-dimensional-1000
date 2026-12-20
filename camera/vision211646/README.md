# Vision Print Camera 211646

This is a RAM application for the board documented by [Jonathan Perret](https://github.com/jonathanperret/vision-print-cam/tree/2233f60411d6ab08d35c6a2479cf74d254c5e9aa). It uses the SDK's vision-211646 profile, its rotated NV3030B and ADC keys. Both application builds share the browser's detector, RGB565 display, registration and filament engine. The device uses a 320 × 240 luma plane for development while the phone retains a 640 × 480 print source. That difference can change the initial seed between devices.

The sensor build is experimental. The mock can check register requests and software behavior. It cannot verify hardware timing, lens selection, image quality, power or temperature. No board has been programmed. There is no flash writer, heater, motor, SD or audio driver in the app. **SHUTTER and PRINT develop a private 384 × 672 raster in RAM. They do not feed paper.** Nothing sends the developed photo to the LCD.

## Reproduce

From this directory, with a C compiler, Python 3, Pillow, pyelftools, zlib headers and make installed, fetch the two upstream revisions as siblings of the game repository.

```sh
git clone https://github.com/jonathanperret/vision-print-cam ../../../vision-print-cam
git -C ../../../vision-print-cam checkout 2233f60411d6ab08d35c6a2479cf74d254c5e9aa
git -C ../../../vision-print-cam submodule update --init Action_Digital_Kids_Camera_DOOM
python3 test.py
```

The submodule revision is `e69d7036c5c449d39827da1cb8c6a450fd21e0b5`. Build the patched toolchain as in its [toolchain guide](https://github.com/jonathanperret/Action_Digital_Kids_Camera_DOOM/blob/e69d7036c5c449d39827da1cb8c6a450fd21e0b5/docs/TOOLCHAIN.md). Use the default install directory. A stock big-endian OpenRISC compiler cannot substitute for the little-endian, delay-slot-free AppoTech target. The Python scripts accept `--root /path/to/vision-print-cam` for another checkout.

```sh
python3 board.py emu
python3 emulate.py
python3 board.py sensor
python3 emulate.py --sensor
```

`board.py` stages copies in ignored `out/` and adapts the upstream sensorid Makefile to the application. Each build has its own `out/MODE/build/pd.manifest.json` and ELF. To run with a photograph, append a local filename to either emulator command. Choose a scene with enough detail at the center to enable capture. The default fixture is synthetic. The scripts use the emulator's generic RAM loader with no WAD, ROM dump or flash image. **Only the emulator** consumes fixture.json, which injects a test frame at the unused base of emulated DDR. Do not use this fixture manifest on a device.

The tests press SHUTTER then M, compare `panel.png` before and `after.png` after the shutter, check the change to `french.png` and read `receipt.png` from the emulated RAM symbols. The two builds exercise different paths.

* **emu** loads a single luma frame from the fixture. The upstream CPU, panel, key ladder and timing run unchanged.
* **sensor** selects index 0 with the upstream stock probe, checks address 0x42/0x43 and ID 0x39, and requests continuous scaled NV21 frames. For testing on a computer, mock-sensor.c wraps the emulator's register functions to acknowledge I²C and copy a fixture into each requested DMA buffer. It checks bounds, clocks, setup length, power and pin writes. Additional runs inject a different ID and an active printer supply. These host hooks are absent from the board ELF.

M switches language. UP and DOWN change the scan row. BACK recenters it. Either capture key develops the next positive frame. Long POWER requests shutdown after the initial key release. No USB launch or flashing command is part of these scripts.

## Printer boundary

The [sensor notes](https://github.com/jonathanperret/vision-print-cam/blob/2233f60411d6ab08d35c6a2479cf74d254c5e9aa/re/sensor/notes.md) explain why the generic PD0 reset pulse is wrong here. The board-specific source transformation checks the upstream camera.c digest, uses the index 0 probe at 16 MHz, the 24 MHz setup table with CB and CC set to 30 hex, and avoids the other profile's PD0 writes. Sensor index 0 still needs a physical lens and orientation check.

The [stock print model](https://github.com/jonathanperret/vision-print-cam/blob/2233f60411d6ab08d35c6a2479cf74d254c5e9aa/re/printer/stock_model.py) describes a 384-dot row and 32 grayscale comparisons per dot. The app stores the number of positive comparisons per dot. This only models the image. Stock boot can leave PA9 high, which means heating if the supply is enabled. PD13 and PD15 are shared with the sensor. Real drive would need confirmed pin states, timing, supply sequencing, temperature and battery guards, paper detection and shutdown behavior. None of those protections can be inferred from a successful simulation.

### Optional stock playback experiment

Use a **copy** of a camera JPEG and a new output filename on a computer. The C engine applies the shutter gate, develops the frame, rotates it into paper order and adds the readings. The result is a baseline 672 × 384 JPEG between 512 and 204800 bytes. The script refuses to overwrite an existing file.

```sh
python3 stock.py original.jpg receipt.jpg --fr
```

The output is a candidate for the camera's original playback and print menu. The stock file browser's naming requirements, rotation, scaling and actual print result have not been tested. This is a separate offline experiment. It makes no writes to the device.

For a pixel comparison after both emulator runs, use Node.js and Pillow.

```sh
node compare.cjs emu
node compare.cjs sensor
```

This loads the actual shipped game WebAssembly, feeds it the same luma plane, reduces each emulated panel screenshot back to RGB565, then compares every pixel. It checks the English and French labels, aim, numeric score, trace, palette and absence of filaments after capture.

## Bench result

The [native panel](proofs/panel.png) and [French panel](proofs/french.png) are direct emulator captures. The [roll](proofs/receipt.png) is the private virtual paper buffer in feed order. The [French playback JPEG](proofs/playback.jpg) is an offline export, rotated for landscape playback. The input photo is lab frame 002, [Beautiful Trees In A Backyard](https://commons.wikimedia.org/wiki/File:Beautiful_Trees_In_A_Backyard.jpg) by Chase Bohannon, CC0.

On both the default synthetic fixture and the backyard photo, the panel and WebAssembly agreed on every RGB565 pixel. All 196608 photo dots agreed for the same 320 × 240 input. The host C tool and emulated board also agreed on the complete uncompressed receipt, including its text. The game uses a higher-resolution print input and a different simulated paper profile on phones.
