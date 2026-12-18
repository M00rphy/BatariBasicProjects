# RAY32 v0.1 — Atari 2600 raycasting kernel for batari Basic

Experimental opt-in kernel/link profile for batari Basic, with **CRIPTA: Fork Edition** as the reference game. The visible raster and raycaster run in 6502 assembly; combat, controls, health, medkits and level progression are compiled from real batari Basic source.

- Conventional 16 KiB F6 ROM, 6507/TIA/RIOT, no cartridge RAM or coprocessor.
- 32 rays, 32 heading positions, DDA intersection tables, cached wall heights and side shading.
- Reflected playfield, two hardware sprites, centered sight, torch, local radar and HUD.
- NTSC 262 scanlines; video refresh and ray-sweep/gameplay update frequencies are separate.

## Build and use

### Quick setup on Pop!_OS / Ubuntu / Debian

From the repository root:

```sh
bash RAY32/setup.sh --install-deps
bash RAY32/play.sh
```

The setup downloads the pinned official bB 1.9 WASM release (including DASM), verifies its SHA-256, installs it under `RAY32/.toolchain/`, and compiles CRIPTA. The optional `--install-deps` switch installs missing system prerequisites and Stella using apt; without that switch setup performs no system package installation. No global bB environment changes or stock kernel replacements are needed. Subsequent builds use the pinned toolchain automatically. Use `RAY32_TOOLCHAIN=/path/to/toolchain` to override it.

### Manual toolchain

Install [batari Basic](https://github.com/batari-Basic/batari-Basic) 1.9 (native or WASM) and DASM. The WASM distribution has DASM included. The following is the Linux build path.

```sh
export bB=/absolute/path/to/batariBasic
bash RAY32/build.sh
stella RAY32/examples/cripta/build/CRIPTA_2600_16K.bin
```

The build uses native executables if installed, or WASM via Wasmtime / Node.js WASI. Set `DASM=/path/to/dasm` to select an external native assembler. The bundled Node runner is only a launcher; no compiler or emulator binaries are bundled.

The build invokes the normal batari Basic preprocessor and compiler, reads the generated game assembly and variable definitions, then links with **this kernel** instead of the stock bB frame and memory runtime. DASM assembles the resulting cartridge. The result is not an emulator wrapper or a precompiled assembly game hidden behind a BASIC stub.

## Project structure

```
RAY32/
  kernel/                native rendering, F6 linker, memory ABI, movement
  examples/cripta/       gameplay (game.bas), original maps, sprite and table assets
  tools/                 map table generator and optional WASI runner
  tests/                 joystick-only validation and timing tests
  dist/                  tested 16 KiB reference ROM
```

## Importing the kernel into another project

Keep this directory alongside an existing bB installation, or vendor it inside a separate project. No file in the stock bB installation is written, and no existing project gains a new kernel automatically.

The opt-in build accepts the path of a project with `game.bas`, `raydata0.inc`, `raydata1.inc`, `radar.inc`, `gamedata.inc`, and `sprites.inc`:

```sh
cp -r RAY32/examples/cripta /tmp/my-raycast-game
# Edit game.bas, original-levels.json and sprites.inc in your copy.
python3 RAY32/tools/generate-tables.py /tmp/my-raycast-game
bash RAY32/build.sh /tmp/my-raycast-game
```

At v0.1 the renderer is intentionally constrained to the reference game's asset ABI: three stages, maps up to 12×12 surrounded by walls, seven enemies and three medkits per stage, starting cell (1,1), three sprite kinds and fixed torch/HUD layout. The generator validates supported map/placement limits. The sprite and enemy-kind conventions still reflect the reference port.

RAY32 is a separate kernel profile. It is **not** a compiler-recognized `set kernel ray32` directive, nor does it use the stock `drawscreen` function. Existing standard, multisprite and other bB projects keep their own compile commands. Combining different visible kernels in one cartridge is not yet supported.

## BASIC callback and kernel ABI

The frame supervisor calls the compiled BASIC game's entry after a complete ray sweep. The callback must eventually yield via `R32Yield`, which resets the ray index and returns control to the frame supervisor. Normal byte expressions, conditionals, array indexes and joystick tests are supported by the bB frontend. Use `dim name = symbol` to alias the reserved engine memory explicitly; do not assume the stock a–z/score/playfield variable map.

Native services callable from the BASIC callback through an `asm` block:

| Routine | Effect |
|---|---|
| `R32Move` | Applies forward/back input, wall/enemy collision and player cell; updates cache mode on translation. Rotation is defined in BASIC. |
| `R32CollectMed` | Consumes a medkit at the current cell, changes `medmask`; BASIC applies healing. |
| `R32Chase` | One grid movement of the nearest live visible enemy; BASIC checks target and decides cadence. |
| `R32Yield` | Tail jump, never JSR: finalize the sweep/cache mode and return to the frame supervisor. |

Read `kernel/layout.inc` for the complete 128-byte RAM layout. Preserve the stack area $F8–$FF and avoid extra nested subroutines during blanking. The F6 trampolines are reserved at $FFC0 onward in each bank. The four bank occupancy guards reject overlap.

See the actual example `examples/cripta/game.bas` for combat, pickups, pursuit, terminal states and the yield sequence.

## CRIPTA controls

Left/right to turn; up/down to move forward/back; fire to shoot. Kill all enemies to advance. Medkits restore health when needed. Clear all three stages and the final boss. Atari RESET restarts the game.

## Validation

See [VALIDATION.md](VALIDATION.md). Use Stella or a compatible F6 cartridge for manual testing; physical hardware verification is still pending.

## Credits

- RAY32 reference implementation and CRIPTA maps/sprites: M00rphy / NYXBRKR.
- Reflected playfield raycasting and side-mask technique: Guillaume Laudet (2018), Kezax fork; MIT notice in LICENSE. The RAY32 implementation uses its own ray tables, scheduling, gameplay and raster layout.
- batari Basic and DASM are separate toolchains; Javatari (Paulo Augusto Peccin) is used for validation.
