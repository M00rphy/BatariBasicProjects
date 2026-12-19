# RAY32 — plug-and-play raycasting kernel for batari Basic

## Documentation

Full documentation lives in [docs/](docs/README.md). There are two ways to use RAY32:

1. **64K EF + `tools/ray32.py` (recommended)** -- engine in banks 9-12 of a bB 64K ROM; write `<name>.r32`, generate `<name>.bas` and `<name>.bas.bin`. See [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md).
2. **16K F6 standalone** -- `includesfile ray32.inc` (the rest of this README). See [docs/STANDALONE_F6.md](docs/STANDALONE_F6.md).

The bB compiler and libraries are unmodified in both.


RAY32 is an opt-in Atari 2600 kernel selected using the standard batari Basic `includesfile` directive. It uses the **unmodified** bB compiler, postprocessor and DASM — the normal Atari Dev Studio workflow.

- 16 KiB F6 cartridge, no Superchip, extra RAM or coprocessor.
- 32 rays, DDA intersections, cached wall heights, side shading.
- NTSC 262 scanlines, two hardware objects for visible enemies/medkits, sight, torch, radar and HUD.
- CRIPTA: Fork Edition is the reference port. Its ROM is byte-for-byte identical to the previous RAY32 build.

## Atari Dev Studio — compile CRIPTA

1. Open `examples/cripta/game.bas` in VS Code with Atari Dev Studio installed.
2. Ensure the language is **batari Basic**.
3. Press **F5** to compile and launch in Stella (Shift+F5 compiles only).

The first line selects the kernel:

```basic
 includesfile ray32.inc
```

Nothing to install into the compiler. No custom compiler executable, custom VS Code task or script is required. The example carries the SDK files beside its source so it builds directly from a Git checkout.

## Quick start (3 steps)

1. Copy the two files `ray32.inc` and `ray32.asm` (from the SDK zip or [dist/single/](dist/single/)) into the folder of your `.bas` file. `ray32.asm` is the entire kernel in one file; `ray32.inc` is a one-line list that batari Basic requires and cannot be merged into it.
2. Make the **first line** of your source `includesfile ray32.inc` (or just open `ray32_starter.bas`).
3. Press F5 in Atari Dev Studio, or run `2600basic.sh yourgame.bas` from that folder.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `Fatal assembly error: Source is not resolvable`, symbols such as `viewangle` unknown, no line saying `User-defined ray32.inc found` | `ray32.inc` and `ray32.asm` are not in the same folder as the `.bas` you compile. Copy them next to it. |
| `*** RAY32 ERROR: your BASIC code is too big` | The game logic exceeds the free bytes in bank 2. Simplify it. A successful build prints `RAY32: BASIC code has N bytes free.` |
| `Value in 'adc #256' must be <$100` | A BASIC value above 255 (bB variables are 8-bit). |
| Game freezes or restarts | The callback does not end with `goto R32Yield` (never `gosub`). |
| `drawscreen`, `playfield`, `score`, `set kernel` ... fail or are ignored | Stock-kernel features do not exist in RAY32. See the API below. |
| `2600basic.sh: ... Bad substitution` | Harmless message from the PXE step of the Atari Dev Studio script; the ROM is fine. |

## Use RAY32 in your own project

Extract [RAY32_SDK.zip](dist/RAY32_SDK.zip) into the directory containing your BASIC source. You need only `ray32.inc` and `ray32.asm`. (Kernel developers: the modular sources live in [kernel/](kernel/); regenerate the single file with `python3 tools/bundle.py`.) The bundle contains its own sample maps and sprites, so no CRIPTA assets are required.

Open `ray32_starter.bas` in Atari Dev Studio and press F5, or create a new BASIC source starting with:

```basic
 includesfile ray32.inc
 dim heading = angle
 dim cachemode = castMode
 cachemode = 1
 if joy0left then heading = heading - 1 : cachemode = 2
 if !joy0right then facing
 heading = heading + 1
 if cachemode = 2 then cachemode = 1 : goto facing
 cachemode = 3
facing
 heading = heading & 31
 gosub R32Move
 goto R32Yield
```

