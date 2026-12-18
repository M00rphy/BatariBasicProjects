 includesfile ray32.inc
 rem ============================================================
 rem  RAY32 starter - press F5 in Atari Dev Studio.
 rem  Line 1 above selects the RAY32 raycasting kernel. Keep it first.
 rem  Do NOT use: set romsize, set kernel, drawscreen, playfield, score.
 rem
 rem  This code runs once per finished ray sweep (not once per frame).
 rem  It MUST end with: goto R32Yield
 rem
 rem  Built-in variables you can use directly: angle, px, py, level,
 rem  health, kills, status, castMode, joy0fire, joy0left, joy0right ...
 rem  (full list: ray32/layout.inc). Rename them if you like:
 rem ============================================================
 dim heading = angle
 dim cachemode = castMode
 rem --- turn with left/right (cachemode: 1 same, 2 left, 3 right) ---
 cachemode = 1
 if joy0left then heading = heading - 1 : cachemode = 2
 if !joy0right then facing
 heading = heading + 1
 if cachemode = 2 then cachemode = 1 : goto facing
 cachemode = 3
facing
 heading = heading & 31
 rem --- move forward/back with up/down, with wall collision ---
 gosub R32Move
 rem --- your game logic goes here ---
 goto R32Yield
