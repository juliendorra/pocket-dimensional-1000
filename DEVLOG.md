# Pocket Dimensional 1000 · Development log

What if an inexpensive instant camera could sense a being it could never show on its screen? The one piece of evidence would be a thermal print, already beginning to fade.

The first four entries reconstruct decisions made before this repository existed, using the design conversation, the supplied hardware report and the publication history. Later entries refer to commits in this repository. Hardware details from the report have yet to be verified on the bench.

## 01 · The camera that ran Doom

A friend had demonstrated Doom on an Action Vision instant camera, product 3222538. This suggested enough computing power for a game. The report described an AppoTech JT5295 in the AX3295B family, little-endian OpenRISC, 2 MiB SPI NOR, a 240 × 320 NV3030B display, and seven keys sharing ADC channel 3. We carried the measured button thresholds into [the decoder](camera/vision.h).

The warning about the unanalysed printer and sensor described the state of the earlier investigation. The actual goal was to use both. We looked for [the public Doom port](https://github.com/matu6968/Action_Digital_Kids_Camera_DOOM) and [the related SDK](https://github.com/matu6968/appotech-sdk/tree/9d2445caa5373ccbdcdfd69f813b705e9a3f2b78). Neither supplied a verified board profile for this unit. Even PA7 changes roles, from the reported status LED to the Silvergear paper input.

We split the project into a shared integer C engine, an experimental [camera integration](camera/main.c) and a playable browser version. The host tests exercise the shutter, camera suspension, print submission and error paths with simulated devices. The real sensor, motor, head, thermal protections, power budget, screen reset and audio routing still need board-specific verification. PE15 stays untouched. See the [port notes](README.md#vision-instantanée-action-3222538--état-du-port).

## 02 · Finding something in the trees

The original idea was to hide beings between zones of high spatial frequency, especially in foliage. We chose gradients and their distribution across small blocks, cheap enough to try on a pocket device. A textured patch must have enough active blocks before the shutter unlocks. A single bright edge is less persuasive than detail spread throughout the reticle.

The early web prototype was called PHASME. We switched to the phone’s live rear camera, used the supplied photograph of the device as the reference for its back and controls, and separated the 320 × 240 analysis from the 640 × 480 exposure. A simulated print fades in 60 seconds. Physical fading depends on paper, light and heat.

## 03 · Invisible until printed

A creature pasted over the image felt detached from the scene. We moved to filaments stretching between real contours and bending the original luminance. The blue false-color preview gives the impression of thermography. It encodes visible light. The screen reports dimensional resonance and never renders the being.

We replaced a register, hunting guide and photo-source switch with a live-only camera, bilingual French and English controls, a gray shutter when locked and a white ring around red when ready. The receipt gives four fictional properties instead of a species name. Edge density became Earth tether, mean luminance became temporal drift, standard deviation became tachyon pulse and the connections inspired ubiquity. These are game readings.

## 04 · Sound, fiction and the product

The proximity cues, detection beat and shutter came from a shared 8 kHz mono synthesizer. We considered [a real printer recording](https://youtu.be/A8_HfgsX9HQ?t=156). No verified sample was bundled. The browser has a synthesized fallback, and physical audio remains disabled pending routing checks.

After exploring names, the premise became a household survey product from a parallel world. The owner checks the corners of a room for resonance, presses once and receives a dimensional receipt. The smallest, friendliest appliance on the shelf still leaves the question of what lives in the house unanswered.

## 05 · First repository snapshot · 8691ea3

The first Git snapshot collected the game, shared renderer, camera code and first carton artwork. The role of the paper was already fixed. The visual identity was still changing. The public game retained the original PHASME URL so existing links would survive the new product name.

## 06 · A repeatable photo lab · 5c12577

One scene could make almost any renderer look convincing. We selected 100 everyday-looking photographs from 97 Wikimedia Commons contributors, 25 each for homes, holidays, landscapes and cities. We could judge framing, but could not verify the contributors’ professional status. The [manifest](lab/credits.json) preserves sources, authors and licenses. Photos are downloaded when rebuilding the offline lab and kept out of the public camera.

The lab uses the same C exposure code as the game. We added curvature, displacement, strand and intensity controls, split comparisons and manual aiming. Automatic aiming first favored maximum resonance, which hid the interesting near-threshold cases. We changed it to prefer a valid patch near the center.

## 07 · From mystical packaging to a household appliance · 6bef66b

The first purple sky, luminous eye and rainbow aura pushed the fiction too far toward the mystical. We kept a hint of strangeness in a reassuring cream, teal and orange carton. The packaging dropped the real-world brand. The offer settled on 7,000 Units, including two rolls. A cat watching a corner and a family picnic became the two ad concepts.

[The print generator](art/print.py) builds a bilingual eight-page A6 manual, four ads and an A3 cutting template. The 130 × 130 × 55 mm volume is provisional. Test the folds and fit with the camera and both rolls before committing to card.

## 08 · What the thermal head does · d6707b3

Scanned prints showed soft blacks, interlocking dots and bare paper. A comparison of the same flower at three strengths distinguished grayscale from binary dot printing. The [printer simulation](web/thermal.js) approximates a 384-dot head, optical spread and feed variation. The reference profile follows the related SDK’s serpentine 48-weight diffusion. The alternative uses a shorter kernel and varies its threshold more in smooth midtones than at edges.

On nine flat fields, adaptive diffusion reduced variation in 8 × 8 dot coverage in eight cases. The reference profile retained the characteristic winding patterns in the scans, so it stayed the default. Neither test establishes how this exact camera prints. We added six-print proofs, portrait and landscape strips and prefiltered small previews to avoid screen aliasing.

## 09 · A fauna instead of one repeated shape · 9f598fb

The first renderer kept connecting opposite edges with four spokes. Varying curvature alone left the same silhouette. The backyard photograph in frame 002 became a controlled comparison for six structures, including branching growth, coiling ribs and trailing membranes. The first curves looked too much like line art. We refracted more of the underlying photograph, added dark edges around bright seams, lifted the background 30% toward white and kept a separate intensity control. We also constrained the free ends near the cropped paper edges.

The 100-image check produced all six families. The lab preserves the previous renderer for comparisons. The full-frame game and lab agreed on identical test inputs. See [the lab guide](lab/README.md) for reproduction.

## 10 · What makes it the same being?

The checkpoint before this experiment is 9f598fb. That generator is repeatable for identical bytes, aim, detection band and settings. It mixes the strongest edge coordinates and gradient with 25 brightness samples. A tiny pan or a change in exposure can therefore replace the entire creature. The next test is whether nearby views retain a distinctive body, move with the scene and vary in their finer strands. Unrelated views and repeated patterns must be checked too.

### Registering repeat visits

A hash of raw brightness only answered “are these bytes identical?” We kept that deterministic seed for first sightings and added a second path for repeated captures. Each of the last twelve places remembers 63 small patterns of relative brightness, the original point and the identity seed. A search over pan and scale estimates where that point went. The body keeps its growth parameters and attaches to fresh edges in the new frame. The first view remains the reference to limit drift. Moving the aim far away can start a different encounter. Closing or reloading the page loses the records. There is no GPS or photo archive.

Our first 35-point matcher kept only 24 of 93 large zooms. More points helped, but relaxing the cutoff caused false returns. We added an independent check on patch brightness after subtracting the global exposure difference. On the 100 lab photos, 96 center crops had a usable edge. Of the pairs with usable edges, identical inputs repeated 96/96, a 23 × 13 pixel pan matched 94/95, a 1.17× zoom 92/95, a 0.86× zoom 92/95 and a 1.5× zoom 74/93. Each movement included an exposure change. There were zero reported returns in a sequence of 96 first visits. This is a tuning set, with synthetic movements and forced detection bands. It cannot establish performance under rotation, parallax or moving subjects.

Run `python lab/test-place.py` with Pillow and the lab photos. Open `#2-spot` in the lab for six views of the backyard. The lab labels forced exposures below the shutter threshold with an asterisk. Its simulated pans extend the outer pixels and the test script uses wider source crops. The game still requires a positive scan.

## 11 · What fits on the actual panel?

The old viewfinder stretched a 320 × 240 sample onto a 640 × 480 canvas, then placed browser text and a second canvas on top. Its last gradient could borrow a pixel from the next row. We moved all live HUD pixels into a shared 320 × 240 RGB565 buffer, matching the rotated 240 × 320 NV3030B. The web print source stays at 640 × 480.

The analyzer shows where spatial detail occurs across the picture. Its 100 two-pixel bars count horizontal and vertical differences above the detection threshold. The middle eight rows get extra weight to preserve peaks on busy scenes. An underline tracks the width of the actual 64 × 64 detector. The percentage uses that detector and its block coverage rule. The trace is neither a time series nor a Fourier spectrum.

At phone scale, the whole camera only leaves about 169 CSS pixels for the LCD on a 390-pixel viewport. We checked French and English with a test stream in Chromium, added an enlarged view of the same pixels, outlined the reticle and gave labels an opaque background. The readouts move away when aiming near the top or bottom. The 320 × 568, 390 × 844 and 844 × 390 layouts fit in the test. The browser test cannot measure the panel’s contrast in sunlight. Run `node lab/test-lcd.cjs` to check the frame bounds, languages, edge aims, trace response and untouched source.

## 12 · The 211646 board

[Jonathan Perret’s project](https://github.com/jonathanperret/vision-print-cam/tree/2233f60411d6ab08d35c6a2479cf74d254c5e9aa) provided a matching board profile and CPU emulator. This changed two earlier assumptions. PD0, used for sensor reset on a related camera, is a printer motor phase here. And a landscape print is 672 columns of 384 dots. We retained the first SDK prototype for historical tests and started [a separate RAM application](camera/vision211646/README.md) from the matching sensor probe and SDK.

The application renders the shared LCD and accepts the ladder keys. The sensor path selects index 0, checks for a powered printer supply and verifies the 0x39 ID before sending a setup table. The emulator has no image sensor. We added a host-only test that supplies a luma frame plus a second test with a mock sensor bus and DMA completion, including failure cases. We are building the AppoTech toolchain from its pinned sources. The compiler needs little-endian OpenRISC and no branch delay slots.

The printer code in the reference repository is a model based on static analysis. We translated the comparisons into 0–32 positive passes per dot in memory. An initial paper proof forced the reader to turn the camera photo sideways to read the values. The second version puts both upright in landscape orientation. A host test checked all 33 levels, rejected a flat field, retained photo pixels across a language change and encoded a baseline JPEG for an optional stock playback experiment. We have no measurements for safe heating, and no stock playback or physical sensor test. The app never enables printer power.

### Timing and readability checks

The SDK extends a 14-bit timer in software. A computation that monopolizes the processor for half a second could miss a wrap. The board now services the timer and peripherals between scale hypotheses and between strips of the rendered image. It clears the working copy after development and expires the virtual receipt after one minute.

`node lab/test-return.cjs` now exercises the shipped 640 × 480 WebAssembly path, including a return after another capture, a different detection band, the 12-place replacement policy and memory reset. The LCD test measures a minimum nominal contrast of 16.3 to 1 for the text and analyzer against their backing, computed from RGB565 values. The physical display and ambient light remain unmeasured.

## 13 · On the emulator

The pinned binutils, AppoTech GCC 16.2.1, picolibc and libgcc built from source. Both RAM images linked as 32-bit little-endian OpenRISC. The SDK accepted the clock transitions and memory reservations. The builds used no flash dump, camera owner's photos or game assets.

We exercised the unmodified emulator with a synthetic frame and the sensor application with a host-side I²C and DMA mock. The mock supplied 29 frames during six emulated seconds with the backyard photograph. This count includes a capture and is not a prediction of physical frame rate. Both the unknown-ID case and the powered-supply case rejected capture. SHUTTER left the viewfinder unchanged. M switched it to French.

![English emulator panel](camera/vision211646/proofs/panel.png)
![French emulator panel](camera/vision211646/proofs/french.png)

Both languages and the frame after the shutter matched the web LCD exactly, 76800 pixels per frame at RGB565. The first desktop paper comparison exposed a C portability issue. Some function arguments drew random numbers and compilers evaluated the arguments in different orders. We sequenced the draws explicitly. All 18 comparison renders across six forms were unchanged in WebAssembly. Both test inputs now match on all 196608 photo dots between the emulator and the web engine at the same source resolution. The host and emulated versions match on all 258048 bytes including the readings.

![Landscape playback proof with French readings](camera/vision211646/proofs/playback.jpg)

This is the host JPEG, made from [Beautiful Trees In A Backyard](https://commons.wikimedia.org/wiki/File:Beautiful_Trees_In_A_Backyard.jpg) by Chase Bohannon, CC0. The [emulated print buffer](camera/vision211646/proofs/receipt.png) shows the original feed orientation. The web game retains its own 640 × 480 print source and thermal simulation. A physical sensor trial and a print from the original playback menu are still outstanding.

## 14 · The printer works on Jonathan’s camera

Starting point for integration is a04aefe. We checked [32 upstream commits](https://github.com/jonathanperret/vision-print-cam/compare/2233f60...deb2e4a), including the standalone SDK, two-lens live preview, the panel tear fix, the Rust SDK and web emulator, and the staged printer tests. The published firmware image supplies the verified sensor tables. The [owner’s test report](https://github.com/jonathanperret/vision-print-cam/commit/c33a763) supersedes the older “emulator only” note in printer4. The owner saw a successful mirrored-buffer print. Reversing the order of dots on the head makes the text readable.

The verified job is 384 × 48 dots, followed by 80 feed lines. Our earlier 384 × 672 virtual print is fourteen times as long. We will preserve the tested job length, pass budget and interlocks for a first compact receipt. The full photo remains available through the existing offline and simulation paths. We will test the combined image in software without connecting to a camera.

## 15 · Matching the live display

The previous simulator already used the 320 × 240 RGB565 framebuffer. We traced what happens between that buffer and the glass. The status bar occupies 30 rows and the analyzer occupies 52. They move out of the way of the aiming square. In every position, 320 × 158 samples remain visible. Survey sends the panel an NV21 image with one pair of colour values for every 2 × 2 block. That gives the live area 160 × 79 colour pairs. We reproduced the conversion and the emulator’s RGB565 output in [panel.js](web/panel.js). Enlarging the view shows the same pixels. Detection still sees all 320 × 240 samples, and the web receipt keeps its 640 × 480 source.

The rendered web panel and emulator output agreed on all 76,800 pixels after printing with both lenses, including the English and French overlays. This verifies the software conversion against the model. Actual optics, sensor scaling and physical colour reproduction remain unmeasured. The managed browser preview relay timed out during this pass. The public deployment succeeded. The phone layout was not rechecked on a device.

![Survey LCD](camera/vision211646/proofs/survey.png)

## 16 · From a photograph to head pulses

[Survey](camera/vision211646/README.md) shares the game’s scene development code and uses the standalone SDK at 2ba7db6. We kept Jonathan’s 48-line job and replaced the fixed test pattern with an in-memory strip. A thumbnail gives context and a second view brings the filaments closer. The four readings occupy the other half. We adjusted photo darkness to reserve headroom below the upstream limit. The hardware path assumes a full battery. It has no voltage measurement. This is a reason to keep the first experiment short.

![Simulated dot passes viewed from the paper side](camera/vision211646/proofs/strip.png)

The first integrated test showed a live scene but missed button presses. The colour conversion was taking longer than the ADC’s five-millisecond timeout between polls. Polling every two rows fixed it. The next test printed successfully but failed to recover the same lens. The preview model checked lens power only at selected events, missing a power pulse between bus operations. We taught the combined model to observe the writes that select a sensor. The board still requires a valid ID before it will proceed.

We ran the integrated emulator twice, with a synthetic pattern and the same CC0 backyard photograph as section 13. For each input we tested front capture with SHUTTER and mirrored selfie capture with PRINT held through recovery. For each complete job Jonathan’s checker reconstructed 3,072 passes, 512 motor half-steps including the feed, and 18,432 dot positions with zero differences from the host renderer. The display recovered without revealing the developed image. A short press, a flat scene, a supply already high and a bad sensor ID produced no print. Missing paper, a hot head and open or shorted thermistor readings produced zero strobes. Losing paper or simulating a rapid temperature rise during a job stopped it after 1,344 of the 3,072 pulses and the supply returned low.

The [next four upstream commits](https://github.com/jonathanperret/vision-print-cam/compare/deb2e4a...6e20b26) added Rust toolchain setup and a key-ladder pitch demo. The preview and printer code stayed unchanged. We kept the tested revision pinned. There has been no physical launch of Survey, no flash write and no full-length hardware print.

## 17 · Can a place survive a change of viewpoint?

We start at 5593d90. The field observation is that recognition works sometimes, then loses the creature when the photographer moves. The existing matcher tries translations at eight-pixel intervals and fourteen scales on a fixed grid. It cannot estimate a rotation. Its 25-sample seed is deliberately sensitive to the first image. Any missed return therefore looks like a completely new creature.

This investigation will compare the existing C code, a global perceptual hash and small local hashes with geometric verification. We want to measure identity reuse, wrong identities, position error and time on the emulated processor. We will separate generated camera motions from real repeat visits and keep the deployed game unchanged while comparing methods.

## 18 · Matching an attachment across motion

We implemented local binary comparisons at up to 48 landmarks. Two well-separated matches propose a pose. The first prototype recovered every eligible return on the initial eight synthetic movements in the development sample, then falsely recognized 26 of 190 unrelated gallery queries. This exposed the weakness of counting only landmarks that voted for a pose. We now check the pose against all visible patches and suppress repeated codes. This brought false recognitions down to zero in the revised development galleries. Gallery sizes changed slightly because fewer references merged during enrollment.

A rotation of ten degrees in a simulated scene is a modest test. Four real Oxford sequences revealed how easily the model lost track at wider angles. The fixed-pattern matcher recovered 11 of 40 directed pairs. A second code steered by the local brightness direction raised that to 32. We run that pass only when the first one fails. Twenty-four real Oxford frames were used for this investigation.

The [research builds](lab/recognition/README.md) include a two-engine comparator and a timer probe on the emulated OpenRISC. The final candidate used 10,656 bytes for twelve places. With the cache full, the combined movement took 305 ms, a wider rotation took 672 ms, and a new scene took 695 ms. The earlier 237 ms intermediate result predates the orientation feature. The full application linked with 3,648 bytes spare in the main window. Neither the published game nor a physical camera was changed.

## 19 · More places, more difficult returns

After fixing the matcher, we added [200 Commons photographs](lab/places.json) from 130 additional areas, preserving the original 100 and their regression tests. Photos were selected from 500-pixel thumbnails with author and license data. A location label refers to the vicinity searched. We reviewed contact sheets and marked 35 pairs with shared subjects before testing either matcher. The two directions are separate trials. The other photos let us try similar-looking streets, landscapes and structures as distractors. Fifteen Middlebury stereo pairs supplied a smaller, controlled change in viewpoint.

The local matcher retrieved 413 of 416 eligible synthetic returns, 30 of 30 directed stereo pairs and 25 of 70 real Commons returns. The existing matcher retrieved 227, 27 and 17 respectively. Similar crop tests alone greatly overstate field performance. The prototype avoided false matches on the first photograph from each of the 130 new areas, where the old matcher made one. Repeated façades and moving foregrounds remain difficult. On the Brooklyn photographs an extra browser resampling changed the decision. The offline field comparator now embeds the same luminance planes used in the host test.

Keep the current game as the control until field trials with the actual camera establish what changes between captures. The next question is whether a second verified view per location can bridge larger viewpoint changes without letting the identity migrate to a neighboring building.

During browser verification, the simulator also applied the motion demo’s center crop to actual pairs. This discarded half the width and height. We separated the two paths so the full frame reaches the matcher for real pairs. The browser now reproduces the C test totals of 17 and 25 on the 70 trials. All 200 new photos rendered in the filament gallery.

## 20 · A creature without a place index

Starting point ba2c30f. The new objective changes what counts as success. A recognizable body in the same general zone matters more than recovering a precise point. The simulation should be able to regenerate that body from one image after a restart. We will preserve the local-landmark build for an explicit comparison. The main simulator will use a separate module with no place cache. We will measure family agreement from independent views, similarity of shape parameters and the risk that too many different scenes look alike.

## 21 · Let the image grow the body

Preserved the previous local-landmark experiment as a separate simulator at `?engine=landmarks`. Its twelve places disappear on power-off. The default engine now derives all appearance decisions from a single frame. We kept the 80 × 60 luminance reduction, local comparisons and live contour pins. We replaced the search for old patches with 20 pooled measurements at three scales. Fifty development photos and synthetic movements helped choose four combinations that vary gently as framing changes. Only the fixed coefficients ship with the simulator.

The first two values set a family. All four bend and stretch the body. Tiny changes used to scramble the pseudo-random sequence, so we fixed that sequence per family and let geometry carry the variation. The shutter still requires a signal. Only the thermal print reveals the being. Physical camera builds are unchanged.

[Cold-start tests and limitations](lab/recognition/README.md#single-image-generation) show 323/416 same-family returns on simulated movements and 16/35 on independent overlapping views, compared with 78 and 6 for the old generator with memory cleared. The 640 × 480 WebAssembly run agreed with native C on all 70 real photos and retained the family on 16 pairs. A fresh module and fourteen intervening shots left identical inputs pixel-identical. An offline proof sheet used the simulator's thermal pipeline on CC0 photos 2, 60, 94 and 29. On the pier, zoom and tilt crossed into another family. Different places also converge too often on family one. Future tuning should measure both diversity and resemblance on fresh phone sequences.

Both simulator routes passed the video-stream harness, shutter, language, ticket, restart and permission tests. The managed browser preview relay timed out. Physical phone behavior still needs field testing.

## 22 · Field camera protocol

Checkpoint 1def303. Compare the two shipped WebAssembly builds on the same live exposure. Keep the public game independent. The private field camera will record a reference, a candidate, the operator's judgment and the GPS/time suggestion separately. Location must never reach either generator. A nearby building, a new floor or a camera turned around in place can invalidate the suggestion. Preserve the exact input pixels for replay and make saving a deliberate action.

## 23 · Paired captures for future benchmarks

The private field camera runs the two published 1def303 WebAssembly engines on copies of one 640 × 480 luminance frame. Each review presents both simulated thermal prints, the color source and the pinned reference. Only explicit saves reach the archive. Discarding restores a snapshot of the landmark engine so a rejected shot cannot become a hidden part of the next test. New series and archive reference selections start with a cold matcher.

The GPS/time suggestion combines distance, two accuracy radii and a ten-minute visit window. Missing or imprecise fixes can leave the label unresolved. An operator can correct the suggestion and both values remain available to measure labeling error. A later return to the same spot is a separate visit. The [field protocol](field/README.md) records the thresholds and replay instructions.

The private Site stores metadata in D1 and images in R2. The two read-only analysis tools omit coordinates. The first deployment had no observations table. Packaging the migration journal and SQL at the archive root fixed it. We verified the production columns and owner-only policy. The local harness tested simulated capture, GPS, pairing, discard, retry, owner isolation, read-only tools, deletion and exact result replay. No user photographs went into the repo or the tests. The managed preview relay timed out, so physical camera, browser GPS and hosted image retrieval still require a field test.

## 24 · Archive upload size

The first phone report looked like an authentication failure. Production reads returned 200, while two uploads of 1,993,982 bytes returned 400. We could see the request size and status only. The original validator rejected any individual JPEG above 680,000 base64 characters. A pair of simulated prints with a synthetic source reproduced the failure. In a separate JPEG trial the two prints took 723,128 and 724,096 characters and the corrected endpoint accepted the 1,965,626-byte record.

The worker now caps the complete request at 6 MiB, preserves the exact Y8 length and validates each JPEG separately. New clients report size, session and format errors distinctly and offer a JSON download if saving fails. An existing tab can retry the same draft against the updated worker without recompressing it. The regression harness checks two large prints, malformed input, the overall limit and a retry. The actual failed photos were never available to us.

## 25 · Fixed center aiming

The field camera and both public simulator routes now use the center (160, 120) of the 320 × 240 display for the reticle, scan and exposure. Move the phone to aim. Taps, drags and arrow keys no longer change the target. Zoom still crops around the center. The simulator’s back button resets zoom. Old field records keep their original coordinates for replay.

The field test checked saved coordinates at 1.5× zoom. Both public routes passed simulated camera tests covering arrow keys, pointer handlers, zoom reset and exposure.

## 26 · Why the centre needs to stand out

Starting point e8c6118. Jonathan Perret's [9dde170](https://github.com/jonathanperret/vision-print-cam/commit/9dde170) on sd-launcher follows a camera test where almost any texture was enough to capture. His [notes](https://github.com/jonathanperret/vision-print-cam/blob/9dde170/rust-sdk/pd1000/README.md#L108-L116) call the 180% threshold and 1 s hold first guesses. In one 420 s session the original detector qualified for 374 s, the stricter spatial condition for 23 s and the full lock for 13 s. Those durations describe the player's session. There was no reported comparison establishing 1.8 as optimal.

Bring the two independent scales and the timed test to both web game routes. Keep the centre fixed, leave out the moving peak indicator and use a thin progress line. Preserve the indexless generator, the comparison engine, immediate simulated printing and the separate field experiment.

## 27 · Two profiles and one frozen analysis

The public game and its landmarks comparison now measure the same 100 column and 52 row bins as the Rust port. Each axis uses its peak or 96, whichever is larger, for display only. The side strip stops before the lower graph. A line under the status fills for one second, drains at double speed and resets after a sampling gap over 350 ms. There is no moving locator. The contact tone and green shutter require a complete lock. No changes were made to either generator or the private field camera.

For a sensitivity check, convert each of the 300 local lab JPEGs to Pillow L, centre-fit to 320 × 240 with bilinear resampling, then run zone.wasm scan and both raw ratios. 278 frames passed scan alone. Applying both axis thresholds at 1.2, 1.4, 1.6, 1.8 and 2.0 left 77, 43, 27, 17 and 10 frames respectively. This is a fixed framing test. It measures neither the time to find a target nor how long someone can hold it.

The follow-up restored confirmation. Capture now freezes the graphs and develops a pending image off screen. Four meters show tether, drift, pulse and ubiquity. Drift is centred on zero, and the ubiquity bar saturates at 32 planes. SHUTTER or PRINT confirms. Discard or 60 seconds of inactivity clears the image and restores the comparison engine’s previous memory. The receipt fades separately. A short M press or the language button switches French and English during aiming and review. The language changes independently of the captured data.

“Echo from the future” is already in [our baseline](https://github.com/juliendorra/pocket-dimensional-1000/blob/8691ea3/web/game.js#L376-L377). Positive rounded temporal drift chooses the future, negative the past and zero the synchronous message. [Jonathan’s port](https://github.com/jonathanperret/vision-print-cam/blob/f010c4e/rust-sdk/pd1000/core/src/receipt.rs#L75-L85) explicitly describes the browser rule. Neither commit cites an external source.

Both routes passed Node tests using their shipped WebAssembly modules and simulated live frames, including a language round trip during review, the two confirmation buttons, discard and expiry. We inspected both languages at native LCD size and rendered a sample receipt. The managed browser relay timed out. Physical phone testing remains open. Published as Site version 13. The Mac RAM package was left unchanged.

## 28 · Dimension discretization

The original “Développement” banner was in the Rust RAM port. A source patch against 9dde170 replaces it with two fixed lines and one to three cyan dots. The simulator holds the same frozen exposure for three quarter-second phases before the readings appear. Changing language keeps the current phase. Discard, power off or camera loss cancels pending callbacks. The one-minute confirmation window starts with the readings.

## 29 · Indexless landscape build for the 211646

The working RAM image is now C. The Rust banner patch is an optional upstream reference. We pinned printer5 from Jonathan Perret at 9dde170 and built the game with the web engine's own PD_ZONE and PD_COOPERATIVE. The program and buffers exceeded the original runtime bank together, so we used the Rust port's existing RAM reservations and moved the hunt object into the extra bank. The capture, print and sensor drivers and printer caps are unchanged. French is the startup language. Short M changes language. Either shutter or print can confirm the pending shot after a release.

The original 384 × 288 image becomes 408 × 306 within a single stock 512-line job. No scene crop. The right-hand strip is 104 dots wide. The simulator in Jonathan's emulator rendered build f9a1ec4b0c3b534c with the same form 5, six connections and developed Y8 checksum f49df596 as zone.wasm on the 640 × 480 test scene. The two confirmation orders both gave 512 printed lines, 80 feed lines and 32,768 strobes. No paper, a hot head and a discard produced zero printed or fed lines. These are emulation results. The Mac launcher was dry-run only.

## 30 · Colour as a habitat cue

The six families remain Mantle, Sails, Coil, Dendrite, Vortex and Plume. Colour acts on the two family axes and the shape coordinates before drawing the ribbons. It cannot change the measured resonance or choose a new anchor. The on-screen blue palette is applied later and never enters the descriptor. A 40 × 30 grid of V,U pairs is sufficient, 2,400 bytes. The browser estimates chroma from the original RGB frame. The camera reads four NV21 chroma pairs per tile in the captured photo. Neutral inputs reproduce the previous luminance-only seed. The landmarks comparison and archive replay retain their old inputs.

We tested all 300 images from credits.json and places.json using `python3 lab/recognition/colour.py`. Each source was centre-fitted to 800 × 600. We compared its reference crop with a horizontal move, vertical shift, closer crop and wider crop. These are synthetic transformations. We tested the family decision independently of the live lock. Percentages describe identical family assignments across 1,200 pairs, not exact filament geometry or recognition accuracy in the wild.

| Seed | Changed reference families vs luma | Same family after movement |
| --- | ---: | ---: |
| Luminance alone | 0 | 83.0% |
| Rarest supported central hue | 47 | 80.4% |
| Regional palette | 87 | 84.8% |
| Regional plus central accents | 102 | 83.7% |

We chose the blend for more changes with comparable stability. A hue needs five central samples to get an accent bonus. The most common family still exceeds the least common by 77 to 18. This algorithm responds to colours, not semantic place names. A forest and a city can still share a family. No new anatomy was added.

The native C and WebAssembly engines agreed on every developed luma byte for all 300 reference crops given identical colour grids. Camera build 1886866962f242e5 passed the clock check and the same emulator print, discard, no-paper and hot-head cases as the baseline. The emulator synthesizes neutral chroma. Its neutral print matched the original test exposure. Sensor colour and white balance remain unverified. Mac dry run only. The public simulator shipped as version 14, with a landscape ticket, bilingual processing dots and colour on its indexless route.

## 31 · The six-family field atlas

The [field atlas](art/atlas/) pairs six corpus photographs with simulated thermal prints. It is available as three inline pages and two PDF sizes so a phone can open the plates without a workspace download. Both PDFs keep the source and licence links.

## 32 · Smoother viewfinder and a light for dark places

On the 211646 the previous preview repeatedly converted each RGB565 pixel to luma and chroma with three divisions. It also computed a legacy graph that the second pass covered. The new path uses a 256 KiB lookup table in the spare codec bank. It adds four pixels at a time using three 10-bit fields. Each sum is at most 1020. Only the visible 290 × 158 scene needs a palette pass. The LCD resolution, detector, exposure, colour seed and printer limits are unchanged.

On the same fixed high-detail scene in the WebAssembly emulator, count completed panel frames between emulated seconds 2 and 5, sampling every 3 ms. Dividing the frame difference by time between the first and last samples gives 7.93 fps for 1886866962f242e5 and 19.93 for 2eac85be8012c14d. The largest observed interval dropped from 136 ms to 60 ms. Locked LCD pixels and the 592-row simulated paper were identical to the baseline on this fixture. Both confirmation orders worked. Discard, no paper and hot head yielded zero rows. The emulator does not predict physical cache behaviour, low-light exposure time or actual panel timing.

The 211646 stock ir driver supports a latched light on PB0. UP toggles it only while aiming. It defaults off. We chose a 30-second limit because we have no continuous-duty specification. The emulator logged on at 2.016 s and off at 32.033 s. In a separate toggle and capture run it went off after exposure and the print matched the baseline. This tests the control flow only. A real LED, thermal behaviour and USB upload remain untested.

Public simulator version 15 requests 30 fps and follows new video frames instead of a 100 ms timer. Older browsers use animation frames with a video timestamp check. A watchdog clears a stale lock after the 350 ms window. The full 640 × 480 exposure, graph dimensions and one-second hold stay intact. The packed conversion plus saturation tables matched the previous panel renderer byte for byte on eight test frames covering all RGB565 inputs.

On phones advertising torch control, the bolt beside the sound button switches on a steady light. It turns off at capture, backgrounding or camera shutdown. The phone relies on its camera driver for continuous use. Run `node lab/test-viewfinder.cjs` to check fresh frame timing, stale lock expiry and lamp release. Both game routes also passed simulated capture, review, language switch, discard and print tests. Physical phone performance and torch compatibility still need field testing.

## 33 · Receipt label alignment

The right column now starts its four labels five dots from the photograph in both languages. Each reading remains centered across the full 104-dot column. The web receipt uses the same relative inset on labels only. Compare the emulator proofs in [French](camera/vision211646/proofs/landscape-fr.png) and [English](camera/vision211646/proofs/landscape-en.png).

For RAM build b721fe74d5619589 we replayed both confirmation orders and compared the full 592 rows with 2eac85be8012c14d. In each language the first dark dot of every label is at x = 413. No pixel changed outside the label rows in the right column. Both jobs printed 512 lines and fed 80. The launcher passed its dry run. The web thermal tests and both simulated camera routes passed.

## 34 · Twelve body plans

The original six silhouettes share their ribbon machinery with six additions. Corona grows around an opening, Strider has knees and contour-seeking feet, Colony buds hollow chambers, Loom crosses two rails, Baleen has opposing toothed jaws and Carapace grows a row of swimming shields. The lab can isolate all twelve plans. The live engine subdivides five of the six initial sectors using pooled directional balance, colour and shape coordinates. Dendrite was already relatively uncommon.

During development, the 300 reference crops gave 36, 32, 24, 18, 18, 30, 32, 27, 19, 17, 30 and 17 plan decisions. Across the four synthetic reframings per photograph, plan agreement went from 1,004/1,200 with six plans to 971/1,200 with twelve. These are development data used to choose the thresholds. Native and WebAssembly exposure bytes agreed for all 300 references. This step precedes the finer family catalogue.

## 35 · Can the 211646 keep discoveries without a card?

Located the stock settings record, verified its checksum and found zero photo slots in this dump. Reserved the unused tail of the settings sector for a two-marker experiment. The probe is an independent RAM image. It requires an explicit physical key hold and cannot erase. Stock saves can clear both copies. See [settings experiment](camera/vision211646/landscape/SETTINGS.md).

On the Rust emulator with a local flash snapshot export, a short hold and a partial second marker both left the image unchanged. A full hold changed only the two seven-byte spans. Rebooting the probe on that image reported both markers and did no writes. Host tests exercised all 15 byte boundaries for the probe and each of the 237 IDs. No physical write or Mac USB test.

## 36 · A catalogue, separate from the memory of places

The indexless engine now assigns 237 IDs to twelve body plans. Nine have twenty combinations and three have nineteen. Colour, local brightness, contrast and the pooled axes select a plan and a coarse cell within it. The cut points use quantiles from the 300-photo corpus and four reframings per original. Within a cell, proportions and contour attachments still follow the scene. The small catalogue codebook gives each ID a stable name in both languages. M switches the name in place.

The primary Bézier skeleton now generates a thickness field. Four treatments fold, hollow, terrace or transpose the photograph itself. Growth changes aspect ratio, bending, ribs, lobes and branching. Only the receipt shows the resulting body. The live detector, print confirmation and printer timings are unchanged. The time echo and receipt counter are gone.

The discovery store records only ID flags at successful analysis. Discarding an exposure still counts the discovery. On the web these flags live in browser storage. The optional collection build requires both hardware test markers. The ordinary RAM build cannot program NOR. A full two-copy save, a subsequent English capture after reboot, an interrupted second copy and a blank unmarked sector were tested with the emulator. [Screens and paper](camera/vision211646/landscape/README.md) show NEW, KNOWN, recovery and UNSAVED. Physical retention remains unknown.

## 37 · Looking at all 237 forms

[Interactive atlas](https://phasme-chasse-spectrale.juliendorra.chatgpt.site/atlas/) and [printable plates](art/catalogue/Atlas-237.pdf). Each plate fixes one credited scene from the corpus. A separate proof build forces the variant for controlled comparison. The production game does not export that override. The atlas can switch between source, filaments, relief and simulated thermal paper. The catalogue test checks 237 distinct bilingual names, unique rendered images and repeatability for every ID.

Run `python3 lab/recognition/species.py` with the restored corpus. The 300 baseline frames matched between C and WebAssembly byte for byte. Across 1,200 synthetic reframings the complete capture path retained 79.5% of body plans and 41.2% of IDs, counting missing anchors as failures. The descriptor alone had scored 80.9% and 42.1%. We saw 179 IDs in the baseline frames and 232 across all crops. These are calibration data, with no independent validation set. The proofs show all 237 even when a family was absent from those photographs.

To regenerate the plates, run `make web/atlas/proof.wasm`, `python3 lab/catalogue.py`, create a temporary proofs directory, run `node lab/test-catalogue.cjs /tmp/proofs`, then `python3 art/catalogue/plates.py /tmp/proofs`. The latter uses ReportLab, DejaVu and ImageMagick. Version 17 of the public Site includes the atlas and game. Web flows were tested with simulated browser inputs and the real WASM renderer. No physical phone test this round.

## 38 · macOS opening the settings probe

A Mac reported that Apple could not verify Launch.command. The USB, landscape, colour, torch and settings archives all retained owner execute permission. The torch and settings Launch.command scripts differ by the NOR warning. Added a [French verification and Gatekeeper procedure](camera/vision211646/landscape/SETTINGS.md) for the exact probe archive, leaving the firmware unchanged. Checked the manifest against its pinned digest and all files against the manifest. A modified launcher failed the check. A zsh dry run on Linux succeeded even with execute permission removed. Actual Gatekeeper approval and Mac USB operation remain untested here.

## 39 · Diagnosing a blocked stock check

The physical 211646 screen reported CHECK FAILED - BLOCKED before arming the settings probe. That path never calls program. There is no evidence yet of a failed write or of storage protection. Suspended the write trial pending diagnosis. A separate read-only RAM build (1d5574d93cf0dbfa) shows JEDEC, status, three subrange fingerprints and the complete prefix check, compares two DMA reads with byte reads, and reports the settings checksum and tail usage. The staged driver excludes write-enable, programming, erase and remote flash handlers. Both the reference and an altered test image remained byte-identical across emulator runs. The Mac launcher passed its dry run.

## 40 · Recovery before permanence

The probe has no USB service. Powering off an idle probe returns control to stock at next boot. Traced the SDK's early SHUTTER path, the shared ADC and the dependency on intact bootstrap code. Documented [recovery design and required hardware checks](camera/vision211646/landscape/RECOVERY.md). No permanent installation or flash experiment was performed.

## 41 · Same model, different NOR ID

The owner's read-only V2 screen showed SPI 3 ID 856015 SR 00. This reproduces in the emulator with the JEDEC response alone changed from 5E4015. The SDK stops before the status transaction, so the zero shown has no diagnostic value. The original guard prevented the settings write. The reason for the part difference remains unknown. V3 accepts the second ID exclusively in a driver without write-enable, erase, program or remote handlers. With Jonathan's contents and either simulated ID, the three identification probes, region checks and settings reads passed with identical flash before and after. Neither simulation establishes the actual layout of this unit.

Built the [private Mac backup and comparison](camera/vision211646/audit/) around Jonathan's stock/ROM checks and a read-only subset of the luxorparts SRAM reader. Removed the erase, program and write-enable code. Checked the resulting reader with the upstream OpenRISC simulator, including rejection of commands 2 and 3. Simulated two full reads, a short transfer, a changed second pass, an unexpected chip, a wrong ROM and a two-sector difference. Verified the extracted launcher's offline dry run. The report compares 512 sectors and selected byte ranges. Actual owner backups, status and restoration remain unverified. No private dump belongs in this repository.

## 42 · Read Only V3 on the owner's 211646

The physical screen confirmed the alternate 856015 ID on three reads, SPI 0 and SR 00. The four reference fingerprints matched. Two DMA reads agreed with byte reads at 0x1F8000, the local checksum validated, and all 3584 trailing bytes were FF. This supports the settings hypothesis for this device. A blank tail does not imply ownership of a sector erased by the stock settings routine. No write permission or reliable persistent collection follows from this result.

## 43 · The field register and 237 bodies

The first catalogue recombined five growth variants with four surface treatments. Texture alone made several animals look interchangeable. The second pass starts with 4,800 procedural candidates in twelve divisions. Variable-width spines, membranes, arches, split joints, sieves, chambers and satellites change the outline. Reject crowded and nearly empty candidates, then select against previously chosen silhouettes, including reflections. The frozen manifest stores one seed per existing ID. These numbers retain the website's previous discovery flags. Six optical treatments bend and expose the underlying photograph before thermal output. No offline mask or source photograph ships in the game engine.

The geometry takes 53,099 bytes. The device reads 17,541 vertices across the catalogue, projecting just the selected body onto the detected contours at capture. Each name was written in French and English with a shared four-character administrative reference. The LCD and receipt use at most 21 glyphs. The ordinary RAM build omits the discovery label. The web game still uses local flags. Site v18 adds a fixed reference photograph selector, a material-free silhouette view and access to the earlier filament method in the atlas.

Rebuild the frozen tables with `python3 lab/morphology/registry.py` and `OPENBLAS_NUM_THREADS=1 python3 lab/morphology/select_forms.py` with NumPy and Pillow. Use --select only to explore a replacement catalogue. Rebuild both WASM targets. Follow section 37 for the proofs, then run `python3 art/catalogue/silhouettes.py /tmp/proofs`. In 27,966 pairs of downsampled rendered masks on frame 05, including flips, IDs 48 and 53 were closest by cosine similarity (0.7253). This does not establish instant recognition by people. Across 300 photographs the native C and WASM results agreed. On 1,200 synthetic reframings, 79.5% retained the division and 41.2% retained the exact ID. This revision changes appearance and naming, leaving identity stability unchanged.

Emulated the C RAM build cde662b3ce916d81 on 211646. ST-F PONT SUR SOI appeared on analysis and the 512-line landscape ticket. The emulator completed 80 feed lines and the NOR copy matched the original. The launcher passed its offline dry run. The new game has no tested physical print yet.

## 46 · The return of the filaments

The original long curves survived in the comparison tool but had dropped out of ordinary play. One species per division now uses that renderer, and three in each division extend up to four fans from their outer joints towards remote edges. The other 189 retain the relief treatment. Each of the 237 IDs has a fixed treatment. The scene and colour descriptor that selects the ID remains indexless. Both renderers work from the original exposure. They seek local contrast at attachment points and interpolate between them. Neither traces every pixel of a contour.

The analysis and ticket use one or two words in French or English. Survey codes stay in the atlas. Examples include MADAME FAX, PLOMBAGE and TONTON RADAR. For a comparison, open an atlas card, turn on Anchors and alternate Filaments, Relief and Hybrid. Blue marks where the search started, red marks a successful edge and yellow marks the shared centre. The overlay exists only in the proof build.

The catalogue test checked 237 distinct prints on their plate images, repeatability, language pairs and the 189 / 12 / 36 split. On fixed photo 5 the closest pair of coarse silhouette masks scored 0.775 including reflections. That measure cannot establish how easily a human distinguishes them. Native and WebAssembly agreed on 300 exposures. With the existing crop test 79.5% retained the division and 41.2% retained the exact ID. Identity stability remains an open problem.

Run `mkdir -p /tmp/pd-proofs`, `node lab/test-catalogue.cjs /tmp/pd-proofs`, then the plates.py and silhouettes.py scripts in art/catalogue with that directory. For six paired comparisons run `node lab/anchors.cjs /tmp/pd-proofs` and `python3 art/catalogue/anchors.py /tmp/pd-proofs /tmp/anchors.pdf`. The latter draws the search coordinates reported by the engine over the source photographs.

RAM build 15d83e2ba05d0006 printed hybrid 195, ISSUE BIS, in the emulator. It completed 512 lines and 80 feed lines and the flash copy matched its input. The Mac package passed its dry run. This release has no discovery saving and has not run on the physical camera.

## 48 · Names you can recognize by sight

Read all 237 shapes against the same source frame, including the actual filament and hybrid variants. The new names pick out the strongest visible cue. Two round eyes on legs became BINOCULARS / JUMELLES (159), the two adjoining teeth became TWIN MOLAR / DOUBLE MOLAIRE (124) and the circle with sideways antennae became UNCLE RADAR / TONTON RADAR (140). The silhouette sheet prints both names beside each ID. Registry keys, anchors, style and scene selection are unchanged. The full catalogue, live-camera and bilingual atlas checks passed. The emulator printed the same receipt for ID 195 in RAM build 98d273c076e58d47, with a byte-identical flash fixture after the run.

## 50 · Nicknames for the beings

Some labels described what the field team saw without giving them a name for the being. We reviewed every silhouette and both languages. MOUSTACHE became MOUSTACHU / WHISKERS (035), JUMELLES became CURIEUX / WATCHER (159), and ISSUE BIS became ÉVADÉ / ESCAPEE (195). Where an object already sounded like a nickname, we kept it. Examples include DOUBLE MOLAIRE, SIX COUDES and MADAME FAX.

183 IDs changed in one or both languages. All 237 IDs, discovery keys and renderers stayed fixed. Compared all 237 printed images and 237 silhouette masks with the previous version, byte for byte. Checked both language tables in the simulator and atlas and ran the camera and atlas tests. RAM build dbfdf56ad8811db5 showed ÉVADÉ on the analysis screen and the 512-line receipt in the emulator. The Mac launcher passed its dry run.

## 51 · Field names, shapes and prints

Updated the bilingual field register, game and atlas together. The catalogue retains 237 stable IDs. The new rendering builds the relief strokes from fine strands. Twelve filament species retain their original rendering. The fixed-scene checks cover 189 relief species, 12 filament species and 36 hybrids. All 237 have distinct prints and distinct names in each language.

The receipt studio supports multiple selection, group alignment and layout export. The current 736 × 384 receipt has two rotated headings, a 560 × 384 crop, the two frequency traces, the species ID and the readings. The browser remembers discovery status locally. The standard camera game leaves that field blank. The printer deadline follows the line count while retaining the emergency power limit.

## 52 · Field tools and documentation

The browser acoustic experiment sends species numbers. Its synthetic tests exercise all 237 IDs in three bands. These tests do not establish acoustic range. The illustrated A4 leaflet, its offline editor, A3 carton and bilingual ads are in web/manual and web/kit. See [the camera observations](camera/vision211646/BOOT.md) for the two flash variants and the no-card webcam result.

The public C game built as `db86bb1e1d46a3d4`. In a 29-second simulated run a synthetic target locked, the shutter produced an analysis and PRINT completed 736 lines plus 80 feed lines. The head log counted one supply cycle of 13.428 s and 47,104 pulses. The emulator reported zero SPI flash transfers. Physical operation of this exact build remains unverified.

## 53 · The factory startup copy and the rest of flash

Mapped the [2 MiB factory image and compared three initial copy lengths](camera/vision211646/FLASH.md). The factory build leaves only 40 zero bytes before the end of its 497 KiB copy. The emulator shows selective SPI reads from the resource directory afterwards. All twelve apparently empty sectors before settings are white pixels inside a bitmap. We retained the original copy length as the baseline. The [documentation index](docs/README.md) links the project notes and printable material.

## 54 · Consolidating the development branches

Checked the ancestry of both naming branches and retired their local names after preserving their commits. The [branch history](docs/HISTORY.md) explains what reached main, why we changed approaches and which work remains separate. GitHub had only one branch. No remote branch was deleted.

## 55 · Recovery and WebUSB on main

Integrated the reusable third stage, WebUSB updater, Mac tooling, audio test target and emulator suites from the engineering branch. The [RC1 review](camera/vision211646/recovery/PERMANENT.md) separates earlier RAM trials on hardware from permanent-install simulations. Kept the original 497 KiB startup transfer. The [load-size tests](camera/vision211646/recovery/cold/EXTENDED.md) explain why reducing the transfer by one block from 144 KiB hid the descriptor and caused a healthy game to enter recovery.

Rebuilt the application and independent updater from the integrated source. Both application packages and the recovery fixture matched the previous build. All six commissioning cases passed, including live fallback after a partial entry. The update suite exercised game replacement, fault injection, a full slot and restart. Chromium tests with mock USB covered both languages, protected-interface failures, cancellation, local files, wrong firmware, a truncated package and a bad final acknowledgement.

The [hosted page](https://pd1000-update.juliendorra.chatgpt.site) accepts local game files. The offline build includes the game and acoustic test. The browser check stops after requesting access to the stock interface. The [comparison of two 211646 units](camera/vision211646/BOOT.md#how-much-of-the-second-camera-is-new) explains why one public set of factory dumps is sufficient. Original backups, audit reports and raw logs stay offline.

## 56 · First permanent installation and the red screen

On 23 December 2026 the owner confirmed first installation on the 856015 camera. Hunt started from flash and displayed a red NO ID MATCH screen. Retrying SHUTTER did not help. We compared the factory startup trace with the same game after a cold reset. The missing step was enabling selector 0 before sensor identification. The previous RAM launcher inherited this state. Restoring the sequence and allowing settling time got a working result on the physical camera. The owner installed Hunt 2 through the existing updater and reported it working.

The [hardware record](camera/vision211646/recovery/PERMANENT.md#cold-start-and-hunt-2) distinguishes the reported hardware test from later emulated builds and describes the proposed upstream regression test. The browser correctly refused the red-screen game as an updater, but the original message gave no way forward. The new bilingual [game chooser](https://pd1000-update.juliendorra.chatgpt.site) reads the running build, shows recovery instructions, offers local .pd2 packages and verifies the receiver again before sending data. The boot sector and recovery image are unchanged.

## Hunt 2 paper clearance on the 211646

The owner reported a complete print stopping short of the tear bar. The original game matched the factory 80-row advance. The motor can finish its programmed steps while the end of the image is still inside the housing. The revised game `b46c9ac5abf5bb69` asks for 120 unheated rows (480 half-steps) after success. This adds about 5 mm at 8 rows/mm. The physical distance to the cutter and possible slip still need a paper test.

On a matched textured scene the 211646 emulator produced identical head data for all 47,104 strobes before and after the change. The new job advanced 856 rows total, read the thermistor 736 times and powered the printer for 13.853 s. Simulated paper loss on feed row 101 shut down the motor. Heat refusal after 180 printed rows advanced zero extra rows. The 16.192 s print, 3 s feed and 18 s supply limits are unchanged. The updated trace check counts phase changes after the last strobe. The separate 48-line survey diagnostic retains factory advance as a reference. Audio V2 has no printing path.

The RC1 emulator committed the application, started the live sensor from flash and returned to updater `51bd03acc6aec954` on a shutter restart. No bootstrap or updater changes are needed.

## Visible shutdown and guided WebUSB updates

Hunt build `942f549afd3755c7` shows a 30-segment gauge while POWER is down. The three-second threshold is unchanged. The final screen asks for release because the POWER key shares a resistor ladder with other keys. Releasing early restores the viewfinder or the pending analysis. This is game UI and does not change recovery, startup or the active print loop.

In the 497 KiB emulator chain, RC1 verified the replacement, the camera produced a first frame and shutter recovery returned to the updater. A 1.75 s hold cancelled and a 3.72 s hold shut down on release. In a separate run, cancelling in analysis and pressing PRINT completed 736 image rows and 120 feed rows with 47,104 pulses. Physical tear clearance still needs a paper check.

The updater separates connection, game selection and on-camera confirmation. A running game is identified before any package is sent. The browser reopens the same selected device and verifies its updater ID again immediately before transfer. The catalogue test covers language changes, browsing offline, an incorrect receiver, a receiver change, three byte-exact packages, bad acknowledgements and a malformed file.

## Cut-off receipt with a blank margin

A photograph from the owner shows the end of another receipt on the left, then a new receipt with text ending partway across the data column and a blank margin on the right. The margin alone cannot establish the motor travel after a particular job. We had treated a short feed as the likely cause without measuring the actual stop reason. There is no evidence yet that 80 blank rows were insufficient.

The pre-gauge 120-row package `b46c9ac5abf5bb69` matched the app bytes in the emulator fixture. On a detailed test scene the last nonzero dot data reached row 733 of 736, with 47,104 strobe pulses and 480 final motor half-steps. This rules out a fixed cutoff at the photograph boundary for that run. It does not measure real paper travel, print-head voltage or the temperature of the owner's camera. The driver only enters the final feed after a successful print. A paper, thermal or time stop before completion skips that feed.

### Optional Hunt print check

Build with `python3 recovery/build.py "$VPC" "$PREFIX" --print-check` from the camera directory. Use the existing application packager with `out/print-check/printer5/build/pd1000.manifest.json`. This is a separate application build. The standard release and updater are unchanged.

The four bars in the unused badge space end at rows 640, 672, 704 and 736. They enter the normal heat preflight. There is no change to the printer loop or its protection limits. After the printer shuts off, the camera shows completed image and feed rows, pulses, times, outcome number and raw thermistor readings (start, minimum, last). BACK returns to the viewfinder. These are software counts, not encoder measurements. A partial print with zero feed points to the reported stop condition. Full counts with a missing bar call for checking the next emerging paper, actual travel and marking. A complete image with a partial feed narrows the issue to the final advance.

Build `566395b75fdf4d08` passed the simulated RC1 replacement, first frame and shutter recovery. In the merged emulator the normal run gave 736/736 rows, 120/120 feed and 47,104 pulses. An injected ADC value of 150 at 24.7 s stopped the run at 691 rows, zero feed, 44,224 pulses. Both reports remained visible until BACK. The injected value is a test input, not a sensor measurement on the owner's device.

### Return to the factory advance and offer an explicit finish action

Build `2ba3b53cad89994a` restores 80 final blank rows (320 motor half-steps). The extra 40 rows did not establish the cause of the owner's clipped strip. The 736 × 384 raster still includes the whole receipt. Before printing, Hunt checks the last five ink dots on the dashed rule at x 727–731, beyond the apparent cut. This guards one known landmark. Neither this test nor the counters can measure the physical result.

Successful jobs return directly to the live view. Faults show the stopped phase, reason, image rows, blank rows and the relevant choices. The curved arrow abandons the job. A fresh PRINT press after at least five seconds can request one bounded attempt. The original paper, thermistor, heat, time, pulse and supply safeguards run again. A timeout halfway through a row, sensor fault or inconsistent count cannot trigger a row continuation. For a known whole-row stop the firmware compacts the remaining 384 lanes in place, checks the remaining heat budget and compares its sum with the original less the issued pulses. Roll loss during the image offers an explicit full reprint. An unfinished feed uses motor-only mode for the remainder. Pending data expires in RAM after 60 seconds at the prompt.

The RC1 simulator verified package replacement, cold boot and shutter recovery. Use `landscape/check_alerts.sh` with a busy scene and an emulated flash fixture for success, thermal, feed and dismissal tests. For the optional transient emulator argument, use a throwaway copy of the Rust lab model with ADC1_AT and PaperSensor::OutAt faults active for two seconds only. No emulator change ships with the game. In that run 690 + 46 image rows produced exactly the same 47,104 masks and paper PNG as the uninterrupted job. A separate 49 + 31 feed produced the same PNG with no extra strobe. Paper loss partway through an image allowed a fresh 736-row reprint. Physical step registration after a pause remains unverified.

### E8 · We cut the image short ourselves

The camera owner reported “Tirage interrompu · Délai impression · ADC 668 E8”. That is a software timeout while image rows remain. ADC 668 is the last line sample, in band 2. Band 8 begins at ADC 404 or lower. A thermal stop during printing has code E9. The old E8 branch combined the image and supply deadlines, so the exact timer on that physical run cannot be recovered from the screen alone.

I first treated the missing end as insufficient paper travel. Adding 40 blank rows changed 80 to 120 and could never fix an abort inside the image loop. The feed runs only on success. A photo of the strip or a complete default-speed emulator print was insufficient to diagnose it. The useful checks were the on-camera outcome, completed rows, and half-row counters. The factory 80-row advance is restored. The proposed emulator paper-outlet branch was withdrawn. The sensor-power work is independent.

The factory gray path counts rows. Our printer5-derived driver inherited elapsed-time guards, and our 22 ms per row estimate made a 16.192 s deadline for the entire 736-row receipt. That estimate was too optimistic. It could abort between halves of a row, leaving no clean place to resume. Build `5c4dc59b06f0afe5` removes the image deadline, the 3 s aggregate feed limit and the 18 s aggregate PB6 limit. A slow print can now keep the supply on longer than 18 s. There is no added sleep. E8 remains reserved to preserve the other diagnostic codes.

Print and feed counts are bounded. The manual watchdog is serviced after each half-row and each blank row. ADC reads have their own 10 ms and iteration bounds. Per-pulse and per-row limits, heat preflight, adaptive reduction, paper checks, thermistor stops and power-down cleanup remain. The feed loop samples the 14-bit timer so diagnostic elapsed time survives counter wraps. The clock does not decide when to stop. The watchdog can catch a stalled CPU, not a slipping roller.

**Regression test.** In an isolated Rust emulator copy, add `if pb6 != 0 && pa9 == 0 && phases != 0 { self.base_ps += 2_000_000_000; }` inside the changed-phase branch of `head_write` in `emu-rs/core/src/lab.rs`. This adds 2 ms of simulated time per active motor transition while the strobe is low. Run a detailed scene with ADC1 fixed at 668 and paper present. The old build `2ba3b53cad89994a` reproduced E8 at 675 complete rows plus one half-row (43,232 pulses), with zero feed. The corrected run must finish 736 image rows, 47,104 pulses and 320 feed half-steps in a single power cycle. Check the head trace with `landscape/check_continuous.py`. This stress fixture proves the failure mechanism. It does not measure physical print speed or establish a manufacturer duty rating.

The final slow run completed the 736 + 80 rows. The trace measured 17.617 s of printing and 19.153 s with the supply on. The logged supply count was 627,598 reference ticks. Normal-speed simulations also verified controller refusal to continue on heat and paper faults. RC1 emulation passed application replacement, first frame and shutter recovery.

**Why removing only the print deadline was insufficient.** For comparison we retained an 18-second PB6 cutoff with 30 ms reserved for shutdown in an unpublished build. The same 2 ms stress fixture printed all 736 rows but stopped at 19 of 80 feed rows after 17.987 seconds powered. The second timeout could therefore produce a genuine paper-clearance symptom. The clock estimates in the printer5 header are software choices, not a manufacturer's rating. We kept the row-count version. The watchdog and local thermal and electrical guards still apply. The test does not establish how long the physical printer can safely operate.

The public WebUSB release is [05cb98e](https://pd1000-update.juliendorra.chatgpt.site/?v=05cb98e). The previous URL without a version initially returned a cached older package. Match build 5c4dc59b06f0afe5 before confirming on the camera.

## Shutdown feedback in WebUSB recovery

The games already showed how long to hold POWER. Their updater runs independently, so the game display code cannot draw on READY. Development updater `4c1b1f5febe0bc6c` draws a 30-segment bar in its existing display buffer. The build ID and the selected package fingerprint stay visible. During transfers, checks and writes the screen asks the owner to keep power on. A held key cannot start a countdown when the receiver changes to RETRY.

[READY during a hold](camera/vision211646/recovery/permanent/figures/power-ready.png) · [After verification at three seconds](camera/vision211646/recovery/permanent/figures/power-verified.png)

The three `test.py --power` cases ran in Jonathan Perret’s emulator with the 856015 model. Releasing early restored the original READY and REPLACE GAME frames byte for byte. An unfinished transfer timed out to RETRY with POWER still held and left flash unchanged. After a cancelled hold on the confirmation screen, a separate SHUTTER gesture installed the test package once. The emulator recorded power-off after verification and release. This is emulator evidence only. The installed RC1 pair and its public game catalogue are unchanged. Updating a game cannot install this feature on RC1.

## DID and the discovery badge

DID means Dimensional ID. The number still identifies one of 237 species. The analysis header, paper output, browser simulator, receipt editor and both sides of the leaflet now use DID. Existing browser discovery keys and species assignments stay unchanged. Long names use a tighter pitch on the analysis screen.

The standard Hunt target has no discovery writer. Commit 4f7365b hid the UNSAVED placeholder for builds without PD_SAVE. The collection experiment checks the original factory prefix and two retention markers before saving. An installed RC1 camera has a different prefix. The browser continues to show NEW or KNOWN for records it can store. The illustrated leaflet shows the first recorded capture. This change enables no new camera storage writes.

Build dd43f8046aefa793 passed the emulated RC1 update, normal boot and SHUTTER recovery checks. Both languages printed 736 rows and fed 80 rows. The LCD test fits all 237 names in both languages alongside the DID and 100%. The editor tests passed for all 16 panels. The PDF is two A4 sides. The downloadable WebUSB catalogue is separate from the public site.

## Persistent discoveries in installed Hunt

The installed camera now has a different storage contract from the original settings experiment. RC1 protects the final 32 KiB during ordinary updates. We allocated two blank, independently erasable 4 KiB sectors at 0x1FA000 and 0x1FB000 for [mirrored DID snapshots](camera/vision211646/recovery/permanent/DISCOVERIES.md). The factory settings and zero-slot photo header remain intact. Discovery occurs at successful analysis, even if the player skips the print. The captured status follows the receipt. Earlier captures cannot be reconstructed.

Hunt build `0b9e308f8e42815c` passed the 497 KiB RC1 chain, simulated WebUSB installation, cold start, SHUTTER recovery and reinstall with the saved banks intact. The browser catalogue passed its transport tests. The emulator recorded DID 195 with NEW and NOUVELLE, then KNOWN and CONNUE after a reboot with no repeat writes. All four print traces completed 736 rows and 80 feed rows. With one bitmap bit damaged, the game recovered from the intact bank and appended a replacement record. A different flash ID yielded UNSAVED without a write. A second synthetic scene produced DID 164 and retained 16 earlier finds across a double rollover.

The host suite checked 237 species and simulated 9,731 interruptions. Physical testing of the discovery writer remains pending. This is a game-only update for the existing 856015 RC1 camera. No loader upgrade is required.

## Analysis screen collection total

Hunt `6431881b5c8b0e86` counts saved DIDs directly from the accepted bitmap. The browser simulator counts its existing local flags. Both show progress between the discovery badge and the print action. The paper layout and NOR format are unchanged. The LCD tests cover both languages through 237/237. The earlier header test sampled a pixel now occupied by the three-letter DID prefix and number. It now checks the gap between the full identifier and the species name.

The emulator showed NEW 1/237, KNOWN 1/237 after reboot, CONNUE 1/237 after upgrading the earlier discovery build, and NOUVELLE 237/237 with a seeded collection. We also reproduced both [READY screens](camera/vision211646/recovery/permanent/README.md#startup-and-webusb). An early SHUTTER tap entered the independent updater. A later hold entered the older USB checksum test inside Hunt. The counter build keeps the existing boot behavior.

## One startup gesture and the Pocket Dimensional 1000 title

The permanent Hunt target no longer installs the RAM rehearsal’s USB TEST screen or its one-second key check. The real receiver and identifier remain in the application for compatibility with the deployed RC1 selector and WebUSB updater. The independent recovery program and its early SHUTTER route are untouched. The RAM rehearsal is still available separately.

The staged display driver now enables the backlight when the first DMA frame finishes, including a startup error frame. Hunt renders its 320 × 240 title using the same display buffer as the viewfinder. Starting sensor setup immediately after queuing the title delayed the transfer until the sensor was ready. Waiting for the display to finish first made the title visible during sensor setup.

In the 856015 emulator, build `769cbc05bfe8e234` lit the title at 3.32 s and received its first camera frame at 4.67 s. The previous build received its first frame at 5.60 s in the same scene. A 0.8 s SHUTTER tap reached the updater. A 3.2 s press held for 550 ms continued to the viewfinder. The simulated RC1 upgrade retained DID 195 with CONNUE 1/237. The rollover and repeat checks passed. Physical display timing remains unverified.

## The printed identity on the LCD

The star and speed stripes gave the first splash an unrelated identity. Hunt now reuses the four rings of Interplanar Optical Works and the leaflet’s survey landscape, with the carton’s cream background, navy lettering and italic red 1000. The [art compiler](web/kit/splash.cjs) reads the leaflet vectors and produces 11,982 bytes of runs and a 32-byte palette. The generated header reproduced byte for byte.

In the 856015 emulator, build `56266ed9e7eb15e7` displayed its title at 3.31 s and received the first sensor frame at 4.63 s. The late SHUTTER press continued to live view. Early SHUTTER still opened RC1. The simulated upgrade preserved the saved DID 195 and its repeat capture performed no flash write. The offline WebUSB catalogue passed the bilingual transfer checks. Physical display appearance remains to be checked.

## Viewfinder palette at startup

Kept the leaflet illustration and carton lettering. The 320 × 240 title now uses the viewfinder inks and draws its reticle over the tree. Verified the title, normal startup and early SHUTTER route in the emulator.

## Return directly to the installed updater

Public WebUSB version 9 ships Hunt f3bc714e5d082f2e. The old USB TEST page discarded every byte after calculating a checksum. The useful operation is to leave the game and start the independent updater that RC1 has already loaded. Added the fixed command and the bilingual Change game path, retaining the early SHUTTER route for older or broken games. See [the startup notes](camera/vision211646/recovery/permanent/README.md#startup-and-webusb).

The SDK endpoint model reached RC1 READY without changing any flash byte. It refused a wrong game ID and a damaged RAM copy. A failed reply left Hunt running. A second bench run requested the switch during a capture and received a refusal, then completed the discovery. A full warm handoff followed by a confirmed replacement produced COMMIT VERIFIED. Compared the installed bytes with the replacement package and checked the recovery and settings ranges. The cold capture, discovery bank rollover and repeated DID tests passed. Browser framing was tested with mock WebUSB. Real USB detach and re-enumeration still need a camera trial.

## Hardware checkpoint before automatic USB reconnection

The camera owner reports that the new build and upload worked on hardware. This records the version 9 workflow, with manual reconnection. No automatic reconnect had been implemented at the time of this report. Release references are Hunt f3bc714e5d082f2e (8d3dbed), RC1 51bd03acc6aec954 and public Site 78974a3. The report did not identify which package was installed or separately test each title.

Why the extra click existed — the game detaches from USB as it hands over to RC1. The page discarded the old handle and always opened a new browser chooser on a user gesture. The TinyUSB device descriptors in the game and RC1 binaries are identical at the device level, including VID 1908, PID 3319 and iSerialNumber 0. The product string changes to JT5295 SDK Debug. The browser may drop permission on disconnect because there is no serial. Matching the VID and PID alone cannot identify a camera or prove the updater is running.

The next experiment is to check already authorized devices after a confirmed handoff, recheck RC1 identity and leave the manual chooser available when the browser requires consent. The firmware and the physical installation confirmation should stay unchanged.

## Automatic WebUSB reconnection after Change game

Added an eight-second watch for a newly authorized RC1 handle after a valid switch acknowledgement. The page uses USB connection events plus bounded polling, asks for INFO only and keeps the manual chooser available. Browsing or starting manual selection cancels a pending search. This release changes the browser page alone.

The mock WebUSB suite covered a fresh updater handle, permission loss, ambiguous devices, wrong build, cancelled lookup and a race with manual selection. It also checked that no game bytes were sent on reconnect. Automatic permission retention across a physical detach remains unverified. A future hardware revision could expose the same stable per-camera USB serial in both modes. This would require changing the installed updater as well as the game.

## WebUSB update boundaries

Consolidated the four boot stages, complete NOR layout, update scope, interruption behavior and proposed recovery maintenance path in [the RC1 guide](camera/vision211646/recovery/permanent/README.md#what-webusb-replaces). Checked the ranges against the layout constants and the erase and program guards. Corrected earlier RAM-only descriptions to reflect the owner's successful installation. Stage 3 maintenance remains a proposal.

## 211646 · Follow-up on the first RC1 installation

Recorded [Jonathan Perret’s reply](https://github.com/juliendorra/pocket-dimensional-1000/issues/1#issuecomment-8038672273) and its [implications for first installation, updates and recovery](camera/vision211646/recovery/PERMANENT.md#follow-up-from-jonathan-perret). Checked the updater’s erase-before-write path and reran the discovery journal host tests. All 9,731 simulated interruption points passed. No firmware or hardware changes. The next open question is whether a real 211646 selects a raw SD boot image at reset.

## Mac first installation · return to Terminal

On the original USB storage screen the owner reported a failure after administrator approval with Mac 1.4. Version 1.5 narrowed it to CLAIM with “Other error”. Two sites logged CLAIM, so the exact libusb call and cause remain unknown. No successful RAM handoff was reported. The app used AppleScript authorization, a bundled interpreter and library, and temporary edits to the USB helper. Even its Terminal fallback inherited those edits.

Retired the native launcher from the download. [Install.command](camera/vision211646/recovery/mac/README.md) restores the original isolated Python launch under sudo and prefers the original Python and Homebrew libusb paths. The original host transfer code, RAM image and ROM reference are checked against the working archive. A separate fallback changes only the library lookup for Macs without Homebrew libusb. The host still checks the camera identity again after authentication and only unmounts a matched camera disk. No retries after transfer failure. These changes do not affect the resident updater or games.

Offline and simulated checks cannot reproduce Mac USB ownership. Validate first with BACK at STOCK OK on an unmodified 211646 with 856015 NOR.

## Maintenance after RC1

Reviewed [replacement options across the boot chain](camera/vision211646/recovery/permanent/REPLACEMENT.md). The RC1 fixture confirms that the selector and USB receiver share the sector at 0x17000. Startup SHUTTER enters the same game-only receiver. Future recovery releases need a separate maintenance route and a fallback that survives a failed trial. The earliest writable boot code still needs independent restoration. This review changed no firmware.

## Shared camera library · Hunt · 1256541336351634

Pinned printer-cam-lib at e409781. The library owns the 1.5-second shutdown gauge, display, sensor startup, printing, error prompts, USB handoff and packaging. RC1 installation preserved every byte outside the application slot in the emulator. Cold boot, an early release, a completed shutdown, warm return to the updater, failed transmission, damaged updater and stale build checks passed.

The 736-row receipt and 80-row advance matched the previous emulator paper PNG byte for byte. The existing two-sector discovery format is unchanged. The host interruption suite passed for the 237 DIDs. Cold capture, rollover and repeat capture without writing passed with emulated flash ID 856015. The WebUSB catalogue still identifies previous versions. The independent RC1, first installer and historical probe inputs stay separate from the shared game build.

A generated descriptor initially contained a literal product placeholder. The release step now verifies the USB name in the compiled application. These tests used Jonathan Perret’s emulator and instrumented benches. A physical camera has yet to confirm this build.

## RC1 game 4735e2c48070cb37 · Per-pixel LCD colour

Pinned [printer-cam-lib 1f10e1b](https://github.com/juliendorra/printer-cam-lib/commit/1f10e1b8e79d091f17bba959cb50d121e5cf4a2a) for [issue 1](https://github.com/juliendorra/printer-cam-lib/issues/1). Indexed overlay 0 keeps the colour of individual pixels even at odd coordinates. Frames exceeding 255 distinct colours fall back to NV21.

The installed sensor build exceeded runtime RAM by eight bytes. The two profile arrays now use the scene scratch bank. Each profile is overwritten before use. The heap and discovery banks are unchanged.

Verified the RC1 game installation in the update bench. Jonathan Perret’s vpcemu d91a62b3 with cache simulation and flash ID 856015 booted the installed game, displayed the first sensor frame, cancelled a short POWER hold and powered off on a longer hold. Physical LCD confirmation is pending. The loader is unchanged.
