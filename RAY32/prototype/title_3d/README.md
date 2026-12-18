# title_3d: bB titlescreen kernel + RAY32

A title screen (batari Basic titlescreen kernel, bank 2) followed by the RAY32 3D game when FIRE or RESET is pressed.

Build and run:

    python3 ../../tools/ray32.py game.r32 --build --run

- `game.r32` -- the whole game (title loop, `bank 2` with the titlescreen kernel, one level).
- `titlescreen/` -- the visualbB titlescreen files (the example uses the Bentley's Family Pizza images from AnimsRevenge).
- `game.bas`, `ray32_*.asm` -- generated; safe to delete.

See docs/TUTORIAL.md section 6b.
