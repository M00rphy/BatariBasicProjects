 rem ================================================================
 rem  CRYPT RUNNER - batari Basic stage-1 prototype (64K EF, 16 banks)
 rem  Purpose: exercise every bB facility we will later combine with
 rem  RAY32: multibank code/data, animation, sound, title/menus,
 rem  playfield levels, enemies, lives, score.
 rem  (hybrid: banks 9-12 = RAY32 3D mode)
 rem  Bank map: 1 main loop | 2 title | 3-4 levels | 5 sprites
 rem            6 music+sfx | 7 enemies | 8 end screens
 rem ================================================================
 set kernel_options player1colors pfcolors
 set romsize 64k
 set tv ntsc
 set smartbranching on
 set optimization inlinerand

 rem ---- variables -------------------------------------------------
 dim tick = a
 dim state = b
 dim level = c
 dim anim = d
 dim facing = e
 dim keys = f
 dim mus_song = g
 dim mus_idx = h
 dim mus_timer = i
 dim sfx_type = j
 dim sfx_timer = k
 dim foe_hp = l
 dim foe_dir = m
 dim foe_kind = n
 dim shot_on = q
 dim flash = r
 dim wait = s
 dim door = t
 dim autowalk = v
 dim tx = w
 dim ty = x
 dim blk = y
 rem var0-var47 SHARE RAM WITH THE PLAYFIELD: never use them here.
 dim cell_l = o
 dim cell_r = p
 dim cell_t = u
 dim cell_b = z

 rem state: 0 title, 1 play, 2 game over, 3 win
__Init
 rem boots straight into the 3D engine (the 2D game below is only an integration test)
 goto R3DBoot bank12
 tick = 0 : state = 0 : level = 0 : keys = 0 : door = 0
 mus_song = 0 : mus_idx = 0 : mus_timer = 0
 sfx_type = 0 : sfx_timer = 0 : shot_on = 0
 lives = 192 : score = 0
 scorecolor = $1E
 gosub TitleScreen bank2

__NewLevel
 autowalk = 0 : REFP0 = 0 : facing = 0 : door = 0 : shot_on = 0 : missile0y = 200
 if level < 4 then gosub LoadLevelA bank3
 if level >= 4 then gosub LoadLevelB bank4
 ballheight = 6 : CTRLPF = $21
 mus_song = 1 : mus_idx = 0 : mus_timer = 0
 rem coming back from 3D: __Resume parked the hero pose in tx,ty,cell_t and set blk = 99
 if blk <> 99 then goto __NoPose
 player0x = tx : player0y = ty : facing = cell_t : REFP0 = 0
 if facing = 1 then REFP0 = 8
 blk = 0
__NoPose

__Game
 if switchselect then gosub PauseScreen bank8
 tick = tick + 1

 rem ---- input: predictive tile collision, one axis at a time ----
 rem (the TIA collision flag lags one frame behind, so reverting on it
 rem  leaves the hero touching the wall forever; pfread has no lag)
 tx = player0x : ty = player0y
 if joy0left then tx = player0x - 1 : facing = 1 : REFP0 = 8
 if joy0right then tx = player0x + 1 : facing = 0 : REFP0 = 0
 if tx <> player0x then gosub Blocked
 if tx <> player0x && blk = 0 then player0x = tx
 tx = player0x : ty = player0y
 if joy0up then ty = player0y - 1
 if joy0down then ty = player0y + 1
 if ty <> player0y then gosub Blocked
 if ty <> player0y && blk = 0 then player0y = ty
 if joy0fire && shot_on = 0 then gosub Shoot

 rem ---- shot (missile0) ------------------------------------------
 if shot_on = 0 then goto __NoShot
 if facing = 0 then missile0x = missile0x + 4 else missile0x = missile0x - 4
 if missile0x > 150 || missile0x < 14 then shot_on = 0 : missile0y = 200
 if collision(missile0,playfield) then shot_on = 0 : missile0y = 200
