# cripta_3d: the example game

A title screen (batari Basic titlescreen kernel in bank 2) followed by the CRIPTA 3D game: three levels, three enemy
looks, a boss, medkits and the default rules.

Build and run:

    python3 ../../tools/ray32.py game.r32 --build --run

- `game.r32` -- the whole game (title loop, titlescreen bank, colours, 3 levels, rules).
- `titlescreen/` -- the visualbB titlescreen files. The title images are generated with `tools/make_title.py`; only the 48x1_1 and 48x1_2 images are kept.
- `game.bas`, `ray32_*.asm` -- generated; safe to delete.

The win/defeat words come from the `r32 text` lines in `game.r32`.
