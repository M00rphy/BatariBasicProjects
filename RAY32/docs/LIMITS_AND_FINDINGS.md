# Limits and measured findings

## Limits
| Limit | Value | Why | Workaround |
|---|---|---|---|
| RAM | all 128 bytes used; stack reaches $F7 | the kernel needs every byte | no bB variables while 3D runs; save in the mailbox (`SLOTS < 7`) |
| Enemies per level | 7 (6 with `r32 music3d`; `R32_SLOTS` lowers it) | RAM slots, data tables | fewer enemies buy mailbox bytes |
| Levels | 8 | table size in `bundle_ef.py` (`NL = 8`) | -- |
| Map size | 16 x 16 cells | one 256-byte page per map | smaller maps |
| Medkits | 3 per level | `medmask` bits / table of 3 | -- |
| Free ROM in banks 9-12 | ~10 bytes each | kernel + stubs fill them | keep game code in banks 1-8, 13-16 |
| ROM | 64K EF only (EF); 16K F6 for standalone | -- | `64kSC` does not fit: it reserves 256 bytes/bank and the ray banks (3,858 bytes) no longer fit |
| Enemy count 4 or 6 | (fixed in v0.2) | the ray banks only checked enemy slots 3-4 when a level had 5+ enemies and 5-6 when it had 7 | none needed; verified with a 4-enemy level |
| Enemy look | fixed by level/slot (enemy0/1/2) | CRIPTA legacy in the kernel | not yet data-driven |
| Callback | runs once per sweep; stack 8 bytes | design | keep it short and shallow |
| `playercolors` kernel option | steals missile0 (shots freeze) | the kernel uses missile0x/y as scratch | drop `playercolors` in the bB part |
| bB mailbox | overlaps playfield `var38-47` | bB shares var0-47 with the playfield | copy the mailbox out before `LoadLevel` |

## bB / DASM pitfalls
- `jmp (expr)` is an **indirect** jump in DASM; group with `[ ]` (`jmp [X & $FFFF]`).
- DASM rejects reverse ORG, so RAY32 is embedded via `asm` blocks inside banks 9-12, not as a manifest.
- A bB macro call with fewer args than referenced fails ("Not enough args"): the count must match.
- Very long macro lines crash `dasm.wasm` in the listing writer: keep generated lines short.
- `$bB` must be exported **in the same shell call** as the build, or a stale `.bin` is tested.
- `rem` lines at column 0 break bB (`ray32.py` indents them).
- bB data tables can only be read from their own bank; use `gosub/goto label bankN` across banks.
- `score` is BCD: it cannot be compared (`score >= 1000` is invalid); keep your own counters.
- bB sprites are stored upside down (first data line at the bottom); Y unit = 2 scanlines.
- A TIA collision flag lags a frame; predict with `pfread` instead.
- ADS moves the outputs into `bin/` after a build; delete `bin/` before testing fresh files headless.
- `Bad substitution` in the ADS script output is harmless.

## Measured
- 262 NTSC lines per frame in all 541 frames of the bB prototype and in the 3D engine; 28 sweeps/120 frames.
- bB prototype free bytes per bank 1-8 after build: 3128, 3783, 3593, 3586, 3715, 3728, 3903, 3672.

## Verification log (emulator, `prototype/cripta_3d`, with `r32 music3d` and `SLOTS = 6`)
- Medkit: standing on the kit at 50 health gives 85 (+35); the kit is marked used in `medmask`; a second visit heals nothing.
- Levels 1-3 load with 5, 6 and 3 enemies; end screens show "RIP" and "WIN"; every frame is 262 lines.
- Known cosmetic limit: the two letters of an end-screen word are drawn on alternating scanlines (player 0 on even lines,
  player 1 on odd lines), so the second letter sits one scanline lower. It is inherent to the kernel's line alternation; not fixed.
- PAL: see PAL.md (emulator only).
- Still not verified: real hardware, a real PAL TV, the 96x2 title (about 503 lines per frame) in Stella, audio of the `--full` template.

## Other batari Basic kernels (DPC+, multisprite)
| Kernel | Status |
|---|---|
| standard kernel, `set kernel_options` (pfcolors, ...) | works: this is what the examples use before jumping into the 3D |
| titlescreen kernel | works (examples/prototype `cripta_3d`) |
| **DPC+** | **not compatible, by design.** DPC+ is its own cartridge format (32K, DPC chip + ARM coprocessor, its own bank switching). RAY32 lives in a 64K EF cartridge (16 banks, hotspots `$1FE0`); a cartridge has one mapper, so the two cannot share a ROM. Checked: bB stops with `bank not supported` when a RAY32 project says `set kernel DPC+`. |
| **multisprite** | **not verified.** It is a different bB kernel with another RAM map. The toolchain used here could not assemble any multisprite or DPC+ program, not even a standalone one (or the existing `fnaf.bas`: "references to unknown symbols"), so the result of mixing it with RAY32 (it also failed with unknown symbols) says nothing about RAY32. Needs a toolchain that builds multisprite on its own first. |
Why a bB kernel can in principle coexist: the 3D engine replaces the screen kernel while it runs; your bB code only runs before it (title, intro)
and in the logic callback. What it cannot do is use the 128 bytes of RAM, which the 3D engine owns (see ARCHITECTURE.md).

## Ray time budget and distant walls
Rays are cast inside the blanking time (`WorkVBlank`, `WorkOverscan`). A ray checks the timer at every DDA step; when the time is
nearly gone it must stop. The first version stopped *long* rays by writing a fake "far silhouette" instead, which made the picture
depend on how much time the frame had left (music tick, sprite set-up, enemy logic): while standing still, the central rays (the
only ones recast in idle mode) alternated between the real wall and the fake one, so distant walls blinked. Now a ray is only abandoned when the timer is
below 12 (vblank) / 8 (overscan) ticks and recast from scratch on a later call (the old column stays on screen meanwhile).
**Abandoning rays at the old budget (15/10) starved the long ones; long rays that sample enemies then never
fitted and the game froze after a few kills (a ray stuck for 174 frames).** What makes every ray fit is a fixed distance bound: the
height table is 1 from `hit` 43 on, so rays stop at 43 instead of 60 and draw exactly the same picture with 30 % fewer steps.
`tests/emu/cripta_test.cjs` forces a full recast from every cell and heading and fails if a sweep takes 40 frames or more (slowest now 14, original 14). Thresholds tried: 15/10 starved 9 of 816 cases, 7 overran PAL frames to 314 lines, 12/8 fits both.
A game that supplies its own `raydata*.inc` must keep `R0Height`/`R1Height` equal to 1 from `hit` 43. Measured on `cripta_3d` level 1 with
music: 10 of 408 spot/heading pairs flickered before, none after. Cost: while walking and turning the engine completes sometimes a
couple of ray sweeps fewer per second (e.g. 12 vs 10 per second in a corridor turn); still 262 lines every frame.
The main bank (`b3`) has only 16 bytes left with `r32 music3d` (60 without the heading arrows): its sprite tables are `align 256`,
so adding more than the remaining bytes pushes them a whole page (a 44-byte table once cost 256 bytes). Put new tables at the end of `main.inc`.