__NoShot

 rem ---- animation, enemies, sound -------------------------------
 gosub PlayerFrame bank5
 gosub EnemyAI bank7
 gosub MusicTick bank6

 rem ---- collisions -----------------------------------------------
 if collision(missile0,player1) then gosub FoeHit
 if collision(player0,player1) then gosub PlayerHit
 if collision(player0,ball) then gosub Pickup

 if lives < 160 then state = 2 : goto __End
 if keys >= 3 && door = 0 then door = 1 : pfpixel 31 4 off : pfpixel 31 5 off : sfx_type = 2 : sfx_timer = 20
 if door = 0 then goto __NoDoor
 if player0x < 134 then goto __NoDoor
 level = level + 1 : keys = 0
 if level & 1 && lives < 224 then lives = lives + 32
 if level >= 8 then state = 3 : goto __End
 goto __NewLevel
__NoDoor

 drawscreen
 goto __Game

__End
 gosub EndScreen bank8
 goto __Init

 rem back from 3D mode: RAY32 left bB state in its mailbox (R32_mail0..3)
__Resume
 asm
 sei
 cld
 ldx #$ff
 txs
R3DWaitSel
 lda SWCHB
 and #2
 beq R3DWaitSel
 lda #0
 ldx #$2c
R3DTia
 sta $00,x
 dex
 bpl R3DTia
 ; clear bB RAM like a cold start, but keep the mailbox
 ldx #(R32_mail - $80 - 1)
R3DClr1
 sta $80,x
 dex
 bpl R3DClr1
 ldx #$7f
R3DClr2
 sta $80,x
 dex
 cpx #(R32_mail - $80 + R32_MAILSIZE - 1)
 bne R3DClr2
 ; same defaults bB's cold start sets
 lda #8
 sta playfieldpos
 ldx #5
R3DScore
 lda #<scoretable
 sta scorepointers,x
 dex
 bpl R3DScore
 lda #1
 sta CTRLPF
 ora INTIM
 sta rand
 lda R32_mail0
 sta temp1
 lda R32_mail1
 sta lives
 lda R32_mail2
 sta score+1
 lda R32_mail3
 sta score+2
end
 level = temp1 / 32 : keys = temp1 / 8 & 3
 tick = 0 : state = 0 : sfx_type = 0 : sfx_timer = 0 : flash = 0 : wait = 0
 scorecolor = $1E
 rem the mailbox shares RAM with the playfield: copy the pose out before LoadLevel overwrites it
 tx = R32_mail4 : ty = R32_mail5 : cell_t = R32_mail6 : blk = 99
 goto __NewLevel

Blocked
 rem candidate sprite box (tx,ty), 8x8 units -> playfield cells (4 px x 8 units).
 rem NOTE: pfread clobbers temp1/temp2 internally, and var0-var47 alias the playfield.
 blk = 0
 cell_l = (tx - 16) / 4
 cell_r = (tx - 9) / 4
 cell_t = (ty - 8) / 8
 cell_b = (ty - 1) / 8
 if pfread(cell_l,cell_t) then blk = 1
 if pfread(cell_r,cell_t) then blk = 1
 if pfread(cell_l,cell_b) then blk = 1
 if pfread(cell_r,cell_b) then blk = 1
 return

Shoot
 shot_on = 1 : missile0y = player0y - 4 : missile0x = player0x + 4
 NUSIZ0 = $10
 sfx_type = 1 : sfx_timer = 6
 return

FoeHit
 shot_on = 0 : missile0y = 200
 if foe_hp > 0 then foe_hp = foe_hp - 1
 sfx_type = 3 : sfx_timer = 8
 score = score + 25
 if foe_hp = 0 then player1y = 200 : score = score + 100
 return

PlayerHit
 if flash > 0 then return
 lives = lives - 32
 flash = 60
 sfx_type = 4 : sfx_timer = 20
 player0x = 24 : player0y = 20
 return

Pickup
 keys = keys + 1
 score = score + 50
 sfx_type = 2 : sfx_timer = 12
 ballx = 30 + (rand & 63) + (rand & 31) : temp1 = rand & 3 : if temp1 = 3 then temp1 = 1
 bally = 20 + (temp1 * 24)
 return

 rem ================================================================
 bank 2
 rem  TITLE SCREEN: animated pfcolors, blinking prompt, music
