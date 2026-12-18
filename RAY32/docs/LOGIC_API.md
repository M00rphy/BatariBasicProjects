# Writing game rules in BASIC (the logic callback)

RAY32 draws the world; **you** decide what happens in it. The rules are a plain batari Basic routine (the *callback*)
that the engine runs **once per completed ray sweep** (32 rays; not once per video frame). In `game.r32` it is the
body of an `r32 logic ... end` block ([R32_LANGUAGE.md](R32_LANGUAGE.md)); `r32 logic default` inserts the stock rules
([`tools/templates/logic_default.bas`](../tools/templates/logic_default.bas)).

In the 64K EF build the callback is placed in bank 11 right after the label `R32_UserCallback`.
All engine variables carry the prefix `R32_` (e.g. `R32_health`). In the standalone F6 build ([STANDALONE_F6.md](STANDALONE_F6.md))
the same variables have plain names (`health`, `angle`...).

## The rules of the callback
1. It **must end with `goto R32Yield`** -- never `gosub`. Yield resets the ray index and returns to the frame supervisor.
   Forgetting it freezes or restarts the game.
2. You may `gosub` the engine helpers below, but keep nesting shallow: the whole 6502 stack is 8 bytes ($F8-$FF).
3. Only plain bB is available: assignments, `if/then`, `goto`, 8-bit arithmetic, `&`, AUDx registers, `joy0left/right/up/down/fire`,
   `switch*`. **Not available**: `drawscreen`, `playfield`, `pfpixel`, `score`, `player0:` sprite data, `set kernel...`.
   The screen is owned by the RAY32 kernel; sprites/colours are defined in `r32 sprite` / `r32 colors`.
4. Labels must be unique and should be prefixed (the default uses `R32L...`). Do not put `rem` at column 0 inside a block
   written by hand in generated code (`ray32.py` indents them for you).
