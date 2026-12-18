# RAY32 v0.1 — reference qualification

Tested ROM: `dist/CRIPTA_2600_16K.bin`

SHA-256: `e1c6654893a893f2476bedf04800d63bb3dc6e5e781073d9874ca94451678939`

## Build and compatibility

- Real batari Basic 1.9-PXE-beta-45 frontend + DASM 2.20.15 (WASM executables).
- 16,384 bytes, F6 read/write bank-select hotspots, no cartridge RAM.
- Four banks; occupied bytes prior to trampoline area: 3858, 3858, 3328, 3328.
- An external project directory was built by the same profile; changing a BASIC healing constant produced a different ROM.
- A preexisting ordinary 4 KiB bB project was rebuilt with the normal bB compilation pipeline after the RAY32 build. Its ROM was byte-for-byte unchanged.
- No files in the stock toolchain were modified.

## Fork Edition visual parity

The initial emulated frame at frame 100 was compared against the original assembly Fork Edition build. Entire 160×262 PPM frame was identical, including blanked scanlines and HUD.

SHA-256 of both PPM captures: `216a0c543138cc95d600dba5931fba2d8af05f46133d3b4fbbc98fb5b8cf3873`

DDA tables, three maps, radar tables and sprite data are unchanged from the reference. The bB rewrite alters the machine code and scheduling, so the binary and exact gameplay event timings are not identical.

## Emulated execution (Javatari)

| Check | Result |
|---|---|
| Joystick-only campaign walkthrough | 3 stages, final boss, victory |
| Medkit | Collected; HP restored with cap of 100 |
| Player death and RESET | PASS |
| 300 deterministic random input sequences with per-frame wall cache assertions | PASS |
| Steady scanlines — campaign | 4,724 frames, all 262 scanlines |
| Steady scanlines — stress/death/reset | 7,164 frames, all 262 scanlines |
| Idle sweep cadence | 14.8 updates/s |
| Turn right | 15.0 updates/s |
| Turn left | 14.3 updates/s |
| Forward benchmark under reference path/input | 11.8 updates/s |

The benchmark measures game/ray updates, not the NTSC video refresh rate. Movement cost varies with the geometry and input.

Run tests with Node.js and the Javatari JS source modules in `JAVATARI_DIR` (Util, ConsoleControls, M6502, Pia, Ram, TiaPalettes, TiaAudioChannel, AudioSignal, TiaAudio, VideoSignal, VideoStandard, Tia, Bus and Cartridge).

```sh
bash build.sh
JAVATARI_DIR=/path/to/javatari/modules node tests/selftest.cjs
JAVATARI_DIR=/path/to/javatari/modules node tests/playtest.cjs
JAVATARI_DIR=/path/to/javatari/modules node tests/bench.cjs
```

Hardware and Stella validation are pending. RAY32 is a dedicated opt-in kernel, not a universal replacement for all bB kernels.

## Native include / Atari Dev Studio integration

RAY32's reference BASIC file now starts with `includesfile ray32.inc`. The manifest supplies the native header, generated `bB.asm` and native footer using bB's **unmodified standard postprocessor**. No custom assembly rewrite is applied. The game calls kernel services using normal BASIC `gosub` and yields using `goto R32Yield`.

The standard command pipeline (preprocess, 2600basic, postprocess, DASM with the normal options, and bbfilter) produced exactly the checked-in reference ROM and its SHA-256 listed above. The four compiler executables and bbfilter used for this test were verified byte-identical by Git blob SHA to the binaries bundled in the Atari Dev Studio upstream repository:
- preprocess: e19e4af69e403ac3e7a4d1a07fe86b3ac29443c4
- 2600basic: 640e220c9129a07783d62f42d59ed1d357ca9879
- postprocess: da62ca145e34842955263304acb978738d57b80c
- DASM: 71513dc53cc0fdfd512cc34e8ed217c4a2fdaa6f
- bbfilter: 4493140691e11c51a6177ce8f3f7651724025572

Native include build: 0 unresolved references, 16,384 bytes. It matches the previous, fully tested binary byte-for-byte. Atari Dev Studio resolves the compilation working directory to the active BASIC file's directory, which is where the manifest and modules reside.

A separate scratch project containing only the manifest, SDK directory, and starter BASIC code compiled through the standard pipeline with 0 unresolved references. The standalone starter ran in Javatari with forward movement and turning verified, and all 165 steady frames had 262 scanlines. It needed no reference-game maps or sprites.

Actual GUI F5 execution on a developer workstation and physical Atari hardware remain to be tested.
