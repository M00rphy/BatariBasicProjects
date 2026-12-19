# Changelog

Dates from `git log` (2026-12-18 for all RAY32 commits on branch `feat/ray32-kernel`; order = history).

## FX options (unreleased)

- `r32 fx` (textured walls, icon HUD with ammo, SELECT 2D/3D, fire restart) and `r32 djent` (two-voice song).
- Games without them build the same ROM as before.

## Standalone kernel and Atari Dev Studio integration
- `e680b7c` RAY32 v0.1 opt-in bB kernel and CRIPTA: Fork Edition port.
- `4adcc9b` Isolated toolchain bootstrap and Stella launcher.
- `a07a22a` Integration via native `includesfile`; standalone SDK packaged.

## Flat two-file SDK
- `9c155be` `ray32.inc` + `ray32.asm`, friendly size error, starter fixes.

## CRYPT RUNNER bB prototype
- `85b140b` Stage 1: pure bB 64K EF game (8 banks) to measure limits. Exists only as an integration test; the project's focus is the 3D engine.

## RAY32 embedded in 64K EF banks 9-12
- `8467c45` Stage 2: engine inside banks 9-12 via asm blocks, `R32_` symbol prefix, stubs at `$1F90`.

## Levels from game.bas
- `3663d8d` Stage 3a: maps, enemies, medkits, radar defined by `R32_Lk` macros.

## Sprites and palette
- `d3ce5eb` Stage 3b: sprites and palette from game.bas.
- `f992a10` Full 3D gameplay callback (fire, hits, kills, medkits, chase, win/lose).
- `55591a8` Fix: `playercolors` clobbers missile0.

## Mailbox / continuity experiment (optional, not the goal)
- `55c7403` Stage 3c: `SLOTS` option + mailbox surviving the Reset.
- `e126982` crypt_ray API.md draft, level-transition test.
- `7bd2ed4` B/W switch toggles 2D/3D.
- `f5417f3` Stage 3d: pose/health continuity via 8-byte mailbox.

## Boot straight into 3D
- `27bf61c` crypt_ray boots into 3D; B/W switch removed (`R32_EXIT` opt-in).

## ray32.py middleware
- `521a682` `ray32.py` (`game.r32` -> `game.bas`) and the CRYPT 3D demo built with it.

## Documentation
- Docs under `RAY32/docs/` (this set).

## v0.2 (kernel)
- Enemy-slot thresholds in `ray0.inc`/`ray1.inc` fixed: levels with exactly 4 or 6 enemies now target every enemy. CRIPTA (5/7/3 enemies) still passes `tests/playtest.cjs` (three levels, boss, victory, 262-line frames); `dist/CRIPTA_2600_16K.bin` and its SHA-256 in `VALIDATION.md` were regenerated.
- Removed `prototype/crypt_bb` and `prototype/crypt_ray` (history keeps them); `crypt_3d` is the single example.
- Enemy look is now data: `enemy x,y hp N look K` (kernel table `GLook`, hybrid build); verified targeting slots with looks 2,1,0.
- Added `docs/TUTORIAL.md` (empty folder -> own game; snippets tested).
- `ray32.py new <folder> [--full]` creates a commented starter or a full example (templates `starter.r32`, `full.r32`); comments (`rem`, `;`) allowed on `enemy`/`medkit` lines; build reports free bytes in the logic bank and fails clearly when a bank overflows.
- Verified: bB titlescreen kernel in bank 2 + RAY32 3D (title -> FIRE -> 3D). Documented in TUTORIAL 6b.
- Merged the title-screen example and the CRIPTA game into one project, `prototype/cripta_3d`; `crypt_3d` and `title_3d` removed (history keeps them). Known issue: placeholder win/defeat letters render wrongly.
- End screens fixed: `r32 text win|defeat WORD` (3x5 font, up to 4 letters) replaces the broken placeholder glyphs ("WI", "R J L") in generated builds. The standalone kernel ROM still contains the old glyphs.
- `tools/make_title.py` writes titlescreen-kernel images from text; cripta_3d has a CRIPTA title.
- `tools/png2title.py`: PNG -> titlescreen-kernel images (48x1, 48x2, 96x2) and the reverse (`--decode`); format reverse-engineered and verified by round trip against real files. New docs/TITLESCREEN.md.
- png2title.py: `--dither floyd|bayer`, `--contrast`; fixed the colour table (it had red and blue swapped, so automatic colours were wrong); colours now verified in the emulator.
- Music: `tools/r32music.py` (text or MIDI -> bB), `tools/music_editor.html` (piano roll), `r32 music` directive, CRIPTA title theme; docs/MUSIC.md.
- `r32 music3d`: song played by the 3D engine itself (2 voices, fixed step grid, mailbox RAM, 6 enemies max); cripta_3d uses E1M1 in the 3D and the CRIPTA theme on the title.
- r32music: `--start/--end` (window) and `--split` (riff/lead by pitch) for MIDI import; cripta_3d 3D music is now the real E1M1 MIDI (18 s window) instead of the hand-written approximation.
- `tools/level_editor.html`: browser editor for levels (map, enemies, medkits) and sprites; round-trips game.r32; docs/LEVEL_EDITOR.md.
- Level editor: fills cells between fast mouse moves, fixed panel width, open-border warning. Browser tests for both editors in tests/.
- PAL support: `r32 region pal` / `--pal` (312-line frames, translated colours via tools/palette.py, music rescaled to 50 fps); `--pal` for make_title and png2title; docs/PAL.md.
- tests/run_all.py: one command for every check; tests/emu (headless 64K EF emulator harness + cripta_3d game test, NTSC and PAL); docs/TESTING.md; docs on DPC+/multisprite compatibility.
- ray32.py finds batari Basic without VS Code: `--bb`, `bB`, `.toolchain/bb-*` (new `bash setup.sh --toolchain-only`), then Atari Dev Studio; clearer error message.
- Portability: UTF-8/LF I/O everywhere, `tools/install_toolchain.py` and `tests/emu/get_javatari.py` (pure Python, replace the bash scripts for RAY32), Stella/Wasmtime/Chrome lookup on Windows and macOS, portability check in run_all. Only run on Linux so far.
- Minimap: the heading is now a 4x5-cell arrow to the left of the map (east/south/west/north) instead of an extra white cell that looked like a wall; the 5x5 map window moved 4 pixels right to make room. Uses 44 spare bytes of the main bank.
- Distant walls no longer flicker while standing still: a ray that ran out of blanking time used to be replaced by a fake far wall, so its result depended on how much time that frame happened to have. It is now abandoned and recast later. 10 of 408 spot/heading combinations flickered before, 0 after; walking speed and turning are unchanged within noise. Regression tests in tests/emu/cripta_test.cjs.
- Fix: the flicker fix of the previous entry could freeze the game (a ray that never fitted the time left). Rays are now bounded by distance (hit 43, same picture) and abandoned only when the timer is below 12 (vblank) / 8 (overscan) ticks; new regression test that every ray sweep finishes.
