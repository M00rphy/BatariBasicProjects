# WooD

You edit `game.r32`. `python3 ../../tools/ray32.py game.r32 --build --run` writes everything generated (and the ROM,
`game.bas.bin`) into `build/`, which is not versioned; with Atari Dev Studio open `build/game.bas` and press F5.
`art/` holds the title pictures (turned into `titlescreen/` with `tools/png2title.py`).

A title screen (batari Basic titlescreen kernel in bank 2) followed by the CRIPTA 3D game: three levels, three enemy
looks, a boss, medkits and the default rules.

Build and run:

    python3 ../../tools/ray32.py game.r32 --build --run

- `game.r32` -- the whole game (title loop, titlescreen bank, colours, 3 levels, rules).
- `titlescreen/` -- the visualbB titlescreen files. The title images are generated with `tools/make_title.py`; only the 48x1_1 and 48x1_2 images are kept.
- `music/atdoomsgate.mid` -- the in-game song (`r32 djent`).
- `music/e1m1.mid` / `music/e1m1.r32m` -- the previous in-game E1M1 loop, no longer used (`r32 music3d`).
- `r32 rules` in `game.r32` -- the game itself (ammo, damage, SELECT, restart). `r32 fx` is the engine; needs a Superchip cartridge (EFSC 64K). See docs/R32_LANGUAGE.md.
- `fx*.inc` -- generated; safe to delete.
- `music/cripta_theme.r32m` -- the title music (text song; `r32 music` in `game.r32` turns it into bB code; see docs/MUSIC.md).
- `game.bas`, `ray32_*.asm` -- generated; safe to delete.

The win/defeat words come from the `r32 text` lines in `game.r32`.