TitleScreen
 mus_song = 0 : mus_idx = 0 : mus_timer = 0
 playfield:
 ......XXX.XX..X.X.XXX.XXX.......
 .......X...X.X.X.X.X.X..X.......
 .......X...XX...X..XXX..X.......
 .......X...X.X..X..X....X.......
 .......XXX.X.X..X..X....X.......
 ................................
 .....XX..X.X.XXX.XXX.XXX.XX.....
 ....X.X.X.X.X.X.X.X.X...X.X.....
 .....XX..X.X.X.X.X.X.XX..XX.....
 ....X.X.X.X.X.X.X.X.X...X.X.....
 ....X.X.XXX.X.X.X.X.XXX.X.X.....
end
 player0x = 20 : player0y = 48 : anim = 0 : facing = 0 : REFP0 = 0 : autowalk = 1
 player1y = 200 : missile0y = 200
 wait = 0
__TitleLoop
 tick = tick + 1
 COLUBK = $00
 pfcolors:
 $44
 $46
 $48
 $4A
 $4C
 $0E
 $9A
 $9C
 $9E
 $9C
 $9A
end
 if facing = 0 then player0x = player0x + 1 else player0x = player0x - 1
 if player0x > 136 then facing = 1 : REFP0 = 8
 if player0x < 22 then facing = 0 : REFP0 = 0
 gosub PlayerFrame bank5
 gosub MusicTick bank6
 if wait < 30 then wait = wait + 1 : goto __TitleDraw
 if joy0fire then return otherbank
__TitleDraw
 drawscreen
 goto __TitleLoop

 rem ================================================================
 bank 3
 rem  LEVELS 0-3 (generated by gen_levels.py)
LoadLevelA
 on level goto LoadLevel0 LoadLevel1 LoadLevel2 LoadLevel3
LoadLevel0
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X..............................X
 X..............................X
 XXXXXXX.....XXXXXXXXXXXX.....XXX
 X..............................X
 X..............................X
 XXXXXXX.....XXXXXXXXXX.....XXXXX
 X..............................X
 X..............................X
 XXXXXXXXXXXXXX.....X.....XXXXXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $80
 $82
 $84
 $86
 $88
 $8A
 $8C
 $8E
 $84
 $82
 $80
end
 player0x = 24 : player0y = 20
 ballx = 120 : bally = 68
 player1x = 130 : player1y = 20 : foe_hp = 3 : foe_kind = 0
 return otherbank
LoadLevel1
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X..............................X
 X..............................X
 XX.....XXXXXXXXXXX.....XXXXXXXXX
 X..............................X
 X..............................X
 XXXXX.....XXXXXX.....XXXXXXXXXXX
 X..............................X
 X..............................X
 XX.....XXXXXXXXXXXXXXXXX.....XXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $C0
 $C2
 $C4
 $C6
 $C8
 $CA
 $CC
 $CE
 $C4
 $C2
 $C0
end
 player0x = 24 : player0y = 20
 ballx = 60 : bally = 44
 player1x = 100 : player1y = 44 : foe_hp = 3 : foe_kind = 1
 return otherbank
LoadLevel2
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X..........X..........X........X
 X..............................X
 XXXXXXXXXXXXXX.....XX.....XXXXXX
 X..............................X
 X..............................X
 XXXXXXXXXXXXXX.....XXXXX.....XXX
 X.....X.....X..................X
 X..............................X
 XXXXXXXX.....XXXXXXXXX.....XXXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $30
 $32
 $34
 $36
 $38
 $3A
 $3C
 $3E
 $34
 $32
 $30
end
 player0x = 24 : player0y = 20
 ballx = 130 : bally = 68
 player1x = 110 : player1y = 20 : foe_hp = 4 : foe_kind = 0
 return otherbank
LoadLevel3
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X...........X........X.........X
 X..............................X
 XXXXXXXX..........XXXXXXXXXXXXXX
 X..............................X
 X..............................X
 X.....XXXX.....XXXXXXXXX.....XXX
 X..............................X
 X..............................X
 XXXX.....XXXXXXXX......XXXXXXXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $10
 $12
 $14
 $16
 $18
 $1A
 $1C
 $1E
 $14
 $12
 $10
