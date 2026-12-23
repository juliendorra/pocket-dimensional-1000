# Pocket Dimensional 1000 · folded instructions

Open index.html in a desktop browser. Edit the text directly, select a drawing or replace it with a local image, then check the fit indicator. Use **Save editable HTML** to retain the edited design, including images. JSON exports contain both languages and any imported images. Browser storage may be unavailable for local files. A saved HTML file starts with its embedded snapshot, so save another copy after editing.

Print A4 landscape at actual size, duplex on the short edge with no headers, footers or extra margins. Fold the bottom row behind the top one, then accordion-fold the four columns. The result is 74.25 × 105 mm. Either language can face out. The fine on-screen rules become short edge marks in print.

The leaflet describes the fictional consumer product. The experimental camera firmware still asks for print confirmation. None of these assets change the hardware.

The companion A3 carton has two pages. Print one side only, page 1 in English or 2 in French. Check the 50 mm scale on a plain-paper prototype before choosing stock. The nominal carton is 130 × 130 × 55 mm. Confirm fit, tolerances and flap clearances before production. The four advertisements pair home and outdoor scenes in each language.

## Development

The single HTML file contains the editor and original SVG diagrams. The carton and ads use the same illustrations through ../kit/artwork.cjs. Run the following with Node, Playwright and its Chromium installation, or set CHROMIUM to the system browser executable.

```sh
node web/manual/check.cjs
node web/kit/print.cjs
```

The build uses the checked-in defaults. For a personally edited leaflet, print from the editor directly.
