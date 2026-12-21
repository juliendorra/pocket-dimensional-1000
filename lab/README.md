# Filament lab

Open the generated preview.html in a browser. The lab runs without a server or camera. It uses the game’s spatial scan, filament renderer and the shared simulated printer in web/thermal.js. The game defaults are Auto, variation 0, 30% Background, and 100% for the four other sliders. Select 4:3 camera for the full phone frame. Change the settings to compare alternatives without changing the shipped camera.

Each category has 25 photographs. The automatic reticle favors a valid reading near the center. Click any frame to move the scan point, use the split view, or step between images. A dash means no valid detection. In this case only the lab attempts a low-band exposure for diagnosis. Save settings exports the five slider values, framing, form and variation overrides, and active custom aim coordinates to JSON. Reset returns to the baseline.

## Explore the forms

Open `#2-forms` for twelve silhouettes on the same backyard photograph. These use the same frame and scan position. Switch between the developed image and simulated thermal prints. Select a thumbnail to lock its form on this shot. The global Form menu clears per-photo form overrides. New variation changes one photograph in the detail view or the current category from the grid. Auto cycles through all twelve forms before repeating a family. A locked form keeps its structure and varies its proportions and curves.

Open `#2-compare` for a 50/50 comparison against the renderer from commit d6707b3, preserved as lab/previous.wasm. Earlier form always uses the earlier defaults and the same output mode as the right side. The two versions use the same photo and aim point. Move the divider to either end to isolate one version.

Background lifts the original tones toward paper white. Intensity changes contrast within the filaments. Displacement alters the surrounding photograph, so setting Intensity to zero leaves the refraction. Curvature controls both the large bends and smaller undulations. Strands controls bundle density. Adjustments to the five sliders apply to every image when the dialog is closed.

Run `node lab/test-fauna.cjs` to compare the shipping and adjustable builds and check variation, contrast and flat-field behavior.

## Rebuild

With Python 3 and the supplied Wasm, run `python3 lab/build.py` from the repository root. This fetches missing files from Wikimedia Commons and embeds the images, the attribution records and the renderer. To rebuild after a C change, run `make -B preview ZIG=/path/to/zig` with Zig 0.14.1. The PD_LAB compile flag makes the knobs adjustable. A camera build uses the fixed defaults in core/hunt.c.

## Sources

Each entry in credits.json is attributed to its own creator. Each thumbnail comes from the linked Wikimedia Commons file marked as the contributor’s own work. The sample was selected visually for everyday, snapshot-like framing. Professional status was not verified. Source and license links appear in the detail view. Image rights remain with their respective authors. Processed previews use the original license for each image, including share-alike terms where applicable. Changes are center cropping, resampling, luminance conversion, simulated thread distortions and thermal dithering. The photos are excluded from Git and the public game.

## Compare prints

Open #60 for a split view or #60-six for a two-strip proof of the same photograph. Replace 60 with any number from 1 through 100. In the split view, choose the left and right renderings separately. The six-print view uses the selected dot algorithm and holds the exposure fixed while changing density. Enlarge reveals the grain. The 16:9 and 9:16 frames crop the source before scanning. The phone game uses the full 4:3 frame.

- Camera profile approximates the related Silvergear SDK’s 48-weight diffusion kernel. The camera model, tone response and optical dot spread have not been calibrated on this exact printer.
- Adaptive uses serpentine Floyd–Steinberg with threshold variation from high-pass noise, reduced near edges and extreme tones. This breaks up chains of dots in smooth regions.
- Grayscale simulates 32 heater planes and does not apply binary dithering. High, medium and low density are illustrative optical strengths.
- Previous print reproduces the original browser treatment. All printer modes apply the selected filament exposure before printing.

Run `node lab/test-thermal.cjs` to check layout, deterministic rendering, density order and 8 × 8 dot coverage on nine flat fields. This measures a single property of the simulated raster. It cannot rank all possible photos or predict the response of physical paper.

**Same spot** or `#2-spot` runs the live matcher on six reframings of one image. The matcher receives pixels, never the filename or camera transform. “Match” means it reused an identity. A repeated form number alone is insufficient. New variation rerolls the group. The test starts with empty memory on every redraw.

## More places and real return visits

The original 100 photos retain their numbers. Run `python3 lab/build.py --places` for a second gallery of 200 snapshots from 130 areas in `lab/places.html`. Its five filters each cover 40 frames. [Recognition lab](recognition/README.md) compares the original and experimental matchers, including 35 marked pairs of real views. Both galleries have individual source and license links. The new metadata lives in [places.json](places.json). JPEGs and generated pages remain local.
