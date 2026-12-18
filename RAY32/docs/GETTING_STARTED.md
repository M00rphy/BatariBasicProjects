# Getting started (64K EF + ray32.py)

Prefer a step-by-step guide from an empty folder? Read [TUTORIAL.md](TUTORIAL.md).

## You need
- Atari Dev Studio (or any batari Basic 1.9 install) and Python 3.8+ (for `tools/ray32.py`, no extra packages).
- Stella (or any emulator) to run the ROM.

## 1. Look at the demo
`prototype/cripta_3d/game.r32` is a complete game (title screen, 3 levels, enemies, medkits, default rules).

```
cd prototype/cripta_3d
python3 ../../tools/ray32.py game.r32      # writes game.bas + ray32_common.asm + ray32_b0..b3.asm
```
Then compile `game.bas` as usual (Atari Dev Studio **F5** on `game.bas`, or `2600basic.sh game.bas`).
The ROM is 65,536 bytes and boots straight into the 3D game.

**One step from VS Code (recommended).** Atari Dev Studio only compiles `.bas` files, so it cannot run a `.r32` by itself.
This repository ships `.vscode/tasks.json`: open `game.r32` and press **Ctrl+Shift+B** (Terminal > Run Build Task). It
generates `game.bas`, compiles it with the batari Basic bundled in Atari Dev Studio and opens the ROM in Stella if
`stella` is on your PATH. The same from a terminal:

```
python3 tools/ray32.py game.r32 --build --run     # --build compiles; --run also launches Stella
```
`batari Basic` is found automatically in the Atari Dev Studio extension, or set the environment variable `bB` to its folder.

Controls (default rules): joystick left/right turn, up/back walk, **fire** shoots, console RESET restarts.

## 2. Make your own game
1. Copy `prototype/cripta_3d/` to a new folder (keep `game.r32` only; generated files are rebuilt).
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
