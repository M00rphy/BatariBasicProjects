# Getting started (64K EF + ray32.py)

Prefer a step-by-step guide from an empty folder? Read [TUTORIAL.md](TUTORIAL.md).

## You need
- Python 3.8+ (for `tools/ray32.py`, no extra packages).
- batari Basic 1.9 (see below: one command installs it, VS Code is not needed).
- Stella (or any emulator) to run the ROM.

### Installing batari Basic
`tools/ray32.py` looks for the compiler in this order: `--bb FOLDER`, the `bB` environment variable, the project's own
`.toolchain/bb-*` folder, and the Atari Dev Studio extension of VS Code. To install the pinned batari Basic 1.9 (+DASM) in
`.toolchain/` (same command on Windows, macOS and Linux; pure Python, no bash/curl/tar needed, SHA-256 checked):
```
python3 tools/install_toolchain.py          (Windows: py tools\install_toolchain.py)
```
The compiler runs on [Wasmtime](https://wasmtime.dev): Linux/macOS `curl https://wasmtime.dev/install.sh -sSf | bash`,
Windows `winget install BytecodeAlliance.Wasmtime`. `ray32.py` also finds Wasmtime in its usual install folders when it is not on PATH.
`--run` opens the ROM in Stella (found on PATH, in Program Files on Windows, or in /Applications on macOS); any other emulator works by opening `game.bas.bin`.

**Windows and macOS:** all tools are Python 3 / Node / HTML with no OS-specific calls (files are read and written as UTF-8 with LF;
`tests/portability_check.py` enforces it). They have only been *run* on Linux so far: if something fails on your system, please report it.
If you already use Atari Dev Studio nothing needs to be installed: it is found automatically.

## 1. Look at the demo
`games/wood/WooD.r32` is a complete game (title screen, 3 levels, enemies, medkits, default rules).

```
cd games/wood
python3 ../../tools/ray32.py WooD.r32      # writes WooD.bas + ray32_common.asm + ray32_b0..b3.asm
```
Then compile `WooD.bas` as usual (Atari Dev Studio **F5** on it, or `2600basic.sh WooD.bas`). The generated files and the ROM take the name of your `.r32`.
The ROM is 65,536 bytes and boots straight into the 3D game.

**One step from VS Code (recommended).** Atari Dev Studio only compiles `.bas` files, so it cannot run a `.r32` by itself.
This repository ships `.vscode/tasks.json`: open `game.r32` and press **Ctrl+Shift+B** (Terminal > Run Build Task). It
generates `game.bas`, compiles it with the batari Basic bundled in Atari Dev Studio and opens the ROM in Stella if
`stella` is on your PATH. The same from a terminal:

```
python3 tools/ray32.py game.r32 --build --run     # --build compiles; --run also launches Stella
```
batari Basic is found automatically (see "Installing batari Basic" above).

Controls (default rules): joystick left/right turn, up/back walk, **fire** shoots, console RESET restarts.

## 2. Make your own game
1. Copy `games/wood/` to a new folder (without `build/`; generated files are rebuilt). Under a `games/` folder everything is generated in `build/`; elsewhere, next to `game.r32`.
2. Edit the maps and enemies in `game.r32` ([R32_LANGUAGE.md](R32_LANGUAGE.md)).
3. Re-run `ray32.py`, compile `game.bas`.

Always edit `game.r32`, never the generated `game.bas` -- it is overwritten on every run.

## 3. Add your own bB code
Anything outside `r32` blocks is ordinary batari Basic and goes into banks 1-8 or 13-16 (the engine owns 9-12).
Start the 3D engine with `goto R32Start bank12`; if you write no code at all, `ray32.py` adds that line for you.
Remember the engine owns all 128 bytes of RAM while it runs ([LIMITS_AND_FINDINGS.md](LIMITS_AND_FINDINGS.md)).

## Troubleshooting
| Symptom | Cause / fix |
|---|---|
| `ray32: error (line N): ...` | the middleware found a mistake in `game.r32`; the message names the line |
| `Unknown keyword: ...` from bB | a stray non-bB line outside an `r32` block |
| `*** RAY32 ERROR: too many enemies` | more enemies in a level than `R32_SLOTS` allows (7 by default) |
| `Origin Reverse-indexed` / `Fatal assembly error` | a bank overflowed; banks 9-12 have only ~10 bytes spare each, so keep BASIC logic in bank 11 small |
| `Bad substitution` printed by `2600basic.sh` | harmless (PXE post-step) |
| frozen game / wrong picture after editing logic | your logic must end with `goto R32Yield` (never `gosub`) |
