# WebUSB RAM launcher · 211646

[Permanent installation plan](../PERMANENT.md)

Serve out/dock/site on localhost. The existing public page targets an earlier kit. Launch the separate WebUSB RAM kit via Launch.command from factory USB storage. Keep the compatible backed-up card inserted, volumes unmounted, and the USB cable attached. Wait for READY and build 98dbf0ba574e6716. Open the selector in desktop Chrome or Edge, upload and check HASH OK and the app title. Press and release SHUTTER. After the new app is idle, verify its USB identity. A power cycle returns to stock. Each new selection requires a new RAM launch. Do not mix this kit with Stage.command.

The page accepts the dedicated launcher over the SDK vendor interface. It checks each bundled file and sends the existing bounded APXD operation 16 protocol. The new launcher retains the package in the codec bank, verifies the full byte stream against a compiled table of allowed SHA-256 digests and rejects further transfers after success. All executable sizes and addresses come from the compiled release table and handoff code. The receiver never dispatches a host-supplied entry point. The shutter is mandatory, including after USB disconnect. No automatic print or sound. The game itself can operate the printer. For the acoustic test use low volume, no headphones, away from ears and pets.

The first two segments move into SDK scratch below 0x0207e000. The SDK trampoline clears all unused areas and loads the two other segments after USB detach and clock restoration. The page's final check requests fresh SDK INFO from the launched application. It verifies the returned board and build ID. It cannot certify persistence. The launcher contains no flash writer, generic debug memory access, card commands or self-update. The allowlist is fixed to these releases. Future apps require a reviewed new launcher until an authenticated recovery path is available.

## Build and checks

Use the pinned VPC checkout and toolchain described in the parent folder. Build the two pinned releases first. Commands run from camera/vision211646.

```sh
python3 recovery/build.py "$VPC" "$PREFIX" --dock
ZIG="$ZIG" python3 recovery/dock/web.py "$VPC"
node recovery/dock/test.cjs
python3 recovery/dock/package.py "$TEMPLATE" "$VPC" /tmp/PD1000-WebUSB-RAM-Mac.zip
```

Only publish out/dock/site. The launcher and private camera records stay outside the Site. For a fresh emulator harness use `python3 recovery/dock/replay.py "$PREFIX"` once in a clean workspace. It copies into out/dock-emulator, inserts sample packets at the parsed protocol boundary and builds **test-only** manifests under printer5/build. Use the upstream emulator with sensors enabled, the matching hunt.json or audio.json manifest, no BootROM, the public stock flash fixture and a shutter press at 6 seconds for 0.21 s. Check the screen before the press at 5.7 s and after launch at 10 s. Never package the injected harness. Its own ID differs from the release. Test the rebuilt launcher with its matching local selector before distribution.
