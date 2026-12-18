# Testing RAY32

One command runs everything:

```
python3 tests/emu/get_javatari.py  # once: downloads the Javatari emulator core into .toolchain/ (AGPL, so it is fetched, not bundled)
python3 tests/run_all.py           # --quick skips the browser tests
```

| Step | What it checks |
|---|---|
| `tests/music_selftest.py` | music text/MIDI parsing, pitch fitting, the 3D step grid |
| `tests/portability_check.py` | the tools contain nothing that ties them to one operating system (explicit UTF-8, no shell commands, no Unix paths) |
| `tests/pal_selftest.py` | NTSC to PAL colour translation; the NTSC and PAL builds both produce a 64K ROM and differ |
| `tests/emu/cripta_test.cjs` (NTSC and PAL) | builds `prototype/cripta_3d` and plays it in a headless emulator: title in bank 1, FIRE starts the 3D (bank 11), every frame is 262 (NTSC) or 312 (PAL) lines, the medkit heals +35 once, the three levels load with 5/6/3 enemies, both end screens draw, a gunshot takes voice 0 and the song gets it back, both music voices play and the song loops |
| `tests/level_editor_browser_test.cjs`, `tests/music_editor_browser_test.cjs` | drive both HTML editors in headless Chrome with real mouse events (needs Chrome/Chromium and Node 22+) |

Each step prints `PASS` / `FAIL` / `SKIP` (a missing tool skips its step instead of failing) and the script exits non-zero if anything failed.
The emulator tests take the ROM and symbol file from the environment (`ROM`, `SYM`, `STD=NTSC|PAL`, optional `SHOT_DIR` to save screenshots), so they
can also be pointed at your own game: `ROM=game.bas.bin SYM=game.bas.sym node tests/emu/cripta_test.cjs` (the medkit and level checks assume the
cripta_3d levels; `tests/emu/ef.cjs` is a small reusable harness: `frames`, `press`, `mem`, `poke`, `aud` (TIA sound registers), `hist` (frame lengths), `image`).

What the tests cannot tell: how it sounds or looks to a person, and real hardware. The emulator checks registers, memory and frame lengths.
The older tests in `tests/` (`selftest.cjs`, `playtest.cjs`, `starter.cjs`, `bench.cjs`, `emulator.cjs`) belong to the 16K F6 standalone SDK and are not part of `run_all.py`.
