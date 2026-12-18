# Architecture

## What runs where
RAY32 targets the standard bB **64K EF** ROM (16 banks of 4 KB). The engine is embedded in **banks 9-12**; banks 1-8
and 13-16 belong to your bB game. Banks are switched by reading the EF hotspots `$1FE0 + bank - 1`.

```
 bB bank   1   2   3   4   5   6   7   8 | 9      10      11            12                 | 13  14  15  16
           [ your bB game (main loop, ...)] [rays0-15][rays16-31][callback+game][supervisor+render] [ free for the game ]
```

| Bank | Content (generated file) |
|---|---|
| 9 | `ray32_common.asm` (layout, macros) + `ray32_b0.asm`: ray casting, rays 0-15 (+ level tables, sprites) |
| 10 | `ray32_b1.asm`: rays 16-31 |
| 11 | your BASIC callback (`R32_UserCallback`) first, then `ray32_b2.asm`: game logic (`R32Move`, `R32Chase`, init, ray shifting, radar, level data) |
| 12 | `R32Start` + `ray32_b3.asm`: frame supervisor, renderer (walls, sprites, HUD), RESET handling |

Free ROM in banks 9-12 is only about 10 bytes each (see [LIMITS_AND_FINDINGS.md](LIMITS_AND_FINDINGS.md)).

## Frame structure
32 rays, **262-line NTSC frames** (measured identical to the standalone kernel: 28 sweeps per 120 frames). A "sweep" is one
complete set of 32 rays spread over several frames; the callback runs when a sweep completes.

## Why asm blocks
bB always emits 16 banks, and DASM refuses to overwrite them from a manifest ("Origin Reverse-indexed"), so RAY32 cannot
be injected through `includesfile`. Instead each engine section is inserted *inside* a bank with a plain asm block:
```basic
 bank 9
 asm
 include "ray32_b0.asm"
end
```
The bB compiler, postprocessor and libraries stay unmodified.

## The generator pipeline
```
game.r32 --(tools/ray32.py)--> game.bas  (+ calls tools/bundle_ef.py)--> ray32_common.asm, ray32_b0..b3.asm
game.bas + ray32_*.asm --(unmodified bB / DASM)--> game.bas.bin (64K)
```
**`tools/ray32.py`** parses `game.r32` (`r32 level/sprite/colors/logic` blocks, [R32_LANGUAGE.md](R32_LANGUAGE.md)); everything
else is copied through as bB. It validates (1-8 levels, map <= 16x16, <= 7 enemies, floor cells for enemies/medkits),
prepends `set romsize 64k` if missing, fills unused banks 2-8 with `rem` placeholders, appends `goto R32Start bank12`
if you did not, rejects your own use of banks 9-12, and writes `game.bas`: your code, then banks 9-12 with level macros
(`R32_L0..`), asset macros, the callback and the includes. Then it runs `bundle_ef.py` in the same directory.

**`tools/bundle_ef.py`** turns the kernel sources in `kernel/ray32/` into four bank files:
- inlines every `include`, and for custom levels replaces the default data with loops over your `R32_Lk` macros, run once
  per table (map pages `align 256`, enemy/HP/medkit lists, radar windows);
- **prefixes every RAY32 symbol with `R32_`** (hardware registers excluded; dotted `.R32Move`-style aliases keep their names),
  so nothing collides with bB labels or `dim` aliases; API labels `R32Move`, `R32CollectMed`, `R32Chase`, `R32Yield`
  stay callable from BASIC;