end
 player0x = 24 : player0y = 20
 ballx = 40 : bally = 68
 player1x = 100 : player1y = 44 : foe_hp = 4 : foe_kind = 1
 return otherbank

 bank 4
 rem  LEVELS 4-7
LoadLevelB
 temp1 = level - 4
 on temp1 goto LoadLevel4 LoadLevel5 LoadLevel6 LoadLevel7
LoadLevel4
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X.....X.............X..X.......X
 X..............................X
 XXXXXXXXXXX........XXX.....XXXXX
 X......X....X.X................X
 X..............................X
 XXXXXXX.....X.....XX.....XXXXXXX
 X..............................X
 X..............................X
 XXXXX.....XXXXXXX........XXXXXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $60
 $62
 $64
 $66
 $68
 $6A
 $6C
 $6E
 $64
 $62
 $60
end
 player0x = 24 : player0y = 20
 ballx = 120 : bally = 44
 player1x = 90 : player1y = 68 : foe_hp = 5 : foe_kind = 0
 return otherbank
LoadLevel5
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X.......X.X............X.......X
 X..............................X
 XX.....XXXXXXXXXXX..........XXXX
 X.......X...X....X.............X
 X..............................X
 XXXX.....XX.....XX.....XXXXXXXXX
 X......X...........XX..........X
 X..............................X
 XX......XXXXXXXXXXX.....XXXXXXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $A0
 $A2
 $A4
 $A6
 $A8
 $AA
 $AC
 $AE
 $A4
 $A2
 $A0
end
 player0x = 24 : player0y = 20
 ballx = 80 : bally = 68
 player1x = 130 : player1y = 20 : foe_hp = 5 : foe_kind = 1
 return otherbank
LoadLevel6
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X.......X.X..XX................X
 X..............................X
 XXXXXXXXXXXX.....XXX........XXXX
 X......X..........X..XX........X
 X..............................X
 X.........XXXXXXXXX.....XXXXXXXX
 X......X...X.........X...X.....X
 X..............................X
 X......XXXXXXXXXXXXX........XXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $40
 $42
 $44
 $46
 $48
 $4A
 $4C
 $4E
 $44
 $42
 $40
end
 player0x = 24 : player0y = 20
 ballx = 110 : bally = 44
 player1x = 50 : player1y = 68 : foe_hp = 6 : foe_kind = 0
 return otherbank
LoadLevel7
 playfield:
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
 X..............................X
 X..............................X
 XX.................XXXXXXXXXXXXX
 X......XXX.X...................X
 X..............................X
 X.....XXXXXXXX.............XXXXX
 X.............X.X.X..X.........X
 X..............................X
 X...........XXX.....XXXXXXXXXXXX
 XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
end
 pfcolors:
 $20
 $22
 $24
 $26
 $28
 $2A
 $2C
 $2E
 $24
 $22
 $20
end
 player0x = 24 : player0y = 20
 ballx = 60 : bally = 20
 player1x = 120 : player1y = 44 : foe_hp = 6 : foe_kind = 1
 return otherbank

 bank 5
 rem  SPRITE ANIMATION: 4 walk frames for the hero, blink on damage,
 rem  2 frames for each of the two foe kinds.
PlayerFrame
 if flash > 0 then flash = flash - 1
 if flash & 4 then goto F_Blank
 temp1 = (tick / 4) & 3
 if autowalk = 0 && !joy0left && !joy0right && !joy0up && !joy0down then temp1 = 0
 on temp1 goto F0 F1 F2 F3
F0
 player0:
 %00100100
 %00111100
 %00011000
 %00111100
 %01111110
 %01011010
 %01111110
 %00111100
end
 COLUP0 = $0E
 goto FoeFrame
F1
 player0:
 %01000100
 %00111100
 %00011000
 %00111100
 %01111110
 %01011010
 %01111110
 %00111100
end
 COLUP0 = $0E
 goto FoeFrame
F2
 player0:
 %00011000
 %00011000
 %00011000
 %00111100
 %01111110
 %01011010
 %01111110
 %00111100
end
 COLUP0 = $0E
 goto FoeFrame
F3
 player0:
 %00100010
 %00111100
 %00011000
 %00111100
 %01111110
 %01011010
 %01111110
 %00111100
