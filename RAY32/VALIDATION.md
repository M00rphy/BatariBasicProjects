# RAY32 v0.1 — reference qualification

Tested ROM: `dist/CRIPTA_2600_16K.bin`

SHA-256: `2589ef61168992323171b675b50ab27b7645c8271bb366292c98a3db4142c73c`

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

Hardware and Stella validation are pending. This is a reference profile, not yet a universal replacement for all bB kernels.
