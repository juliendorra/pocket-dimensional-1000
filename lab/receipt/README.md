# Receipt studio

Run `node lab/receipt/build.cjs` from the repository root. Open `PD1000-Receipt-Studio.html` in the parent directory. Everything runs offline. Select any of six credited photographs and 237 entries. The side-by-side previews hold the scene and species fixed. The 12 pure filament species retain their original rendering across all five panels. Filament relief is the current default. The editor uses example readings. The game uses live ones.

Drag a field to move it and use its corner handles to resize. Select hidden fields through the inspector. Use the arrow keys to nudge, Shift for ten dots. Click a proof to see it on paper. Export JSON or copy the layout into chat. Only the layout travels with the JSON. PNG is a visual reference. The source credit below the proofs links to the photograph and its licence. Retain the credit and applicable share-alike licence when sharing adapted sample photos.

Select the first item, then Shift-click or Ctrl/⌘-click others to add or remove them. On a touch screen, select the first item and turn on Multi-select (Sélection multiple) before tapping the others. Titles, Readings and Column select common groups. Drag, nudge, resize, align or distribute the group vertically. Undo reverses the whole gesture. Escape or Isolate keeps just the active field. Selection is temporary and the JSON still describes individual fields.

The current 736 × 384 design retains the 560 × 384 crop. A separate 21-dot strip shows the X and Y profiles measured on the original scene. The DID (Dimensional ID) uses the same catalogue number in both languages. The studio shows the first-discovery badge as a sample. The simulator uses browser storage. The standard camera game leaves the badge empty. Shortening this design to 720, 672 or 512 reduces photo width by the same number of dots. For a full 4:3 image choose Fit photo. Importing an old v1 layout preserves its geometry and adds the two new fields hidden. Reset loads the v2 design. Other lengths through 1024 are browser experiments. No WebUSB, hardware access or installer is present in the editor.

## Returning a design

Run `node lab/receipt/build.cjs /path/to/PD1000-receipt.json` to validate the returned file and generate the C layout, game script and studio. Keep the approved JSON in default.json to make it the next default. Rebuild the RAM game separately. A conflicting text layout or unsupported hardware length fails before writing. Fields can overlap the photo deliberately. Rotations use clockwise quarter-turns, alignments use 0/1/2 for left, centre and right. Scale is a maximum, with fitting for long translations and a second line for two-word names. The status field is blank in this RAM firmware because discoveries lack persistent storage.

The C rasterizer in core/slip.h is shared with the camera. Recompile its WebAssembly adapter with `ZIG=/path/to/zig sh lab/receipt/compile.sh`. Update the atlas and game with `make web/atlas/proof.wasm web/zone.wasm` when the creature engine changes, then regenerate the studio. Run `node lab/receipt/test.cjs` for the default design and `node lab/test-catalogue.cjs` for species checks. Optical density on actual thermal paper may differ from the 32-pass simulation.

## Phone proof page

Run `python3 lab/receipt/phone.py OUTPUT SHOTS RECEIPT_PREFIX GAME_HTML STUDIO_HTML PDF` with a separate preview directory. SHOTS contains fr.png and en.png at panel resolution. RECEIPT_PREFIX identifies the two horizontal emulator strips ending in -fr.png and -en.png. Supply both standalone builds and the bilingual receipt PDF. Serve only OUTPUT. The page shows the captured emulator print above the interactive proofs. The proofs use the actual image profiles and example readings. They never update the discovery list.