end
 COLUP0 = $0E
 goto FoeFrame
F_Blank
 player0:
 %00000000
 %00000000
 %00000000
 %00000000
 %00000000
 %00000000
 %00000000
 %00000000
end
FoeFrame
 temp2 = (foe_kind * 2) + ((tick / 16) & 1)
 on temp2 goto G0 G1 G2 G3
G0
 player1:
 %01010101
 %10101010
 %11111111
 %11111111
 %11111111
 %10111101
 %11111111
 %01111110
end
 player1color:
 $08
 $08
 $0A
 $0A
 $0A
 $0E
 $0A
 $0A
end
 return otherbank
G1
 player1:
 %10101010
 %01010101
 %11111111
 %11111111
 %11111111
 %10111101
 %11111111
 %01111110
end
 player1color:
 $08
 $08
 $0A
 $0A
 $0A
 $0E
 $0A
 $0A
end
 return otherbank
G2
 player1:
 %01100110
 %00100100
 %00111100
 %01111110
 %11111111
 %11011011
 %01111110
 %00111100
end
 player1color:
 $3A
 $3A
 $3C
 $3C
 $3E
 $44
 $3E
 $3E
end
 return otherbank
G3
 player1:
 %00100100
 %01000010
 %00111100
 %01111110
 %11111111
 %11011011
 %01111110
 %00111100
end
 player1color:
 $3A
 $3A
 $3C
 $3C
 $3E
 $44
 $3E
 $3E
end
 return otherbank

 bank 6
 rem  MUSIC + SFX DRIVER. Music on channel 1, effects on channel 0.
 rem  Songs are (AUDF, duration) pairs; 255 ends and loops.
MusicTick
 if mus_timer > 0 then mus_timer = mus_timer - 1 : goto Sfx
 on mus_song goto Song0 Song1
Song0
 temp3 = mus_idx + 1
 temp1 = tune0[mus_idx]
 temp2 = tune0[temp3]
 if temp1 = 255 then mus_idx = 0 : goto Song0
 AUDC1 = 4 : AUDF1 = temp1 : AUDV1 = 5
 mus_timer = temp2 : mus_idx = mus_idx + 2
 goto Sfx
Song1
 temp3 = mus_idx + 1
 temp1 = tune1[mus_idx]
 temp2 = tune1[temp3]
 if temp1 = 255 then mus_idx = 0 : goto Song1
 AUDC1 = 12 : AUDF1 = temp1 : AUDV1 = 6
 mus_timer = temp2 : mus_idx = mus_idx + 2
Sfx
 if sfx_timer = 0 then AUDV0 = 0 : return otherbank
 sfx_timer = sfx_timer - 1
 on sfx_type goto Sfx0 SfxShoot SfxPick SfxHit SfxDie
Sfx0
 AUDV0 = 0
 return otherbank
SfxShoot
 AUDC0 = 8 : AUDF0 = sfx_timer + 4 : AUDV0 = 8
 return otherbank
SfxPick
 AUDC0 = 12 : AUDF0 = 20 - sfx_timer : AUDV0 = 8
 return otherbank
SfxHit
 AUDC0 = 3 : AUDF0 = 6 + sfx_timer : AUDV0 = 9
 return otherbank
SfxDie
 AUDC0 = 7 : AUDF0 = 31 - sfx_timer : AUDV0 = 12
 return otherbank
 data tune0
 20, 24, 17, 24, 14, 24, 17, 24, 20, 24, 17, 24, 14, 48, 255, 0
end
 data tune1
 24, 8, 24, 8, 20, 8, 24, 8, 17, 16, 20, 8, 24, 8, 14, 16, 17, 16, 255, 0
end

 bank 7
 rem  ENEMY AI: kind 0 ghost chases through walls, kind 1 skull
 rem  patrols and bounces off the playfield.
EnemyAI
 if foe_hp = 0 then return otherbank
 if tick & 1 then return otherbank
 on foe_kind goto Chase Bounce
Chase
 if player1x < player0x then player1x = player1x + 1
 if player1x > player0x then player1x = player1x - 1
 if player1y < player0y then player1y = player1y + 1
 if player1y > player0y then player1y = player1y - 1
 return otherbank
