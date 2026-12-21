# Pocket Dimensional 1000 · Field camera

This private research camera is separate from the public simulator. The phone must open the private Site as a top-level HTTPS page. It needs a live camera and an internet connection to save. Sign in with the account that owns the Site.

1. Choose **Start camera** and, if desired, **Enable GPS**. Wait for the accuracy estimate. Move the phone to aim. The reticle stays at the center, including when zoomed. The normal detection threshold controls the shutter.
2. Take a picture. Review the color frame and the two prints. Tap any image to enlarge it. **Save for analysis** sends the record to the authenticated private Site. Discarding restores the landmark engine's pre-shot memory.
3. The first saved photo is the reference. Pan a little, tilt, walk closer and back up. Save a few more shots. Try another location with similar visual texture. Check the suggested label on each shot. A confirmed different location becomes the next reference. A same or unsure label keeps the reference.
4. **New series** clears the active reference and matcher. In the archive, open a previous image and choose **Reference** to compare with it after a restart. This also starts a fresh matcher. A saved reference is a visual and geographic comparison target. It is never injected into the engine's memory. A landmark match can refer to any prior shot in the current series.
5. Ask Codex to analyze saved field captures using the connected private Site tools. Saving does not message a chat or start a background analysis job. The archive offers individual downloads and deletion. Deleting a reference leaves the original labels and measured distances in its surviving comparisons. Exclude those orphan pairs if the reference is needed.

## Protocol

Both modules process identical unmodified Y8 pixels at 640 × 480 with the same aim and band. A uses the four-coordinate zone generator. B uses the 12-place landmark memory. Neither gets location, labels or time. The blue viewfinder uses the 320 × 240 game path and the two previews use the same thermal simulation. A zero family means no print anchor. Compare families only when both sides have one. The landmark match flag alone does not establish a correct return.

The default location rules are deliberately conservative heuristics. The device clock sets the exposure time. Discard fixes older than 15 seconds. Use great-circle distance d and the sum e of the two reported horizontal accuracy radii. If d − e ≥ 75 m suggest different. If e ≤ 40 m and d + e ≤ 50 m suggest same. Classify that as a continuous visit up to ten minutes apart and a return visit later. Everything else, including missing GPS, is unsure. Neither elapsed time nor GPS alone can resolve rooms, floors, foregrounds or direction of view. The user can override the suggestion. Store the suggestion, override, final label and time difference separately. Treat an untouched suggestion as provisional evidence. Report unknowns and separate manually reviewed examples in future evaluations.

## Data

Every confirmed record includes a UUID, timestamp, series and sequence, optional coordinates with accuracy and fix age, reference ID, suggested and selected labels, measured distance, time interval, aim, zoom, gate score, band, renderer revision and results. Its private object contains canvas-encoded JPEGs of the source and both prints plus base64-encoded lossless Y8. The archive persists until deleted. No location trail, audio or continuous video is sent. Avoid recording identifiable people without permission. Exported JSON contains sensitive data. Keep it outside Git.

The worker expects a private Site with authenticated user headers, a D1 binding named `DB`, an R2 binding named `BUCKET`, and the `mcp` capability. The read-only tools `list_field_captures` and `view_field_capture` exclude precise coordinates. The latter returns the source, A and B in that order, or the exact grayscale plane in mode `y8`. Retrieval is scoped to the signed-in user.

## Reproduce

From the repository root with Node 24, no third-party packages are needed.

```sh
node field/build.mjs
node field/test.mjs
node field/replay.mjs /private/folder/PD1000-*.json
```

The test uses the compiled page, a simulated media stream, mock JPEG encoding, the actual WebAssembly modules and thermal rasterizer, the SQL migration on in-memory SQLite and a mock object store. The replay script checks family, link count and matched flag on downloaded files. Include all shots of a series for B. Missing earlier shots produce a null B comparison. The script runs entirely locally. Its output omits images and GPS.

### If saving fails

Keep the review open. Retry the same shot after reconnecting, or download the draft JSON before leaving. The draft includes the photo, prints and any GPS fix and stays on your device unless you share it. The archive accepts up to 6 MiB per complete upload. Closing the page loses unsaved in-memory captures.
