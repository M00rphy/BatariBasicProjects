# WooD

A title screen (batari Basic titlescreen kernel) followed by a 3D shooter in three levels, going down into hell.
It needs a Superchip cartridge (EFSC 64K); NTSC, or PAL with `--pal`.

## Build

    python3 ../../tools/ray32.py game.r32 --build --run      (or, from RAY32/: bash play.sh)

You edit `game.r32`. Everything generated, the ROM included (`build/game.bas.bin`), goes into `build/`, which is not
versioned; with Atari Dev Studio open `build/game.bas` and press F5.

## Playing
- Joystick turns and walks, FIRE shoots, SELECT switches between the 3D view and the map, RESET restarts.
- Levels 1 and 2: find the key, then the exit (or kill everybody).
- From level 2 you carry the shotgun: 2 damage (3 point blank), wider aim, slower.
- Victory shows minutes, seconds and score: half your health plus up to 50 for being quick.

## Files
- `game.r32` -- the whole game: title loop, art, maps and the rules (`r32 rules`, plain batari Basic).
- `art/` -- title pictures, turned into `titlescreen/` with `tools/png2title.py`.
- `music/atdoomsgate.mid` -- the in-game song (`r32 djent`).
- `music/cripta_theme.r32m` -- the title music (see docs/MUSIC.md).
- `music/e1m1*` -- earlier songs, not used.

The win/defeat words come from the `r32 text` lines in `game.r32`. The language is described in docs/R32_LANGUAGE.md.
