# Tutorial: your first RAY32 game, from an empty folder

Every snippet below was built and run in an emulator while writing this page (except where it says *not tested*).

## 0. What you need
- Python 3.8+, Atari Dev Studio (it ships batari Basic) and, optionally, Stella.
- A copy of this repository. The only tool you use is `tools/ray32.py`.

## 0b. Skip the typing: let the tool create the project
```
python3 /path/to/RAY32/tools/ray32.py new mygame            # commented starter (1 level, 2 enemies, 1 medkit)
python3 /path/to/RAY32/tools/ray32.py new mygame --full     # big example: intro screen, custom sprites,
                                                            # 3 levels, colours, sound effects, tunable constants
```
Both create `mygame/mygame.r32` (`new` names it after the folder; the examples below call it `game.r32`, so the outputs are `game.bas` and `game.bas.bin`) and print the build command. Every part of the files is commented, so you can
learn by editing them. `--full` is organised as: 1. tuning constants, 2. your own bB intro, 3. colours and
sprites, 4. levels, 5. rules with sound. The sections below explain the same pieces one by one.
Both templates were built and run in an emulator (the `--full` one: intro, start with FIRE, shooting, kills, levels).

## 1. The smallest game (10 lines)
Make an empty folder, e.g. `mygame/`, and create `game.r32`:

```
r32 level
  map
    ##########
    #........#
    #........#
    ##########
  end
  enemy 6,2 hp 2
end
```
`#` is wall, `.` is floor. Cells are numbered from 0: `enemy 6,2` is column 6, row 2. The player starts at cell (1,1).

## 2. Generate the BASIC and build it
```
cd mygame
python3 /path/to/RAY32/tools/ray32.py game.r32 --build --run
```
- `ray32.py` reads `game.r32` and writes **`game.bas`** plus **`ray32_common.asm`, `ray32_b0.asm` ... `ray32_b3.asm`**
  (the engine) next to it. Delete them at any time; they are recreated.
- `--build` also compiles `game.bas` with the batari Basic inside Atari Dev Studio -> `game.bas.bin` (65,536 bytes).
- `--run` opens the ROM in Stella (if it is on your PATH). Or open `game.bas.bin` in any emulator.
- In VS Code with this repository open, **Ctrl+Shift+B** on `game.r32` does the same (*task not tested on a fresh install*).

You can also compile `game.bas` yourself with Atari Dev Studio **F5**; Atari Dev Studio cannot run a `.r32` directly.

The game you get: left/right turn, up/down walk, **fire** shoots, enemies chase and hurt you, medkits heal,
RESET restarts. Edit only `game.r32`; never `game.bas` (it is overwritten).

## 3. What each generated file is
| File | Lines (typical) | What it is | Edit? |
|---|---|---|---|
| `game.r32` | yours | the game description | **yes** |
| `game.bas` | ~180-250 | bB source: your own code, the rules, your level/sprite/colour data, and `include`s of the engine | no |
| `ray32_b0/b1.asm` | ~900 each | ray casting (banks 9 and 10) | no |
| `ray32_b2.asm` | ~1700 | engine game logic (bank 11) | no |
| `ray32_b3.asm` | ~700 | frame supervisor and drawing (bank 12) | no |
| `ray32_common.asm` | ~190 | variables and macros | no |
| `game.bas.bin` / `.lst` / `.sym` | | compiler output | no |

## 4. Make it yours
**More levels** -- add more `r32 level` blocks (up to 8). The game ends with victory after the last one.

**Walls with textures** -- put `2` or `3` in the map instead of `#`.

**Enemies and medkits** -- `enemy x,y hp N look K` (look 0-2 picks the sprite) and `medkit x,y` (up to 3).
The tool refuses an enemy or medkit that is not on a floor cell and tells you the line.

**Colours** (one value per level; the list repeats if shorter):
```
r32 colors
  walls   $9c $4c
  shade   $96 $46
  sprites $2e $0e
end
```

**Sprites** -- 8 rows of 8 pixels (`X` pixel, `.` empty); the close-up version is derived by doubling the rows:
```
r32 sprite enemy1 far
  ..XXXX..
  .XXXXXX.
  XX.XX.XX
  XXXXXXXX
  .XX..XX.
  ..XXXX..
  .X.XX.X.
  X..XX..X
end
```
(`enemy0`, `enemy1`, `enemy2` or `medkit`; `far` and optionally `near`.)