5. All values are 8-bit (0-255). `R32_health = R32_health - 2` underflows; test first, as the default rules do.
6. No bB variable (`a`-`z`) is safe here: RAY32 uses all 128 bytes of RAM ([ARCHITECTURE.md](ARCHITECTURE.md)). Use the
   engine variables (e.g. `R32_tmp` may be used as scratch inside your callback, but `gosub R32Move` overwrites it; `R32CollectMed` does not, which is why the default rules save `R32_tmp` right before calling it) or a mailbox ([ARCHITECTURE.md](ARCHITECTURE.md#slots-and-the-mailbox)).

## Engine calls
| Call | Behaviour |
|---|---|
| `gosub R32Move` | Reads the joystick (up = forward, down = backward along `angle`), tests walls and live enemies one axis at a time, updates `px/py`, sets `castMode = 0` if the hero moved, and leaves the hero's cell in `cell` (`(py & $F0) \| (px >> 4)`). Does **not** turn; turning is yours. |
| `gosub R32CollectMed` | Looks at `cell`; if a medkit of this level sits there and its bit is clear in `medmask`, sets the bit. You detect pickup by comparing `medmask` before/after and apply the effect yourself. |
| `gosub R32Chase` | Moves enemy number `target` one grid step towards `cell` (X first, then Y), if the destination is free. Call it only with a valid, living `target`. |
| `goto R32Yield` | End of callback (see above). If `castMode` is 2/3 it also shifts the cached rays before the next sweep. |

## Variables
Memory addresses are in the [RAM map](ARCHITECTURE.md#ram-map). Meaning:

| Variable | Meaning | You may write it? |
|---|---|---|
| `px`, `py` | Hero position in engine units; 16 units = one map cell. Start is (24,24) = cell (1,1). | yes (use `R32Move` normally) |
| `angle` | Heading 0-31 (32 steps = 360 deg; 0 = east, 8 = south in the map's y-down layout, 16 = west). Mask with `& 31`. | yes |
| `level` | Current level index, 0-based. | yes (see level change) |
| `health` | Hero health; the HUD indexes a table with it, so keep it 0-100. | yes |
| `kills` | Kills this level; the engine resets it on init. | yes |
| `stagecount` | Number of enemies in this level (set at init from the level data). Win condition in the default rules: `kills = stagecount`. | read |
| `tick` | Sweep counter, incremented every sweep while status = 0. Use `tick & N` for cadences. | read |
| `cooldown`, `flash` | Free for rules. `flash` > 0 draws the muzzle flash and is decremented by the engine every frame. | yes |
| `enemy[0..SLOTS-1]` | Enemy cells, byte = `x \| (y << 4)`. | yes (R32Chase writes it) |
| `ehp[0..SLOTS-1]` | Enemy hit points; 0 = dead. | yes |
| `medmask` | Bit n set = medkit n of this level already taken. | via `R32CollectMed` |
| `target` | Index of the nearest visible enemy this sweep, `255` = none. | read |
| `tdist`, `tray` | Distance (smaller = closer, 255 = none) and ray number (0-31, 16 = centre) of that enemy. The default rules hit only if `tray` is 11-20. | read |
| `medtarget`, `mdist`, `mray` | Same for the nearest visible medkit. | read |
| `castMode` | How the next sweep reuses cached rays: **0** recast all 32, **1** idle (nothing changed), **2** turned left, **3** turned right. | yes |
| `status` | **0** running, **1** (re)initialise level, **2** dead, **3** victory. (4 is reserved in the comments, unused.) | yes |
| `s0size`, `s0x`, `s0kind` | Enemy sprite for rendering: size 0 hidden / 1 far / 2 near. The engine fills them from `target` before the callback; set `s0size = 0` to hide it (e.g. on kill). `s0kind` (0-2) is chosen by the engine from level/slot (legacy, see [LIMITS_AND_FINDINGS.md](LIMITS_AND_FINDINGS.md)). | `s0size` yes |
| `s1size`, `s1x`, `s1top` | Same for the medkit sprite. Set `s1size = 0` after pickup. | `s1size` yes |
| `sweeps` | Total sweeps since reset. | read |
| `ray` and the rest (`tx ty dx dy stepx stepy cell hit tmp mask inv height row band ptr ptr2 paircount`) | Engine temporaries and cache data. `cell` is valid after `R32Move`; `hit`/`tx`/`ty` are clobbered by helpers. | no |
| `r0..r3`, `ColorsData`, `RayHeights` | Cached ray results. Never write. | no |

Console **RESET** (checked by the supervisor) sets `level = 0`, `status = 1`.

### Status flow
`status = 1` -> engine runs `GInit`: hero to (24,24) facing east, `health = 100`, counters cleared, enemies and HP loaded
from the level, then `status = 0` and play begins. When `status` is 2 or 3 the engine shows the end screen and no longer
calls your callback with rules running -- set it and jump to the finish.

## Changing level
```basic
 R32_level = R32_level + 1
 R32_castMode = 0
 R32_status = 1
 goto R32Yield
```
Verified in the CRYPT demo (killing the last enemy loads level 1). On the last level set `R32_status = 3` instead.

## Sound
Channel 0 only: write `AUDC0`, `AUDF0`, `AUDV0` (bB names). The default fires a shot with `AUDC0=8, AUDF0=5, AUDV0=8` and
silences with `AUDV0 = 0` on game over. The kernel does not time sounds for you: `AUDV0 = 0` when you want silence
(the default rules only silence the channel at game over; whether the engine itself mutes it earlier is unverified).

## Medkit pickup pattern
```basic
 R32_tmp = R32_medmask
 gosub R32CollectMed
 if R32_medmask = R32_tmp then goto R32LNoMed   ; nothing picked up
 R32_health = R32_health + 35
 if R32_health > 100 then R32_health = 100
 R32_s1size = 0                                 ; hide the medkit sprite
R32LNoMed
```

## The default rules, annotated
| Block (label) | What it does |
|---|---|
| top | If `cooldown > 0` count down and skip shooting. If fire pressed: `cooldown = 3`, `flash = 3`, shot sound. A hit needs `target <> 255`, `tray` in 11..20 (centred), and `ehp[target] > 0`; then `ehp -= 1`. At 0 HP: `kills += 1`, hide enemy; when `kills = stagecount`, next level or (`level = last`) victory. |
| `R32LMove` | `castMode = 1`; left: `angle -= 1`, mode 2; right: `angle += 1`, mode 3 (both pressed cancel to mode 1). `angle & 31`, then `gosub R32Move`. |
| medkit | Pattern above (skipped at full health). |
| `R32LChase` | Only the target acts: if `tdist < 12` it bites every other sweep (`tick & 1`), health -2, death at 0 (`status = 2`); otherwise every 8th sweep `gosub R32Chase`. |
| `R32LVictory/GameOver` | Set status, hide sprites, silence. |
| `R32LFinish` | `goto R32Yield`. |

Copy the file as a starting point: it is ordinary BASIC, with `@LAST@` replaced by the last level index by `ray32.py`.