Bounce
 if foe_dir = 0 then player1x = player1x + 1 else player1x = player1x - 1
 if collision(player1,playfield) then foe_dir = 1 - foe_dir
 if tick & 7 = 0 then goto BounceY
 return otherbank
BounceY
 if player1y < player0y then player1y = player1y + 1
 if player1y > player0y then player1y = player1y - 1
 return otherbank

 bank 8
 rem  END SCREENS: game over / victory
EndScreen
 AUDV0 = 0 : AUDV1 = 0
 wait = 0
 if state = 3 then goto WinScreen
 playfield:
 ................................
 ..XXX..XX..X...X.XXX............
 ..X....X.X.XX.XX.X..............
 ..X.XX.XXX.X.X.X.XX.............
 ..X..X.X.X.X...X.X..............
 ..XXX..X.X.X...X.XXX............
 ................................
 ..XXX.X.X.XXX.XX................
 ..X.X.X.X.X...X.X...............
 ..X.X.X.X.XX..XX................
 ................................
end
 goto EndLoop
WinScreen
 playfield:
 ................................
 ..X...X.XXX.X...X...............
 ...X.X..X.X.XX..X...............
 ....X...X.X.X.X.X...............
 ....X...X.X.X..XX...............
 ....X...XXX.X...X...............
 ................................
 ..X...X.XXX.X.X.X.X.............
 ..X...X..X..XX..X.X.............
 ..X.X.X..X..X.X.X.X.............
 ...X.X..XXX.X..XX.X.............
end
EndLoop
 tick = tick + 1
 if tick & 8 then goto EndColorsA
 pfcolors:
 $44
 $46
 $48
 $4A
 $4C
 $4E
 $0E
 $9A
 $9C
 $9E
 $0E
end
 goto EndDraw
EndColorsA
 pfcolors:
 $64
 $66
 $68
 $6A
 $6C
 $6E
 $0E
 $BA
 $BC
 $BE
 $0E
end
EndDraw
 if wait < 90 then wait = wait + 1
 if wait >= 90 && joy0fire then return otherbank
 drawscreen
 goto EndLoop
PauseScreen
 AUDV0 = 0 : AUDV1 = 0
 playfield:
 ................................
 ................................
 ....XXX.XXX.X.X.XXX.XXX.XXX.....
 ....X.X.X.X.X.X.X...X...X..X....
 ....XXX.XXX.X.X.XXX.XXX.X..X....
 ....X...X.X.X.X...X.X...X..X....
 ....X...X.X.XXX.XXX.XXX.XXX.....
 ................................
 ................................
 ................................
 ................................
end
 pfcolors:
 $0E
 $0E
 $9E
 $9C
 $9A
 $98
 $96
 $0E
 $0E
 $0E
 $0E
end
 wait = 0
__PauseLoop
 if wait < 20 then wait = wait + 1 : goto __PauseDraw
 if switchselect then return otherbank
 if joy0fire then return otherbank
__PauseDraw
 drawscreen
 goto __PauseLoop

 rem ================================================================
 rem  RAY32 3D mode lives in banks 9-12 (see ray32_*.asm)
 bank 9
 rem  RAY32 levels in BASIC source: R32_ROW 16 cells per row, R32_ENEMY x y hp, R32_MED x y
 asm
