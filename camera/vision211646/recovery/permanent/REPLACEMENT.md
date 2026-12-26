# Replacing the 211646 firmware over its lifetime

Design proposal for the 856015 camera. RC1 remains the installed release. The following maintenance paths have not been implemented or tested on hardware.

## Who can replace what?

| Component | Owner of replacement | Recovery if the new version fails |
| --- | --- | --- |
| 1 · BootROM | Fixed in silicon. Only changing hardware can replace it. | A known-good external boot source would still depend on this ROM. |
| 2 · SPI header and factory bootstrap | Separate service operation with a device-specific backup and independently tested restore path. | External flash restoration or a proven ROM boot source independent of the damaged bytes. |
| 3 · First selector instructions | Same service class as stage 2. Keep the code that must run before selectable copies as small as possible. | Neither BACK nor SHUTTER is independent of this code on RC1. |
| 3 · Recovery policy and WebUSB updater | A dedicated maintenance package, selected separately and physically confirmed. Write an inactive copy while retaining the last working copy. | The selector must be able to force the previous copy even if the new one crashes before USB starts. |
| 4 · Application | Ordinary WebUSB game package. Keep the same single-game model. | SHUTTER at startup enters recovery. Reinstall after an interrupted or unusable game. |
| Persistent data | Versioned migration owned by the application that understands the records. | Preserve the previous readable bank until conversion and readback succeed. Never treat a game swap as a reset. |

The browser and the Mac first-install tool are separately versioned clients. A game should request a return to the resident updater through a versioned interface. It should not carry a second writer or hard-code one recovery build forever. Retain an offline, version-matched client for rescue.

## What RC1 actually guarantees

The [selector](../cold/cold.c) compares the resident receiver with its compiled digest. [Game handoff](switch.c) also pins RC1's exact code, data lengths and digest. Startup SHUTTER runs that same receiver. BACK calls the ROM loader through the working selector. The [writer](update.h) only accepts a game and checks its destination. This is a restriction in the updater, not hardware isolation. A running game can access SPI directly.

The RC1 simulator fixture places 20,224 selector bytes at 0x12618 through 0x17517 and 57,548 receiver bytes at 0x17800 through 0x258CB. Both touch the erase sector starting at 0x17000. Rewriting the receiver in place can invalidate the selector as well. A new receiver would also break old games' direct USB handoff until compatibility is addressed. The old 497 KiB initial copy does not make these components independently replaceable.

## Transition and future releases

1. **RC1 to a new layout.** A maintenance application could enter RAM via the game slot. It would displace the current game. This only solves delivery. Before any activation, identify the installed layout, check power, verify a current per-device backup including discoveries, and demonstrate independent restoration on a spare unit. A stock backup alone predates discoveries. Keep the factory installer out of this path. A first change to the early selector is still vulnerable to interruption.
2. **Future recovery updates.** Give the selector and both recovery copies disjoint erase sectors. Each copy needs its own version, board and layout compatibility, validated lengths and authenticated image. Stage and read back the inactive copy, record a trial in a separate journal, and persist the attempt before jumping. Retain the previous copy until a live WebUSB handshake confirms the trial. A failed trial must return to the known-good copy on next boot. Provide a physical fallback even after confirmation. Exercise resets at every erase, program and journal transition. Keep the selector itself service-replaceable.
3. **Ordinary games.** Restrict automatic installation to explicitly selected, authenticated packages. Verify flash and commit the descriptor last. Only then acknowledge and request a graceful reboot. Report success to the browser after the selected game answers with the expected build. On disconnect leave the outcome unconfirmed. Never infer successful boot from the transfer percentage or automatically repeat an erase.
4. **Compatibility.** Keep RC1 physical authorization and manual restart for legacy receivers. Advertise supported operations and layout versions explicitly. Test old and new games against each recovery version, including a rejected handoff and a manual cold start. Keep one updater implementation, with redundant stored copies only for recovery.

Before freezing a layout, budget both flash and RAM. Two copies of the RC1 receiver alone need at least 30 separate 4 KiB sectors when aligned, excluding the selector and any extra metadata. The existing game and recovery boundaries cannot simply be reused for a larger stage 3. Check application capacity, the factory DDR copy, selector scratch space and [save addresses](DISCOVERIES.md) together. No new offsets are assigned here.

See the [hardware evidence](../PERMANENT.md#hardware-results-on-the-856015) and [current update procedure](README.md).
