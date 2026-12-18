# CRYPT RUNNER - stage 1 prototype (pure batari Basic, 64K EF)

Open `game.bas` in Atari Dev Studio and press F5. It is plain bB: no RAY32 yet.
Goal of this stage: exercise multibank code/data, animation, sound, menus and
levels so we know the limits before RAY32 is combined with it.

## What it does
- `set romsize 64k` (EF, 16 banks, hotspots $FFE0-$FFEF), kernel options `player1colors playercolors pfcolors`.
- Bank 1 main loop, input, collisions, door (`pfpixel`), lives, score, pause (SELECT).
- Bank 2 title (animated walker, colour cycling, music). Banks 3-4: 8 generated levels (`gen_levels.py`).
- Bank 5 sprite animation (4 hero frames, damage blink, 2 foe kinds x 2 frames).
- Bank 6 music (2 songs, channel 1) + 4 sound effects (channel 0). Bank 7 enemy AI (chase / bounce). Bank 8 game over, victory, pause.
- Banks 9-16 are empty (reserved for RAY32 in stage 2: banks 9-12).

## Verified (headless Javatari, `tests/`)
Title -> play -> pick up -> door -> 8 levels -> victory -> title; game over; pause; shooting; damage.
All 541 measured frames were 262 NTSC lines. Free bytes per bank after build: 3128, 3783, 3593, 3586, 3715, 3728, 3903, 3672.
Run: `JAVATARI_DIR=<javatari modules> SYM=bin/game.bas.sym RAY32_ROM=bin/game.bas.bin node tests/reg.cjs`
(compile with ADS first; it moves the output into `bin/`).

## bB facts learned the hard way (matter for RAY32 integration)
1. **Sprites are stored upside down**: the FIRST data line is drawn at the BOTTOM (also for `player0color:`).
2. **Y unit = 2 scanlines** in this kernel; top scanline = 2*y + 20. A playfield row = 8 Y units (16 scanlines).
   Playfield spans X = 16..144 (32 columns x 4 px). Hero 8 units tall fits a 2-row corridor; a 1-row corridor makes the hero stick on walls.
3. Data tables (`data name ... end`) can only be read from the bank that contains them; code that uses them must live in the same bank.
   Cross-bank: `gosub label bankN` / `goto label bankN`, and the callee ends with `return otherbank`.
   `drawscreen`, `on x goto` (same bank only) and `pfpixel` work from any bank.
4. `score` is BCD: it cannot be compared (`score >= 1000` assembles to an invalid `cmp #1000`). Keep your own counters.
5. Playfield text is a poor way to write words (32 columns, tall pixels). Use sprites, `score` digits or a custom font for titles.
6. Level loading (a `playfield:` + `pfcolors:` block, ~11 rows each) fits in one frame here.
7. Variables: a-z are free. **var0-var47 share RAM with the playfield** (var0 = $A4 = playfield row 0): writing them corrupts the screen. `pfread` also clobbers temp1/temp2. This prototype uses a-z. `rand` needs `set optimization inlinerand` (used).
8. ADS moves `game.bas.bin/.lst/.sym` into `bin/` after a successful build; delete `bin/` before running the headless tests against fresh files.

## Implications for stage 2 (RAY32 as an engine inside this ROM)
- RAY32's kernel owns the whole screen, so it cannot call `drawscreen`: the title/menus stay in bB banks and RAY32 is entered as a mode.
- RAY32 takes all 128 bytes of RAM; bB variables a-v live in the same space, so a mode switch must save/restore or share a small persistent block.
- Maps/sprites defined in `game.bas` must be readable from the RAY32 banks (see the Superchip RAM idea in the project notes).

9. Collision: the TIA flag lags one frame, so reverting on `collision(player0,playfield)` leaves the sprite stuck. Predict instead with `pfread` on the four sprite corners, one axis at a time (see `Blocked`).

## Limit found: `playercolors` disables missile0
With `set kernel_options playercolors` the kernel uses missile0x/missile0y as scratch, so the shot froze
(`shot_on=1`, x/y overwritten every frame). Fixed by dropping `playercolors` (hero is single-colour via COLUP0);
`player1colors` (enemy colour lines) is fine. Same fix applied in crypt_ray.
