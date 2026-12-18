# RAY32 hybrid API (draft, v0.2) -- what a game.bas author uses

Everything below is written in `game.bas`; the engine ships no content. A friendlier front end
(no `asm` blocks) is planned as a pre-build tool (phase 4).

## 1. Content (asm block in bank 9, before `include "ray32_common.asm"`)
| Setting / macro | Meaning |
|---|---|
| `R32_CUSTOM_LEVELS = 1`, `R32_NLEVELS = n` (<= 8) | levels come from `R32_L0 .. R32_L(n-1)` |
| `R32_SLOTS = n` (<= 7) | max enemies per level; frees `2*(7-n)` bytes of mailbox |
| `R32_MAPW SET w` | real map width (radar edge) |
| `R32_ROW c0..c15` | one map row, exactly 16 cells; 0 floor, 1-3 wall textures; <= 16 rows |
| `R32_ENEMY x,y,hp` / `R32_MED x,y` | enemy / medkit cell |
| `R32_CUSTOM_ASSETS = 1` + `R32_SPRITES`, `R32_WALLCOLORS`, `R32_WALLDARKS`, `R32_SPRITECOLORS` | sprites (`R32_PAGE/R32_AT/R32_PAGEEND`) and per-level palette |

## 2. 3D game logic (BASIC in bank 11, label `R32_UserCallback`, runs once per ray sweep)
Variables (all prefixed `R32_`): `angle, px, py, level, health, kills, stagecount, tick, cooldown, flash, status,
castMode, target, tray, tdist, ehp[], medmask, s0size, s1size`.
Calls: `gosub R32Move` (collision-aware movement), `gosub R32CollectMed`, `gosub R32Chase`, and finish with `goto R32Yield`.
Level change = set `R32_level`, `R32_status = 1`, `R32_castMode = 0` (verified: killing the last enemy loads level 1).
`R32_status`: 0 running, 1 (re)initialise, 2 dead, 3 victory.

## 3. (Superseded) Switching 2D <-> 3D
**Current behaviour: the ROM boots straight into 3D (`goto R3DBoot bank12`) and the TV TYPE switch does nothing.** The 2D<->3D switch is available again by defining `R32_EXIT` and re-adding `if switchbw then goto R3DEnter bank12` to the 2D loop; it is kept only as an integration test.

Original notes:
- **B/W = 3D, Color = 2D**, flippable at any time while playing. The bB loop does `if switchbw then goto R3DEnter bank12`;
  the engine leaves 3D when the switch reads Color (it jumps to `R32_ExitHook` -> `goto __Resume bank1`).
- `R3DEnter` parks lives/level/keys/score in the mailbox `R32_mail0..` (`R32_MAILSIZE` bytes, survives the 3D reset;
  `R32_mail0` bits 0-2 = 3D start level). `__Resume` clears RAM, restores bB defaults and the mailbox values, restarts the level.
- **Continuity** (needs `R32_SLOTS <= 3`, i.e. an 8-byte mailbox): the hero keeps their place. `mail4..7` carry the pose:
  2D->3D `px = x+8`, `py = 24 + 2*(y-20)`, `angle = facing*16`, `health = lives-155`; 3D->2D the exit hook snaps `py` to
  the nearest of the 3 corridors, `x = px-8` (clamped), facing from the angle, `lives = health+155` (health < 6 = game over).
  The kernel validates the 3D cell (falls back to the spawn if it is a wall) and clears `mail+4` once consumed.
- Gotcha: the mailbox lives in `var38..var47`, which bB shares with the playfield, so copy it out (`tx,ty,cell_t`) in
  `__Resume` BEFORE `LoadLevel` overwrites it.
- Not preserved: enemy state (2D has one foe, 3D has up to 3), pickups on the floor.

## 4. bB facilities that conflict (measured)
- `playercolors` kernel option steals missile0 (shots freeze). `64kSC` leaves no room for the ray banks.
- RAY32 uses all 128 bytes of RAM: bB variables must be saved in the mailbox and re-initialised on return.
