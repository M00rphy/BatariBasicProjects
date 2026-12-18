# Level and sprite editor (`tools/level_editor.html`)

A single HTML file (no install, works offline in any browser) to draw levels and enemy/medkit sprites instead of typing them.

1. Open `tools/level_editor.html` in a browser.
2. **Open game.r32** and pick your project's file (or start from the empty level it shows).
3. Draw: choose a tool on the left (floor, wall 1/2/3, enemy, medkit, erase) and click or drag on the map.
   Enemies take the `hp` and `look` values shown under the tools. Levels can be added, deleted and reordered (1-8);
   the map can be 3x3 up to 16x16 cells.
4. Sprites: pick `enemy0|enemy1|enemy2|medkit` `far|near` and click pixels (far = 8 rows, near = 16 rows).
   Sprites left empty are not written, so the engine's default art stays.
5. **Save game.r32** downloads the whole file: the levels and sprites you edited replace the old `r32 level` / `r32 sprite`
   blocks (at the place of the first one); the rest of the file (your bB code, `r32 colors`, `r32 text`, `r32 music`, logic) is kept.
   **Copy r32 blocks** copies only the level and sprite blocks, to paste into a file yourself.

Rules it warns about (orange text): a floor cell on the map border (rays could leave the map); the player always starts at cell 1,1 (blue `P`), which must be floor; enemies must stand on
floor; at most 7 enemies per level (6 if the file uses `r32 music3d`) and 3 medkits.
Wall numbers: `#` is wall type 1, `2` and `3` are the other two wall colours (see `r32 colors`).

Checked in a real headless Chrome with real mouse events (`tests/level_editor_browser_test.cjs`, 17 steps: drag-painting, tools, hp/look,
level add/move/delete, resize, sprite pixels, warnings) and by compiling the saved file. Also: opening `prototype/cripta_3d/game.r32` and saving gives the same file; an edited file (wall + enemy painted) compiles.
Small differences when saving: `look 0` is omitted (it is the default), and a comment placed between two sprite blocks
ends up after the sprite blocks. Not checked: editing with a touch screen; the editor does not read `r32 text` or colours.