- replaces the final `jmp game` with `jmp R32_UserCallback`;
- adds per-bank **stubs at `$1F90`** (below bB's own stub at `$1FBC`): each is `lda hotspot` + `jmp [target]`, using hotspots
  `$1FE8-$1FEB` for banks 9-12. Entries: ray bank 0, ray bank 1, game (`GEntry`), main-return, reset, radar;
- optional `R32_EXIT`: SELECT jumps to `R32_ExitHook` (used by the 2D<->3D integration test only);
- emits macros (`R32_ROW`, `R32_ENEMY`, `R32_MED`, `R32_PAGE/AT/PAGEEND`) with error messages (too many enemies, sprite page overflow).

## RAM map
128 bytes, no Superchip. Stack lives at $F8-$FF.

| Address | Name(s) | Address | Name(s) |
|---|---|---|---|
| $80-$89 | r0 | $de | s0size |
| $8A-$93 | r1 | $df | s1x |
| $94-$9D | r2 | $e0 | s1top |
| $9E-$A7 | r3 | $e1 | s1size |
| $A8-$AB | ColorsData | $e2 | status |
| $AC-$BB | RayHeights (16) | $e3 | flash |
| $BC | px | $e4 | stagecount |
| $BD | py | $e5-$ea | tx ty dx dy stepx stepy (temporaries) |
| $BE | angle | $eb | cell |
| $BF | level | $ec-$f2 | hit tmp mask inv height row band |
| $C0 | health | $f3-$f4 | ptr |
| $C1 | kills | $f5-$f6 | ptr2 |
| $C2 | tick | $f7 | paircount |
| $C3 | cooldown | $f8-$ff | stack |
| $C4 + ... | enemy[SLOTS], ehp[SLOTS], mail (see below) | $d3-$da | ray sweeps target tdist tray medtarget mdist mray |
| $D2 | medmask | $db-$dd | s0kind s0x castMode |

(Default `SLOTS = 7`: `enemy` $C4-$CA, `ehp` $CB-$D1. Exact addresses: `kernel/ray32/layout.inc`.)

## SLOTS and the mailbox
`SLOTS` is the number of enemy slots per level (default 7; in the EF build `R32_SLOTS`). `MAILSIZE = 14 - 2*SLOTS`.
Each slot below 7 frees 2 bytes, which become a **mailbox** `mail..mail+MAILSIZE-1` (`R32_mail0..7`) placed after `ehp`.
It survives the 3D Reset, so a host game can park state there. With the default 7 there is no mailbox and the ROM is
byte-identical to the standalone kernel.
- `mail0` bits 0-2 = start level in 3D (used by the hybrid prototype).
- If `MAILSIZE >= 8` (`SLOTS <= 3`): at `GInit`, if `mail+4` (px) is non-zero and that cell is floor, the hero's pose is
  restored from `mail+4..7` = px, py, angle, health (health restored only if non-zero); then `mail+4` is cleared. This was built for
  2D/3D continuity (see CHANGELOG); it is optional and not the project's goal.
- Constraint: a level may have at most `SLOTS` enemies (the `R32_ENEMY` macro errors out otherwise).

The bB variables `var38..var47` overlap the bB playfield RAM; if you use a mailbox from bB copy it out before loading a level.

## Prototypes
- `prototype/cripta_3d`: the one remaining example project, built with `ray32.py`.
- The 2D bB game (`crypt_bb`) and the hand-written hybrid (`crypt_ray`) used to discover the limits were removed from the tree; they remain in git history (commits `85b140b` .. `27bf61c`) and their findings are in `LIMITS_AND_FINDINGS.md`.
- `prototype/cripta_3d`: the 3D-only game built with `ray32.py` from `game.r32`.

## Music inside the 3D (`r32 music3d`)
Enabled by `R32_MUSIC = 1` (written by ray32.py together with `R32_SLOTS = 6`). `bundle_ef.py` patches the main bank (bank 12):
- right after `sta TIM64T` of the vertical blank, `jsr R32_MusicTick` (inside the timed region: it only eats ray-casting time);
- `MQuiet` (end of overscan) calls `R32_MVoice0` instead of silencing `AUDV0`, so the song keeps voice 0 once a shot ends;
- `ray32_music.asm` (data + player, generated by `r32music.grid_asm`) is included before the bank-switch stubs.
State: `mail+1` = step index, `mail` bits 3-5 = frames left in the step, bit 6 = first frame of the step (re-strike gap), bits 0-2 = start level.
`R32Start` calls `R32_MusicInit` (index = $FF). Data: `R32_MData0/1` = one byte per step and voice (`tone<<6 | tie<<5 | AUDF`).