R32_CUSTOM_ASSETS = 1
 MAC R32_SPRITES
 R32_PAGE R32_SpriteVelFar
 R32_AT 80
 .byte 60,126,219,255,102,126,36,102
 R32_AT 128
 .byte 136,136,136,136,136,136,136,136,136,170,170,170,170,170,170,170,170,170,68,68,68
 R32_PAGEEND
 R32_PAGE R32_SpriteVelNear
 R32_AT 80
 .byte 60,60,126,126,219,219,255,255,102,102,126,126,36,36,102,102
 R32_AT 128
 .byte 142,142,142,68,68,68,68,68,68,68,68,68,68,68,68,68,68,68,142,142,142
 R32_PAGEEND
 R32_PAGE R32_SpriteSkullFar
 R32_AT 80
 .byte 24,126,90,255,219,126,36,66
 R32_AT 128
 .byte 248,248,248,136,136,136,136,136,136,248,248,248,160,160,160,144,144,144,136,136,136
 R32_PAGEEND
 R32_PAGE R32_SpriteSkullNear
 R32_AT 80
 .byte 24,24,126,126,90,90,255,255,219,219,126,126,36,36,66,66
 R32_AT 128
 .byte 232,232,232,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,238,238,238
 R32_PAGEEND
 R32_PAGE R32_SpriteKingFar
 R32_AT 80
 .byte 165,231,126,219,255,126,102,195
 R32_PAGEEND
 R32_PAGE R32_SpriteKingNear
 R32_AT 80
 .byte 165,165,231,231,126,126,219,219,255,255,126,126,102,102,195,195
 R32_PAGEEND
 R32_PAGE R32_SpriteMedFar
 R32_AT 80
 .byte 60,126,102,66,66,102,126,60
 R32_PAGEEND
 R32_PAGE R32_SpriteMedNear
 R32_AT 80
 .byte 60,60,126,126,102,102,66,66,66,66,102,102,126,126,60,60
 R32_PAGEEND
 ENDM
 MAC R32_WALLCOLORS
 .byte $9c,$4c,$6c
 ENDM
 MAC R32_WALLDARKS
 .byte $96,$46,$66
 ENDM
 MAC R32_SPRITECOLORS
 .byte $2e,$0e,$1e
 ENDM
R32_CUSTOM_LEVELS = 1
R32_SLOTS = 3
R32_NLEVELS = 3

 MAC R32_L0
R32_MAPW SET 10
 R32_ROW 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1
 R32_ROW 1,0,2,2,0,0,0,3,0,1,1,1,1,1,1,1
 R32_ROW 1,0,2,0,0,0,0,3,0,1,1,1,1,1,1,1
 R32_ROW 1,0,0,0,0,1,0,0,0,1,1,1,1,1,1,1
 R32_ROW 1,0,0,0,0,1,0,0,0,1,1,1,1,1,1,1
 R32_ROW 1,0,3,0,0,0,0,2,2,1,1,1,1,1,1,1
 R32_ROW 1,0,3,0,2,0,0,0,0,1,1,1,1,1,1,1
 R32_ROW 1,0,0,0,2,0,0,0,0,1,1,1,1,1,1,1
 R32_ROW 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
 R32_ENEMY 8,1,2
 R32_ENEMY 5,3,2
 R32_ENEMY 1,8,2
 R32_MED 8,5
 ENDM

 MAC R32_L1
R32_MAPW SET 12
 R32_ROW 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,1,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,2,2,0,0,1,0,0,3,0,1,1,1,1,1
 R32_ROW 1,0,0,2,0,0,0,0,0,3,0,1,1,1,1,1
 R32_ROW 1,0,0,2,0,0,1,0,0,0,0,1,1,1,1,1
 R32_ROW 1,1,1,0,1,1,1,1,1,0,1,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,3,3,0,3,3,0,2,2,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,2,2,0,1,1,0,3,3,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,1,0,0,0,0,1,1,1,1,1
 R32_ROW 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
 R32_ENEMY 4,3,2
 R32_ENEMY 10,6,2
 R32_ENEMY 8,1,3
 R32_MED 5,6
 R32_MED 10,1
 ENDM

 MAC R32_L2
R32_MAPW SET 12
 R32_ROW 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,3,0,0,0,0,3,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,3,0,0,0,0,3,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1
 R32_ROW 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
 R32_ENEMY 10,1,2
 R32_ENEMY 1,10,2
 R32_ENEMY 7,7,20
 R32_MED 1,5
 R32_MED 10,5
 R32_MED 5,10
 ENDM
end
 asm
 include "ray32_common.asm"
 include "ray32_b0.asm"
end
 bank 10
 asm
 include "ray32_b1.asm"
end
 bank 11
 rem 3D game logic callback: runs once per completed ray sweep
 asm