## 5. Your own rules
Replace the default behaviour with a `r32 logic` block of ordinary BASIC. This one only walks (no shooting):
```
r32 logic
 rem turn with left/right, walk with up/down
 R32_castMode = 1
 if joy0left then R32_angle = R32_angle - 1 : R32_castMode = 2
 if !joy0right then goto WalkTurned
 R32_angle = R32_angle + 1
 if R32_castMode = 2 then R32_castMode = 1 : goto WalkTurned
 R32_castMode = 3
WalkTurned
 R32_angle = R32_angle & 31
 gosub R32Move
 goto R32Yield
end
```
The block runs once per rendered sweep and **must end with `goto R32Yield`**. Variables and calls are listed in
[LOGIC_API.md](LOGIC_API.md); the standard rules (`tools/templates/logic_default.bas`) are a good starting point.
Use `r32 logic default` + `end` for the standard rules, or leave the block out.

## 6. Your own bB code (intro screens, menus...)
Anything outside `r32` blocks is plain batari Basic. It goes in bank 1 (and 2-8, 13-16 with `bank N`); finish it with
`goto R32Start bank12` to enter the 3D game. Example: a two-second colour intro, then 3D (tested):
```
 rem 2 second intro screen, then the 3D game
 set kernel_options pfcolors
 dim timer = a
 timer = 0
IntroLoop
 COLUBK = $44 + (timer / 8)
 drawscreen
 timer = timer + 1
 if timer < 120 then goto IntroLoop
 goto R32Start bank12

r32 level
  ...
end
```
Remember the 3D engine takes all RAM when it starts: bB variables do not survive the jump into 3D
(see [LIMITS_AND_FINDINGS.md](LIMITS_AND_FINDINGS.md)). Do not use a variable name bB already owns (`t`, `a`..`z`, e.g. `dim t = a` fails)
in `dim x = ...` -- the assembler reports "EQU: Value mismatch".

## 6b. Title screen kernel + RAY32 (tested)
The batari Basic titlescreen kernel (the `titlescreen/` folder made by visualbB) works in front of the 3D game.
Copy the `titlescreen/` folder next to `game.r32`, design it as usual, then:
```
 set kernel_options pfcolors
TitleLoop
 gosub titledrawscreen bank2
 if joy0fire || switchreset then goto R32Start bank12
 goto TitleLoop

 bank 2
 asm
 include "titlescreen/asm/titlescreen.asm"
end

r32 level
  ...
end
```
`ray32.py` sees that you declared `bank 2` and does not generate a spare one. Build with `--build` as usual.
Example project: `games/wood` (title images from the AnimsRevenge project): the title appears, FIRE starts the 3D game,
and the 3D frames are 262 lines. Notes:
- The title screen kernel draws its own frame (368 lines in that example, a PAL-length frame); that is the kernel's own timing, not RAY32's.
- The 3D game cannot return to the title screen (the engine owns the RAM); pressing RESET during 3D restarts the 3D game itself, not the title screen (the engine handles RESET).
- The titlescreen kernel is big: keep it in one bank (2-8 or 13-16) and do not choose a bank in 9-12.

**Make a title without an art tool:**
```
python3 /path/to/RAY32/tools/make_title.py titlescreen "CRIPTA" "FIRE" --color 34 --color2 0e
```
It rewrites `48x1_1_image.asm` and `48x1_2_image.asm`; your `titlescreen_layout.asm` must list
`draw_48x1_1` and `draw_48x1_2` (the example uses `draw_space 40`, `draw_48x1_1`, `draw_space 20`, `draw_48x1_2`).
For real artwork convert a PNG with `tools/png2title.py` (see [TITLESCREEN.md](TITLESCREEN.md)).

**End-screen words:** `r32 text win WIN` / `r32 text defeat RIP` (see R32_LANGUAGE.md).

## 7. Bank space
Your `r32 logic` and any bB code you put in bank 11 share it with the engine. The build prints
`your game logic (bank 11) has about N bytes free` (the starter leaves about 1,400; `--full` about 650).
If you write too much, `ray32.py` stops with "overflowed a bank" and the assembler says how many bytes to remove.
Code in banks 1-8 and 13-16 is not limited by this.

## 8. When something goes wrong
See the troubleshooting table in [GETTING_STARTED.md](GETTING_STARTED.md). Errors from `ray32.py` start with
`ray32: error` and name the line of `game.r32`.
