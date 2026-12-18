# cripta_3d: the example game

A title screen (batari Basic titlescreen kernel in bank 2) followed by the CRIPTA 3D game: three levels, three enemy
looks, a boss, medkits and the default rules.

Build and run:

    python3 ../../tools/ray32.py game.r32 --build --run

- `game.r32` -- the whole game (title loop, titlescreen bank, colours, 3 levels, rules).
- `titlescreen/` -- the visualbB titlescreen files. The images are a placeholder (Bentley's Family Pizza, copied from AnimsRevenge); replace them with your own.
- `game.bas`, `ray32_*.asm` -- generated; safe to delete.

Known issue: the win/defeat screens use placeholder letters that are drawn wrongly ("WI", "R J L").
