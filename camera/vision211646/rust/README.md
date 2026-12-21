# Vision 211646 RAM port

Source changes for Jonathan Perret’s [sd-launcher snapshot](https://github.com/jonathanperret/vision-print-cam/tree/9dde1701fa7e144fde5254ec4388d080da4fa6c8). In a clean checkout of that revision, apply the numbered patches in order with `git apply` from the repository root. Build with the upstream Rust and AppoTech toolchains using `make -C rust-sdk/pd1000`. The binaries committed upstream predate these patches. Rebuild before testing.

The processing banner uses the existing maintenance hook during matching and every eight rows of rendering. The display is refreshed at most four times a second and the regular hook is restored after both the primary and fallback render. The hook remains on the main loop. No additional timer interrupt or allocation is required.
