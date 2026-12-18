 includesfile ray32.inc
 rem RAY32 starter: a walkable test map with the built-in assets.
 dim heading = angle
 dim cachemode = castMode
 cachemode = 1
 if joy0left then heading = heading - 1 : cachemode = 2
 if !joy0right then facing
 heading = heading + 1
 if cachemode = 2 then cachemode = 1 : goto facing
 cachemode = 3
facing
 heading = heading & 31
 gosub R32Move
 goto R32Yield
