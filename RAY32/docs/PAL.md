# PAL (50 Hz) builds

RAY32 is written for NTSC (262 lines, 60 Hz). A PAL build changes three things; everything else (maps, logic, sprites) is shared.

```
python3 tools/ray32.py game.r32 --pal --build        or put   r32 region pal   anywhere in game.r32
```

| What | NTSC | PAL |
|---|---|---|
| Frame | 262 lines | 312 lines (the 192-line picture is the same; 25 extra blank lines before and after it) |
| Colours | the colour bytes you write | translated to the closest PAL hue (`tools/palette.py`): the engine's walls, ceiling, sprites, torch, HUD and the `r32 colors` block |
| bB side | - | `set tv pal` is added to your bB code |
| Music | 60 frames per second | songs are rescaled to 50 frames per second so the speed (seconds) stays the same; MIDI files are converted at 50 fps |

## What you must do yourself
- **Colours in your own bB code** (`pfcolors`, `COLUP0`, title-screen colours...) are not translated. Convert them:
  `python3 tools/palette.py 34 9c $2e` prints the PAL byte for each NTSC byte.
- **Title screens**: regenerate with `make_title.py ... --pal` or `png2title.py ... --pal` (they translate the colour bytes).
- The PAL palette has no exact twin for every NTSC colour (for example there is no NTSC-style gold); the translation picks the
  closest one by RGB, measured with the Javatari emulator's tables. Check the look on a PAL emulator profile and adjust `r32 colors` if needed.

## Timing
The two blanking timers are 72 (vertical blank) and 66 (overscan) instead of 43 and 37. These values were tuned by measuring frame
lengths until every frame was exactly 312 lines (other combinations gave 310-313). Overridable for experiments with the
environment variables `R32_PAL_VB` and `R32_PAL_OS` when running `ray32.py`. Gameplay speed per frame is the same, so the game runs at 5/6 of the NTSC speed.
More blank lines also give the ray caster a bit more time per frame.

With `r32 fx` (WooD uses it) the pair is 69 and 70 instead of 40 and 39 (`R32_PAL_FX_VB` / `R32_PAL_FX_OS`); a few frames
out of a couple of thousand are 313 lines. The `r32 djent` beat and the play clock are adjusted to 50 frames per second.

## How it was checked (emulator only)
On `games/wood` built with `--pal` (Javatari with its PAL palette):
- title screen: 312 lines per frame; 3D: 312 lines in 930 frames with the music playing and the fire button held; all three levels
  load and both end screens draw, always 312 lines;
- the 3D view matches the NTSC one colour for colour as far as the palettes allow (blue walls and ceiling, grey floor, the enemy in a pale
  flesh tone instead of gold); the converted title and end screens read correctly;
- the 3D music runs at the same real speed (183 steps of 5 frames = 18.3 s);
- the NTSC build is byte-identical to the one made before PAL support existed.

Not verified: a real PAL television or console, Stella's PAL mode, audio pitch on PAL (the TIA clock is about 1% lower: a few cents), the
96x2 title kernel in PAL.
