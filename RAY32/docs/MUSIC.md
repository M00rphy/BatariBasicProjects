# Music for the Atari 2600 (without visualbB)

Three tools, one text format. Everything runs on Linux, macOS and Windows with Python 3 (the editor needs only a browser).

| Tool | What it does |
|---|---|
| `tools/music_editor.html` | piano-roll editor: click to compose, play it back, save a `.r32m` song |
| `tools/r32music.py` | `.r32m` song **or a real MIDI file** -> batari Basic code (player + data) |
| `r32 music` in `game.r32` | puts that code in your game directly (see below) |

## The TIA's limits (why songs are simple)
- Two voices, one note each, plus whatever else uses the same registers (RAY32's gunshots use voice 0).
- Pitch is a table of only 32 values per tone, so high notes are coarse: `r32music` picks the best tone and value for
  every note and reports how many are more than 35 cents out of tune (the editor outlines those notes in red).
- Tones (AUDC): 4 pure, 12 pure but lower, 1 buzzy, 6 pure buzzy, 7 reedy, 14 electronic. `auto` picks 4 or 12 per note.
  Voices that do not fit the range are moved by whole octaves; the tool says so.
- Music costs 7 bytes per step with two voices (4 with one voice) and a few hundred bytes of player code. With `sdata`
  (the default) a song can fill a bank; with `--data` it is limited to 255 bytes.
- Two ways to play music: from **your own bB code** (title screen, intro: `r32 music`) and **inside the 3D game**
  (`r32 music3d`, see below). They are independent: a game can have a title theme and a different 3D song.
- A MIDI file is reduced to two voices: with several tracks the highest track is the melody and the lowest the bass;
  with one track the top note is the melody and the lowest of the simultaneous notes the bass. Drums are dropped.
  A full orchestral piece will not survive this -- pick a simple tune and use `--max-seconds`.

## Text songs (`.r32m`)
```
tempo 120              quarter notes per minute
tone0 auto             4 12 1 6 7 14 or auto
tone1 12
vol0 8                 0-15
vol1 5
v0: E5/4 E5/4 F5/4 G5/2 r/4        melody: NOTE/length, '.' dotted, r = rest, C4 = middle C
v1: C3/2 G3/2                      bass; also  C5*12 = exactly 12 frames
```
Lengths: `/1` whole, `/2` half, `/4` quarter, `/8` eighth, `/16` sixteenth; a length is remembered for the next notes.

## From a MIDI file
```
python3 tools/r32music.py tune.mid --info                 list the tracks
python3 tools/r32music.py tune.mid --melody 1 --bass 2    choose tracks (numbers from --info)
python3 tools/r32music.py tune.mid --to-text              write tune.r32m to edit by hand or in the editor
python3 tools/r32music.py tune.mid                        write tune.music.bas
```
To get a **clean loop out of a long MIDI** (the 3D player holds at most ~34 s), cut a window at musical boundaries and, if one
instrument plays both a riff and a lead, split it by pitch:
```
python3 tools/r32music.py e1m1.mid --melody 0 --split E4 --start 4.559 --end 22.99 --to-text
```
`--start/--end` are seconds of the file (find phrase boundaries with long notes or `--info`); `--split E4` sends notes below E4 to
voice 0 and the rest to voice 1. The `cripta_3d` song `music/e1m1.r32m` was made this way from the real E1M1 MIDI (guitar track,
4 phrases of the riff, lead entering at the end, 18 s at 5 frames per step).
Useful options: `--voices 1`, `--max-seconds 30`, `--tempo-scale 1.2` (slower > 1), `--pal`, `--no-shift`, `--play preview.wav`.

## In your game
In `game.r32`, outside any `r32` block, call the player from your own bB code (title screen, intro):
```
 gosub ThemeInit
TitleLoop
 gosub titledrawscreen bank2
 gosub ThemeTick          rem once per frame
 if joy0fire then goto StartGame
 goto TitleLoop
StartGame
 gosub ThemeStop          rem silence before the 3D game starts
 goto R32Start bank12

r32 music Theme music/theme.r32m          rem generates ThemeInit / ThemeTick / ThemeStop + the data
```
`r32 music Name file [mono] [noloop] [data] [var q]`: the file may be `.r32m` or `.mid` (path relative to `game.r32`).
`var q` changes the variable used as the note timer (default `a`); `sdata` also uses `x` and `y`.
The generated block must be in the same bank as the code that calls it (bank 1 for a normal game).
Without `ray32.py`, `r32music.py` writes `<song>.music.bas` that you paste into any batari Basic program.
The `cripta_3d` example plays `music/cripta_theme.r32m` on its title screen and the E1M1 approximation (`music/e1m1_approx.r32m`) in the 3D game.

## Music inside the 3D game (`r32 music3d`)
```
r32 music3d music/e1m1_approx.r32m           rem or a .mid file
r32 music3d music/theme.r32m step 6          rem optional: frames per step (3-8); default = best fit
```
One line in `game.r32`; the engine plays the song by itself once per frame while the 3D runs (title screen and 3D can
have different songs). Gunshots and the other sounds your logic makes on voice 0 (`R32_flash`) take that voice for
their duration and the music takes it back afterwards; voice 1 is always the music's.

What it costs and its limits (this is a different, tighter player than the bB one):
- **RAM:** the engine has no free bytes, so the player lives in the mailbox: `r32 music3d` sets `SLOTS = 6`, i.e. **at most
  6 enemies per level** (ray32.py checks it). It uses `mail+1` (step number) and the upper bits of `mail` (frame timer);
  the lower 3 bits of `mail` are still the start level. Do not use `R32_mail1` for your own data in a game with 3D music.
- **ROM:** 2 bytes per step + about 150 bytes of code, in the engine's main bank (bank 12), which has about 650 bytes
  free: up to roughly 250 steps. Songs are quantised to a fixed grid (**step** = 3-8 frames; 255 steps at most, so 16-34
  s). Notes start and end on steps, so very fast or swung passages get rounded.
- **Tones:** up to 3 different tones per voice. A new note is re-struck with a one-frame gap; notes tied across steps are not.
- **Time:** about 100 cycles per frame, taken from the engine's ray-casting budget; the frame stays at 262 lines.
- The music keeps running through the end screens and the console's RESET (it does not restart).
Verified in the emulator on `prototype/cripta_3d`: the register log shows the expected notes every step, frames stay at 262
lines, and a gunshot overrides voice 0 for its 2 frames and the song resumes. Not verified: sound on hardware or in
Stella's audio with this player (the bB player was checked in Stella by recording its audio).

## How it was checked
- The player generated by `r32music.py` was compiled with batari Basic together with the title-screen kernel and run in the
  emulator; the TIA registers (volume, tone, frequency of both voices) were logged every frame: every note starts on the
  right frame, repeated notes are re-struck, the song loops, FIRE silences it, and the title and the 3D frames stay at
  262 lines.
- The piano-roll editor was driven with real mouse clicks in headless Chrome (`tests/music_editor_browser_test.cjs`, 10 steps: add, remove, replace,
  both voices, tempo/bars/tone, text round trip, play/stop); the sound itself was not heard.
- The editor's saved text compiles to the same events as the original song, and adding, removing and replacing notes
  behave as described.
- The format of the original visualbB music editor (`v,c,f` per voice and a duration per step, 255 as end marker) was
  taken from running that editor under wine; its note labels differ slightly from the formula used here
  (frequency = 31440 / divider / (AUDF+1)), so a few notes may be tuned differently from visualbB.
- Not verified: how it sounds on a real console or in Stella's audio (only register values were checked), the WAV
  preview and the editor's WebAudio playback are approximations of the TIA's timbre.
