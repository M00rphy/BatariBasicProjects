# RAY32 documentation

RAY32 is a 3D raycasting engine for the Atari 2600 that you program in **batari Basic (bB)**. The engine ships no
game content: maps, enemies, sprites, colours and game rules all live in your project.

| Document | Read it to... |
|---|---|
| [GETTING_STARTED.md](GETTING_STARTED.md) | build and run your first 3D game in ten minutes |
| [TUTORIAL.md](TUTORIAL.md) | follow a complete, tested walk-through from an empty folder to your own game |
| [TITLESCREEN.md](TITLESCREEN.md) | make title-screen images from text or PNG without visualbB |
| [TESTING.md](TESTING.md) | run all the checks with one command |
| [PAL.md](PAL.md) | build for 50 Hz PAL televisions |
| [LEVEL_EDITOR.md](LEVEL_EDITOR.md) | draw levels and sprites in the browser instead of typing them |
| [MUSIC.md](MUSIC.md) | write songs (text, piano-roll editor or MIDI file) and play them on the Atari 2600 |
| [R32_LANGUAGE.md](R32_LANGUAGE.md) | write `game.r32` (levels, sprites, colours, logic) -- the friendly front end |
| [LOGIC_API.md](LOGIC_API.md) | write your own game rules in BASIC: variables, calls, status codes |
| [ARCHITECTURE.md](ARCHITECTURE.md) | understand banks, RAM, how RAY32 coexists with bB (and what the middleware generates) |
| [LIMITS_AND_FINDINGS.md](LIMITS_AND_FINDINGS.md) | know the hard limits and the bB/DASM pitfalls we measured |
| [STANDALONE_F6.md](STANDALONE_F6.md) | use the original 16K F6 kernel through `includesfile ray32.inc` |
| [CHANGELOG.md](CHANGELOG.md) | see what changed and why |

Two ways to use RAY32:

1. **64K EF + `ray32.py` (recommended, new)** -- the engine occupies banks 9-12 of a normal bB 64K ROM; banks 1-8 and
   13-16 are yours. You describe the game in `game.r32`; `tools/ray32.py` generates a normal `game.bas`.
2. **16K F6 standalone** -- the original kernel selected with `includesfile ray32.inc`; the whole ROM is the 3D game.

In both cases the bB compiler, postprocessor and libraries are **unmodified**.
