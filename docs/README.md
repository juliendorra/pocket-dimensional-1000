# Pocket Dimensional 1000 · Documentation

Start with the [development log](../DEVLOG.md) for the history of the project. Build IDs and test results there belong to particular versions. The camera port supports temporary RAM launches and permanent RC1 installations. See [which firmware stage WebUSB updates](../camera/vision211646/recovery/permanent/README.md#what-webusb-replaces).

## Camera and firmware

- [Boot and USB observations](../camera/vision211646/BOOT.md) covers the two flash variants, normal card-free startup and what we measured on a Mac.
- [Factory flash map and initial load options](../camera/vision211646/FLASH.md) explains the 497 KiB copy, the remaining resources and the consequences of changing the copy length.
- [Camera experiments](../camera/vision211646/README.md), [landscape game](../camera/vision211646/landscape/README.md) and [Rust port](../camera/vision211646/rust/README.md) describe different stages of development.
- [Backup audit](../camera/vision211646/audit/README.md), [settings research](../camera/vision211646/landscape/SETTINGS.md) and [recovery observations](../camera/vision211646/landscape/RECOVERY.md) record earlier hardware work. The write trial remains suspended.

## Game, experiments and print

- [Photo lab](../lab/README.md) and [scene recognition](../lab/recognition/README.md)
- [Field camera](../field/README.md) and [acoustic experiments](../lab/acoustic/README.md)
- [Receipt editor](../lab/receipt/README.md), [illustrated atlas](../art/catalogue/Atlas-237.pdf) and [silhouettes](../art/catalogue/Silhouettes-237.pdf)
- [Leaflet editor](../web/manual/README.md), [A4 leaflet](../web/kit/manual.pdf), [carton](../web/kit/carton-A3.pdf) and [advertisements](../web/kit/ads.pdf)

See [branch history and retired approaches](HISTORY.md) for the decisions behind earlier versions.

## Recovery and software updates · experimental

- [First installation, build instructions and tests](../camera/vision211646/recovery/permanent/README.md) · [illustrated four-page PDF](../camera/vision211646/recovery/permanent/RC1.pdf)
- [Engineering review](../camera/vision211646/recovery/PERMANENT.md) · [load-size experiments](../camera/vision211646/recovery/cold/EXTENDED.md) · [resource directory](../camera/vision211646/recovery/permanent/STOCK.md)
- [WebUSB application updater](https://pd1000-update.juliendorra.chatgpt.site) · [USB mode check](../camera/vision211646/BOOT.md#can-webusb-start-the-first-installer)
- [Earlier RAM trials](../camera/vision211646/recovery/README.md) · [RAM launcher](../camera/vision211646/recovery/dock/README.md) · [audio test application](../camera/vision211646/audio48/README.md)

Permanent installation remains unverified on hardware. Interrupted installation can disable the device. Read the hardware limitations before considering a write.