The reference game uses ordinary BASIC `gosub` and `goto` to call the engine. No inline assembly is required for this API. The callback runs once per completed sweep, rather than once per video frame. It must finish with `goto R32Yield`.

### Custom assets

The built-in world is used by default. For a custom world, add the following after the includesfile directive:

```basic
 const R32_CUSTOM_ASSETS = 1
```

Supply `raydata0.inc`, `raydata1.inc`, `radar.inc`, `gamedata.inc`, and `sprites.inc` alongside your BASIC source. Use the reference game's `original-levels.json` as an example and regenerate the map/DDA/radar tables:

```sh
python3 tools/generate-tables.py /path/to/game-directory
```

The v0.1 asset format supports exactly three stages, enclosed maps up to 12×12, seven enemies and three medkits per stage, and three sprite kinds. The reference starting cell, HUD layout and sprite conventions are fixed in this release.

### BASIC API

| BASIC call | Effect |
|---|---|
| `gosub R32Move` | Applies forward/back input and wall/enemy collision; updates the player cell and cache mode. |
| `gosub R32CollectMed` | Checks and consumes medkit at the current cell; updates `medmask`. BASIC defines the effect. |
| `gosub R32Chase` | Moves nearest visible living enemy one grid step. BASIC validates target and sets the cadence. |
| `goto R32Yield` | Resets the ray index and returns control to the frame supervisor. **Do not use gosub for this call.** |

See `RAY32_variables.txt` (in the SDK zip) for the engine's RAM ABI. Alias game variables with `dim name = symbol`; do not assume the stock a–z/score/playfield allocation. Do not declare `set romsize` or stock kernel options: the F6 layout is supplied by RAY32. Stock `drawscreen`, playfield functions and score/sprite API are not interchangeable with RAY32. Avoid nested calls that exceed the reserved eight-byte stack.

Ordinary bB projects can compile unchanged in the same installation. Only programs with the explicit **includesfile** directive select RAY32. Combining stock and RAY32 visible kernels in a single ROM is not part of v0.1.

## Optional terminal setup

For developers **without** Atari Dev Studio, the optional convenience scripts use the same normal bB preprocessor/compiler/postprocessor/DASM pipeline. On Pop!_OS/Ubuntu/Debian:

```sh
bash RAY32/setup.sh --install-deps
bash RAY32/play.sh                 # WooD (or: bash RAY32/play.sh path/to/game.r32)
```

The setup installs the pinned official bB 1.9 WASM release locally under `RAY32/.toolchain/` (SHA-256 verified) and optionally installs missing Node.js, Python, curl and Stella with apt. No global bB changes. The build script outputs the native `game.bas.bin` plus the reference-named copy in the project build directory.

If using an existing bB toolchain, use its stock `2600basic.sh game.bas` (Linux/macOS) or `2600bas.bat game.bas` (Windows) from the game's folder. Native bB 1.9 and compatible toolchains are the target; the tested distribution is identified in [VALIDATION.md](VALIDATION.md).

## Layout

```
RAY32/
  kernel/                  modular kernel sources (developers only)
  dist/single/             the SDK: 2 kernel files + starter, open the folder and press F5
  games/wood/              WooD, the game built on the engine (edit WooD.r32)
  examples/cripta/         native bB source, original maps and sprites, SDK copy
  dist/                    standalone SDK zip and tested reference ROM
  tests/                   timing and input validation
  tools/                   map generation and optional Node WASI runner
```

The example carries the same two kernel files (`ray32.inc`, `ray32.asm`) beside its source, with no subfolders or relative paths, so a clone compiles anywhere. After changing `kernel/`, run `python3 tools/bundle.py`: it regenerates `ray32.asm` for `dist/single/` and the example.

## CRIPTA controls

Left/right to turn, up/down to move forward/back, fire to shoot. Clear all three stages and the final boss. Medkits restore health when needed. RESET restarts the game.

## Credits

- RAY32 and CRIPTA maps/sprites: M00rphy / NYXBRKR.
- Reflected playfield raycasting and side-mask technique: Guillaume Laudet (2018), Kezax fork; MIT notice in LICENSE.
- batari Basic and DASM are separate toolchains. Javatari (Paulo Augusto Peccin) is used for emulated validation.
