# CRYPT 3D -- RAY32 with the `ray32.py` front end

`game.r32` is the only file you edit. It is plain batari Basic plus a few `r32` blocks:

    r32 level            r32 sprite enemy1 far      r32 colors             r32 logic default
      map                  ..XXXX..                   walls  $9c $4c $6c   end
        ######             (8 rows; 'near' is        shade  $96 $46 $66
        #..#.#              derived if omitted)      sprites $2e $0e $1e
        ######           end                       end
      end
      enemy 3,1 hp 2
      medkit 4,1
    end

Build: `python3 ../../tools/ray32.py game.r32` writes `game.bas` and `ray32_*.asm` next to it; then compile
`game.bas` with batari Basic / Atari Dev Studio as usual (the bB compiler and libraries are untouched).

* 1-8 levels, maps up to 16x16 (`#` or 1-3 wall textures, `.` floor); up to 7 enemies per level.
* `r32 logic default` = move/shoot/medkits/chase/win/lose; or write your own BASIC in the block
  (see `tools/templates/logic_default.bas`), finishing with `goto R32Yield`.
* Your own code goes outside the blocks, in banks 1-8 and 13-16 (RAY32 uses 9-12). With no code at all the
  ROM boots straight into the 3D game.