R32_UserCallback
end
 rem Combat: only the centered visible enemy can be hit.
 if R32_cooldown > 0 then R32_cooldown = R32_cooldown - 1 : goto Q3Move
 if !joy0fire then goto Q3Move
 R32_cooldown = 3
 R32_flash = 3
 AUDC0 = 8
 AUDF0 = 5
 AUDV0 = 8
 if R32_target = 255 then goto Q3Move
 if R32_tray < 11 then goto Q3Move
 if R32_tray >= 21 then goto Q3Move
 if R32_ehp[R32_target] = 0 then goto Q3Move
 R32_ehp[R32_target] = R32_ehp[R32_target] - 1
 if R32_ehp[R32_target] > 0 then goto Q3Move
 R32_kills = R32_kills + 1
 R32_s0size = 0
 if R32_kills <> R32_stagecount then goto Q3Move
 if R32_level = 2 then goto Q3Victory
 R32_level = R32_level + 1
 R32_castMode = 0
 R32_status = 1
 goto Q3Finish
Q3Move
 rem Turn cache modes: 1 = unchanged; 2/3 = left/right; 0 = recast all.
 R32_castMode = 1
 if joy0left then R32_angle = R32_angle - 1 : R32_castMode = 2
 if !joy0right then goto Q3HeadingDone
 R32_angle = R32_angle + 1
 if R32_castMode = 2 then R32_castMode = 1 : goto Q3HeadingDone
 R32_castMode = 3
Q3HeadingDone
 R32_angle = R32_angle & 31
 gosub R32Move
 rem Medkit healing: engine detects the pickup; BASIC defines its effect.
 if R32_health = 100 then goto Q3Chase
 R32_tmp = R32_medmask
 gosub R32CollectMed
 if R32_medmask = R32_tmp then goto Q3Chase
 R32_health = R32_health + 35
 if R32_health > 100 then R32_health = 100
 R32_s1size = 0
Q3Chase
 rem Only the nearest visible living enemy attacks or pursues.
 if R32_target = 255 then goto Q3Finish
 if R32_ehp[R32_target] = 0 then goto Q3Finish
 if R32_tdist >= 12 then goto Q3Pursuit
 if R32_tick & 1 then goto Q3Finish
 if R32_health < 2 then R32_health = 0 : goto Q3Defeat
 R32_health = R32_health - 2
 if R32_health > 0 then goto Q3Finish
Q3Defeat
 R32_status = 2
 goto Q3GameOver
Q3Pursuit
 if R32_tick & 7 then goto Q3Finish
 gosub R32Chase
 goto Q3Finish
Q3Victory
 R32_status = 3
Q3GameOver
 R32_s0size = 0
 R32_s1size = 0
 AUDV0 = 0
Q3Finish
 goto R32Yield
 asm
 include "ray32_b2.asm"
end
 bank 12
R3DBoot
 asm
 jmp R32_Reset
end
R3DEnter
 rem park bB state in the RAY32 mailbox (survives its reset)
 temp1 = level
 if temp1 >= 6 then temp1 = temp1 - 6
 if temp1 >= 3 then temp1 = temp1 - 3
 R32_mail0 = temp1 | keys * 8 | level * 32
 R32_mail1 = lives
 rem same hero, 3D coordinates (corridor row -> map row); health = lives - 155
 R32_mail4 = player0x + 8
 temp2 = player0y - 20
 R32_mail5 = temp2 * 2 + 24
 R32_mail6 = facing * 16
 R32_mail7 = lives - 155
 asm
 lda score+1
 sta R32_mail2
 lda score+2
 sta R32_mail3
 jmp R32_Reset
R32_ExitHook
end
 rem leaving 3D: park the hero pose in 2D coordinates, health back to lives
 temp1 = 0
 if R32_py >= 48 then temp1 = 1
 if R32_py >= 96 then temp1 = 2
 R32_mail5 = temp1 * 24 + 20
 temp2 = R32_px
 if temp2 < 30 then temp2 = 30
 temp2 = temp2 - 8
 if temp2 > 136 then temp2 = 136
 R32_mail4 = temp2
 R32_mail6 = 0
 if R32_angle >= 8 && R32_angle < 24 then R32_mail6 = 1
 temp2 = R32_health
 if R32_health < 6 then R32_mail1 = 159 : goto __ExitDone
 R32_mail1 = temp2 + 155
__ExitDone
 goto __Resume bank1
 asm
 include "ray32_b3.asm"
end
