# Does the same being return?

The original experiments below compare two memory-based engines. The local matcher is now available in the simulator at `?engine=landmarks`. See [single-image generation](#single-image-generation) for the new default. The experiment swaps only the capture-time matcher, using the same C implementation in WebAssembly and OpenRISC. The stored identity controls family, geometry and band. The point of attachment follows a newly detected contour and the strands respond to the current scene. A session still remembers twelve places. Forgetting the session also loses identity.

## Try it

Run `ZIG=/path/to/zig python3 lab/recognition/build.py` from the repository root with Zig 0.14.1 and lab photo 2 available. Open the resulting `PD1000-Recognition.html` in the parent directory. It contains both matchers and a [CC0 backyard photograph](https://commons.wikimedia.org/wiki/File:Beautiful_Trees_In_A_Backyard.jpg) by Chase Bohannon. Choose a movement or select two local photos. The second image can be a new view or a different location. Nothing is uploaded. The lab works in English and French.

The reference print is identical for both engines. Each change resets the comparison to that original reference. A green result means the engine reused the identity, even when the frequency of a new scan would change the creature. The lab fixes the band to 2, uses the central aim and bypasses the shutter threshold. It still needs a strong edge near the center. The images show the developed luminance before the printer simulates dot density. Extreme slider combinations extend border pixels when the source runs out.

For a field check, take a second picture after one step forward, a small sideways pan, or a tilt. Keep a distinctive edge in view. Include a second room with similar furniture as a negative control. Watch where the creature attaches. Two places that happen to yield the same one of six forms can have different identities.

## Method

1. Reduce the original luminance to an 80 × 60 working image. Smooth along both axes. Choose up to 48 strong points across an 8 × 6 grid and skip nearly duplicate patterns.
2. Describe each point with 64 binary comparisons of local brightness, inspired by [BRIEF](https://www.epfl.ch/labs/cvlab/research/descriptors-and-keypoints/research-detect-brief/). Also store a second code steered by the direction of local brightness change. Discard the working image after capture. The cache holds coordinates, two codes, the original anchor, band, identity seed and recency per place.
3. Search the new view at three patch sizes and compare codes by Hamming distance. Use pairs of well-separated correspondences to propose a translation, scale and rotation. Require at least six supporting points across multiple parts of the image. No floating point or random sampling is needed on the camera.
4. Predict the positions of all visible reference patches. Recheck their codes with the pattern rotated and scaled by the estimated motion. At least seven patches must be testable, half must agree within 13 bits and at least four must agree within eight. This step rejects many convincing partial alignments of unrelated horizons.
5. If the first pass finds no verified pose, repeat with the orientation-normalised codes. Reattach to a live edge near the projected anchor. The aim tolerance is 96 × 80 pixels on either side of the reticle, up from 72 × 64. That wider tolerance contributes to the improvement in pans. A new spot very near an old one may be harder to distinguish.

A single global hash cannot report which way an anchor moved. Even a low distance between two full images would still leave the creature without a position. The chosen motion model is a 2D similarity. Severe perspective change, independently moving objects and different depths can violate it. The generator keeps its original overall orientation. The measured position is the contour attachment, which can differ from the visible center of a large form near the print margin.

## Reproduce

The host tests use Python 3, Pillow, NumPy and a C11 compiler. `python3 lab/build.py` restores missing Commons thumbnails using the credit manifest. The test scripts read those photos locally. Capture output and the original photos are excluded from Git.

```sh
cd lab/recognition
python3 bench.py old --split dev
python3 bench.py local --split dev
python3 bench.py old --split test --out /tmp/old.json
python3 bench.py local --split test --out /tmp/local.json
python3 stress.py
```

The development set uses odd-numbered entries in `lab/credits.json` and the evaluation set uses even-numbered ones. All 100 source photos were used for previous research on this game. The experiments present fresh pairs of views of each image. The test probe supplies distinct keys for reference and query to prevent exact-byte shortcuts. It measures a returned identity only when the matcher reuses the known key. Pairs without an initial anchor in either view are excluded from identity rates. The error in pixels compares the returned contour to the true projected reference contour. Gallery tests restore the same group of up to twelve references before each query. The global comparator uses the median of 63 low-frequency DCT coefficients after dropping the DC term. A return requires at most twelve differing bits. This is one conventional baseline and threshold.

The separate [Oxford VGG affine benchmark](https://www.robots.ox.ac.uk/~vgg/research/affine/) contains real changes of viewpoint, scale and camera roll. To run it, keep the four original tarballs outside the repository. The test checks their digests and reads the images and ground-truth homographies directly from each archive.

```sh
mkdir -p /tmp/vgg
for name in graf wall boat bark
do
  curl -fL "https://www.robots.ox.ac.uk/~vgg/research/affine/det_eval_files/$name.tar.gz" -o "/tmp/vgg/$name.tar.gz"
done
python3 oxford.py /tmp/vgg
```

Each line gives sequence, first frame, next frame, old error, local error and global hash distance. A miss means the identity was lost. All five neighboring pairs in each sequence run in both directions. The orientation fallback was developed after inspecting these sequences, so these results are exploratory.

For the emulator use the pinned checkout and toolchain described in the [Survey build guide](../../camera/vision211646/README.md). Run from this directory. The scripts stage their own ignored build trees and use only the upstream headless emulator. The special fixture manifest places images at the base of emulated DDR and must never be launched on hardware.

```sh
python3 timing.py old --root ../../../vision-survey
python3 timing.py local --root ../../../vision-survey
```

The benchmark uses the camera SDK timer at 32,768 ticks per second. It measures the initial edge search and recognition only, excluding development and printing. The timing program preloads twelve independent places for the last three queries. Its fixture uses the backyard, the combined motion, a 44° roll and a different scene. No physical camera is connected.

## Additional field set

The [new manifest](../places.json) contains 200 more Commons photographs from 130 search areas. Five groups of 40 cover Europe, the Americas, Africa and West Asia, Asia Pacific, and open-air landscapes. Location labels refer to the search area. They do not certify the subject's exact address. Each record links to the original file, contributor and license. These are contributor photographs with an own-work declaration. Professional status was not verified. The images were visually screened before testing.

Of the 70 two-photo groups, 35 were marked for a shared subject or visible scene overlap before measuring results. Some show the same building from markedly different sides or in daylight and darkness. They are challenging retrieval examples. There are no measured correspondences in this set. A reused key can still attach to the wrong window. Adjacent photos with the same area name and no marker are exploratory only.

```sh
# From the repository root
python3 lab/build.py --places
ZIG=/path/to/zig python3 lab/recognition/build.py --places
python3 lab/recognition/field.py
python3 lab/recognition/stereo.py /tmp/trainingQ --fetch
```

The first command produces the separate Filament lab gallery at `lab/places.html`. The second embeds the exact 320 × 240 benchmark luminance planes in `PD1000-Field.html`, one directory above the repository. This avoids a decoder and interpolation difference observed on a repetitive Brooklyn façade. Choose any scene, reverse a marked pair, compare two areas, simulate a move or use a local photo. A ↔ marks the 35 pairs. Resizing, grayscale conversion, cropping and generated filaments are local adaptations. Each image and its adaptations retain the license listed in the manifest.

The final command downloads the [Middlebury training data](https://vision.middlebury.edu/stereo/submit3/) at quarter resolution for local evaluation. Omit `--fetch` for subsequent runs. There are 15 stereo pairs, including exposure and lighting variants of some scenes. The Oxford and Middlebury files are separate research inputs and are not redistributed.

## Results at a9c6f26 and 282bc52

| Test | Current matcher | Local hashes |
|---|---:|---:|
| Synthetic returns on 50 evaluation photos | 227/416 | 413/416 |
| Same identity and attachment within 12 pixels | 196/416 | 406/416 |
| Wrong matches on 188 unrelated gallery queries | 0 | 0 |
| Oxford, adjacent views in both directions | 0/40 | 32/40 |
| Oxford, same identity within 12 pixels | 0/40 | 31/40 |
| Middlebury, both directions | 27/30 | 30/30 |
| Commons, two actual photographs in both directions | 17/70 | 25/70 |
| False matches on first visits to 130 additional areas | 1 | 0 |

All ratios count directed trials. Two directions of one pair are correlated. On the synthetic evaluation 34 of 450 possible trials lacked an anchor. The nine motions are specified in `bench.py`. The global DCT hash retrieved 5/416 at the twelve-bit cutoff and 66/416 at nineteen bits. The smallest measured negative distance in the galleries was twenty. The 210 ordered pairs of distinct synthetic grid patterns yielded zero local matches. The matcher also declined to track five-pixel shifts of purely repetitive grids, where many poses fit. It still relies on distinctive structure.

| Recognition cost in the emulator | Current | Local |
|---|---:|---:|
| Empty memory | 7 ms | 21 ms |
| Combined motion, one place | 89 ms | 62 ms |
| Combined motion, twelve places | 979 ms | 305 ms |
| 44° roll, twelve places | 979 ms | 672 ms |
| No match, twelve places | 977 ms | 695 ms |
| Twelve stored descriptors | 2,544 bytes | 10,656 bytes |

The numbers are individual measurements on the fixed fixture. They are not frame times or physical-device benchmarks. With the new matcher substituted in a separate full Survey build, the main segment occupied 127,424 of 131,072 bytes. The SDK accepted the clock layout. The recognition function's compiler-reported stack frame was 7,012 bytes in the probe, within a separate 16 KiB stack. This does not measure total stack high-water usage. The standalone benchmark is not a printer or sensor validation. The game and hardware builds in the repository continue to use the original matcher.

For browser regression, run `python3 lab/recognition/check-field.py` after building the field page. It uses Python Playwright and Chromium (set `CHROMIUM` to an installed executable if needed). The check covers all marked pairs, the first-view pixel grid, both languages and horizontal overflow at a phone width. Simulated movements use a center crop to leave room for panning. A real pair uses the complete 4:3 view.

## Single-image generation

The simulator loads `zone.wasm` by default. This build excludes both matchers at compile time. It computes a perceptual seed for the current zone, uses it once, then clears the four coordinates. The last family number is exposed for tests. It has no role in the next exposure.

1. Average luminance into 80 × 60 cells. Measure brightness and contrast, the balance between dark and bright areas, vertical light distribution and extreme values. At radii of one, two and four cells, measure edge strength, density, axial and diagonal preferences, and corner response. Weight the area around the reticle more heavily. This reuses the local comparison principle and working resolution of the landmark code.
2. Offline, use odd-numbered photos 1–99 from the initial collection, each with its nine simulated movements. Normalize by scene spread and find directions that maximize between-scene variance relative to regularized within-scene variance. Keep four directions and round to Q12. The shipped constants take 200 bytes. No exemplar, nearest-neighbor table or online update is required.
3. Two coordinates select one of six sectors. The four coordinates also adjust orientation, scale, aspect, shear, bend, flow and family-specific dimensions. Fix the small branching sequence within each family. After the shutter gate opens, band changes cannot reroll the shape. Find fresh edges for the root and individual pins. A sector crossing can still cause an abrupt change, especially close to the center of the projection.

### Reproduce

Use the downloaded lab photos, NumPy, Pillow, a C compiler and Node. Run from the repository root. Recalibration overwrites the checked-in header and requires a rebuild of zone.wasm. The first two commands are optional when testing the published coefficients.

```sh
python3 lab/recognition/zone_calibrate.py
make simulator
node lab/test-zone.cjs
python3 lab/recognition/zone_test.py
# With the Oxford and Middlebury folders described above
python3 lab/recognition/zone_test.py --views /path/to/views
```

The benchmark runs the native C renderer at 320 × 240, with a centered reticle and band 2 forced to isolate shape from shutter eligibility. It clears memory before every exposure, including the historical control. The synthetic rows use even-numbered photos 2–100. Of 450 generated pairs, 34 lacked a usable anchor in one or both views. The 35 Commons pairs are independently photographed views with overlapping content. Each pair counts once. Different locations use all pairs among one photo from each of 130 subjects.

| Pair type | Same family, old cold start | Same family, zone | Path similarity, old → zone |
| --- | ---: | ---: | ---: |
| Nine simulated movements | 78/416 | 323/416 | 0.658 → 0.882 |
| Real overlapping Commons views | 6/35 | 16/35 | 0.656 → 0.793 |
| Oxford adjacent views | 5/20 | 12/20 | 0.631 → 0.834 |
| Middlebury stereo | 2/15 | 13/15 | 0.702 → 0.928 |
| Different Commons subjects | 1418/8385 | 1888/8385 | 0.651 → 0.715 |

Path similarity samples each generated Bézier curve at 16 positions, weights the samples by stroke width and opacity, and compares 25 × 25 density maps by cosine similarity after centering at the body origin. This proxy ignores displacement. It does not measure a viewer's judgment or successful identification. The old baseline here cannot use its cache, so these results cannot be compared directly to warm matcher retrieval rates above.

All six families appeared among the 130 subjects, with counts of 50, 22, 19, 10, 10 and 19. The most common family dominates and unrelated views share a family 22.5% of the time. This is the main diversity cost of the new approach. Real changes in framing can still move a zone across a sector boundary. No place identity is guaranteed.
