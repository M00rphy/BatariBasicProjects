 set romsize 64kSC
 rem WooD (CRIPTA 3D) -- title screen (bB titlescreen kernel, bank 2) + the RAY32 3D game.
 rem Build and run:  python3 ../../tools/ray32.py game.r32 --build --run
 rem Everything outside the r32 blocks is plain batari Basic.

 set kernel_options pfcolors
 gosub ThemeInit
 rem a fire button still held from the victory screen must not skip the title
TitleRelease
 gosub titledrawscreen bank2
 gosub ThemeTick
 if joy0fire then goto TitleRelease
TitleLoop
 gosub titledrawscreen bank2
 gosub ThemeTick
 if joy0fire || switchreset then goto StartGame
 goto TitleLoop
StartGame
 gosub ThemeStop
 goto R32Start bank12

 rem title music: written in music/cripta_theme.r32m (a text song or a .mid file works)
   rem  ==============================================================
   rem  Theme: 22 steps, 155 bytes, 24.6 s  (made by r32music.py)
   rem  Use:  gosub ThemeInit once, then  gosub ThemeTick  once per frame (after drawscreen / your title loop),
   rem        gosub ThemeStop to silence it.  Keep this block in the same bank as the code that calls it.
   rem  Variables: a (note timer), x and y (used by sdata)
   rem  ==============================================================
   dim ThemeTimer = a

ThemeInit
   ThemeTimer = 1
   AUDV0 = 0 : AUDV1 = 0
   goto ThemeSetup

ThemeTick
   ThemeTimer = ThemeTimer - 1
   if ThemeTimer > 0 then goto ThemeTickDone
   temp4 = sread(ThemeData)
   temp5 = sread(ThemeData)
   temp6 = sread(ThemeData)
   if temp4 = 255 then goto ThemeEnd
   AUDV0 = temp4 : AUDC0 = temp5 : AUDF0 = temp6
   temp4 = sread(ThemeData)
   temp5 = sread(ThemeData)
   temp6 = sread(ThemeData)
   AUDV1 = temp4 : AUDC1 = temp5 : AUDF1 = temp6
   ThemeTimer = sread(ThemeData)
ThemeTickDone
   return

ThemeEnd
   gosub ThemeInit
   return

ThemeStop
   AUDV0 = 0 : AUDV1 = 0
   ThemeTimer = 255
   return

ThemeSetup
   sdata ThemeData = x
  8,12,11
  5,12,23
  92
  8,4,29
  5,12,23
  46
  8,4,31
  5,12,23
  46
  8,4,31
  0,0,0
  1
  8,12,11
  5,12,23
  92
  8,12,15
  5,12,23
  92
  8,12,14
  5,12,17
  46
  8,12,15
  5,12,17
  47
  8,12,17
  5,12,17
  92
  8,12,17
  5,12,15
  46
  0,0,0
  5,12,15
  46
  8,12,11
  5,12,15
  92
  8,4,29
  5,12,23
  47
  8,4,26
  5,12,23
  46
  8,4,23
  5,12,23
  91
  8,4,23
  0,0,0
  1
  8,4,29
  5,12,23
  92
  8,4,31
  5,12,23
  47
  8,12,11
  5,12,23
  46
  8,12,12
  5,12,14
  138
  0,0,0
  5,12,14
  46
  0,0,0
  5,12,15
  185
  255
end
   return

 rem FX: brick texture, icon HUD with ammo, SELECT = 2D/3D (needs Superchip), and the i n-game song

 bank 2
 asm
 include "titlescreen/asm/titlescreen.asm"
end

 rem end-screen words (up to 4 letters each)

 rem enemy look 0 (level 1): an original one-eyed alien

 rem skull (look 1), king (look 2) and medkit art

 rem HUD icons: 1 = enemies left, 2 = health, 3 = bullets

 rem wall bricks: brightness (even, 0..14) of 40 rows, from the horizon outwards; 0 = mortar line

 rem the weapon at the bottom: 12 cells, colour, colour while firing (with r32 fx the first 9 rows show)





 rem sound effects, one line per step: control (0-15), pitch (0-31), volume (1-15), frames
 rem rules play them with  R32_SfxW = sfx_NAME

 rem the king (enemy look 2) is drawn twice as wide

 rem the king gets angry

 rem the key and the way out (levels 1 and 2)

 bank 3
 asm
 include "ray32_fx0.asm"
end

 bank 4
 asm
 include "ray32_fx1.asm"
end

 bank 5
 asm
 include "ray32_fx2.asm"
end

 const sfx_hit = 2
 const sfx_kill = 13
 const sfx_hurt = 50
 const sfx_death = 73
 const sfx_item = 134
 const sfx_rage = 165
 const sfx_key = 206
 bank 6
 rem the game's rules (r32 rules)
 asm
R32_RulesTop
end
  rem =====================================================================
  rem  THE GAME. The engine only draws, plays the song and offers:
  rem    R32XMove R32XCollectMed R32XChase   (3D)    R32XStep2D R32XAim2D R32XNear2D  (2D)
  rem  Runs after every ray sweep in 3D, every 4th frame in 2D and end screens.
  rem =====================================================================
  if R32_FreshR = 0 then goto RNotFresh
  R32_FreshW = 0
  R32_HurtW = 0
  R32_HitW = 0
  R32_health = 99
  R32_AmmoW = 60
  R32_TimerW = 0
RNotFresh
  rem SELECT switches between the 3D and 2D views
  if !switchselect then R32_SelW = 0 : goto RSelDone
  if R32_SelR = 1 then goto RSelDone
  R32_SelW = 1
  if R32_status > 0 then goto RSelDone
  R32_tmp = R32_ModeR ^ 1
  R32_ModeW = R32_tmp
RSelDone
  if R32_status < 2 then goto RPlay
  rem death / victory: fire continues after about a second
  if R32_TimerR < 15 then R32_TimerW = R32_TimerR + 1 : goto RHud
  if !joy0fire then goto RHud
  if R32_status = 3 then reboot
  R32_sweeps = 0
  R32_status = 1
  goto RHud

RPlay
  if R32_ModeR = 1 then goto R2D

  rem ---- 3D: shoot, turn, walk
  if R32_cooldown > 0 then R32_cooldown = R32_cooldown - 1 : goto RTurn
  if !joy0fire then goto RTurn
  if R32_AmmoR = 0 then goto RTurn
  gosub RShoot
  if R32_status > 0 then goto RHud
RTurn
  rem cast modes: 1 = unchanged, 2/3 = turned left/right, 0 = recast all
  R32_castMode = 1
  if joy0left then R32_angle = R32_angle - 1 : R32_castMode = 2
  if !joy0right then goto RHeading
  R32_angle = R32_angle + 1
  if R32_castMode = 2 then R32_castMode = 1 : goto RHeading
  R32_castMode = 3
RHeading
  R32_angle = R32_angle & 31
  gosub R32XMove
  goto RItems

  rem ---- 2D: one cell per step, shoot where you face
R2D
  R32_castMode = 0
  if R32_cooldown > 0 then R32_cooldown = R32_cooldown - 1 : goto RWalk
  if !joy0fire then goto RWalk
  if R32_AmmoR = 0 then goto RWalk
  gosub R32XAim2D
  gosub RShoot
  if R32_status > 0 then goto RHud
RWalk
  if R32_WalkR > 0 then R32_WalkW = R32_WalkR - 1 : goto RNear
  gosub R32XStep2D
  if joy0up then R32_WalkW = 2
  if joy0down then R32_WalkW = 2
  if joy0left then R32_WalkW = 2
  if joy0right then R32_WalkW = 2
RNear
  rem on the ticks when somebody hunts there is no time to look around too
  R32_tmp = R32_tick & 3
  if R32_tmp <> 2 then gosub R32XNear2D

  rem ---- both views: medkits (+35 health, +15 bullets) and the nearest enemy
RItems
  R32_tmp = R32_medmask
  gosub R32XCollectMed
  if R32_medmask = R32_tmp then goto RChase
  rem levels before the last: item 1 is the way out, item 2 is its key (item 0: medkit)
  if R32_level = 2 then goto RHeal
  if R32_medmask{2} && !R32_tmp{2} then R32_SfxW = sfx_key : R32_s1size = 0 : goto RChase
  if !R32_medmask{1} || R32_tmp{1} then goto RHeal
  rem standing on the exit: locked without the key
  if !R32_medmask{2} then R32_medmask = R32_tmp : goto RChase
  R32_level = R32_level + 1
  R32_castMode = 0
  R32_status = 1
  R32_SfxW = sfx_key
  goto RHud
RHeal
  rem a medkit is left on the floor while you need nothing
  if R32_health < 99 then goto RPick
  if R32_AmmoR >= 99 then R32_medmask = R32_tmp : goto RChase
RPick
  R32_health = R32_health + 35
  if R32_health > 99 then R32_health = 99
  R32_tmp = R32_AmmoR + 15
  if R32_tmp > 99 then R32_tmp = 99
  R32_AmmoW = R32_tmp
  R32_s1size = 0
  R32_SfxW = sfx_item
RChase
  gosub RHunt
  if R32_target = 255 then goto RHud
  if R32_ehp[R32_target] = 0 then goto RHud
  rem the king is the third enemy of the last level; below 10 health he rages
  if R32_level = 2 && R32_target = 2 && R32_ehp[2] < 10 then goto RBoss
  if R32_tdist >= 12 then goto RPursue
  if R32_tick & 1 then goto RHud
  if R32_health < 3 then goto RDie
  R32_health = R32_health - 2
RBitten
  rem the walls turn red and you hear it
  R32_HurtW = 20
  R32_SfxW = sfx_hurt
  goto RHud
RDie
  R32_health = 0
  R32_status = 2
  R32_TimerW = 0
  R32_HurtW = 0
  R32_SfxW = sfx_death
  R32_s0size = 0
  R32_s1size = 0
  AUDV0 = 0
  goto RHud
RPursue
  if R32_tick & 7 then goto RHud
  R32_tmp = R32_target
  R32_cell = 30
  gosub R32XHunt
  goto RHud

  rem raging king: bites twice as hard and follows twice as fast
RBoss
  if R32_tdist >= 12 then goto RCharge
  if R32_tick & 1 then goto RHud
  if R32_health < 5 then goto RDie
  R32_health = R32_health - 4
  goto RBitten
RCharge
  if R32_tick & 3 then goto RHud
  R32_tmp = R32_target
  R32_cell = 30
  gosub R32XHunt

  rem ---- the three HUD numbers: enemies left, health, bullets
RHud
  R32_Hud1W = R32_stagecount - R32_kills
  R32_Hud2W = R32_health
  R32_Hud3W = R32_AmmoR
  goto R32XYield

  rem ---- the others come looking for you: every 4th tick one of them, if it is
  rem      within 12 cells, takes a step along the shortest way (round the walls)
RHunt
  rem ticks 2, 6, 10...: never on the same one as the chase of the enemy you see
  R32_tmp = R32_tick & 3
  if R32_tmp <> 2 then return thisbank
  R32_tmp = R32_tick / 4
  R32_tmp = R32_tmp & 7
  if R32_tmp = 7 then return thisbank
  if R32_tmp = R32_target then return thisbank
  R32_cell = 12
  gosub R32XHunt
  return thisbank

  rem ---- one shot: only the centred visible enemy can be hit
RShoot
  R32_AmmoW = R32_AmmoR - 1
  R32_cooldown = 3
  R32_flash = 3
  AUDC0 = 8
  AUDF0 = 5
  AUDV0 = 8
  if R32_target = 255 then return thisbank
  if R32_tray < 11 then return thisbank
  if R32_tray >= 21 then return thisbank
  if R32_ehp[R32_target] = 0 then return thisbank
  R32_ehp[R32_target] = R32_ehp[R32_target] - 1
  rem the engine blinks the enemy while R32_Hit counts down (a dead one stays until then)
  if R32_ehp[R32_target] = 0 then goto RKilled
  R32_HitW = 8
  R32_SfxW = sfx_hit
  rem the warning: a roar and red walls the moment the king starts raging
  if R32_level = 2 && R32_target = 2 && R32_ehp[2] = 9 then R32_SfxW = sfx_rage : R32_HurtW = 40
  return thisbank
RKilled
  R32_HitW = 24
  R32_SfxW = sfx_kill
  R32_kills = R32_kills + 1
  if R32_kills <> R32_stagecount then return thisbank
  if R32_level = 2 then R32_status = 3 : R32_TimerW = 0 : return thisbank
  R32_level = R32_level + 1
  R32_castMode = 0
  R32_status = 1
  return thisbank
 asm
 include "ray32_rules.asm"
end

 bank 7
 rem (free bank 7)

 bank 8
 rem (free bank 8)

 rem ================================================================
 rem  Generated by ray32.py -- the RAY32 3D engine lives in banks 9-12
 bank 9
 asm
R32_FX = 1
R32_KEYS = 2
R32_WIDE = 2
R32_CUSTOM_LEVELS = 1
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
 R32_ENEMY 8,1,2,0
 R32_ENEMY 5,3,2,0
 R32_ENEMY 1,8,2,0
 R32_ENEMY 8,8,2,0
 R32_ENEMY 5,7,2,0
 R32_MED 8,5
 R32_MED 8,7
 R32_MED 2,8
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
 R32_ENEMY 4,3,2,0
 R32_ENEMY 1,8,2,0
 R32_ENEMY 8,1,3,1
 R32_ENEMY 1,10,3,1
 R32_ENEMY 10,10,3,1
 R32_ENEMY 7,8,3,1
 R32_ENEMY 9,6,3,1
 R32_MED 5,6
 R32_MED 1,9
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
 R32_ENEMY 10,1,2,0
 R32_ENEMY 1,10,2,0
 R32_ENEMY 7,7,20,2
 R32_MED 1,5
 R32_MED 10,5
 R32_MED 5,10
 ENDM

R32_CUSTOM_ASSETS = 1
 MAC R32_SPRITES
 R32_PAGE R32_SpriteVelFar
 R32_AT 80
 .byte 236,159,255,171,175,255,191,115
 R32_AT 128
 .byte 174,174,174,174,164,164,164,164,228,228,228,228,228,228,228,228,174,174,174,174
 R32_AT 186
 .byte 236,159,255,171,175,255,253,206
 R32_PAGEEND
 R32_PAGE R32_SpriteVelNear
 R32_AT 84
 .byte 236,159,255,171,3,175,31,255,175,31,55,115
 R32_AT 128
 .byte 192,192,192,192,160,160,160,160,160,160,160,160,160,160,160,160,160,160,160,160
 R32_AT 190
 .byte 236,159,255,171,3,175,31,255,245,248,236,206
 R32_PAGEEND
 R32_PAGE R32_SpriteSkullFar
 R32_AT 80
 .byte 24,126,90,255,219,126,36,66
 R32_AT 128
 .byte 206,206,206,206,164,164,164,164,196,196,196,196,164,164,164,164,174,174,174,174
 R32_AT 186
 .byte 24,126,90,255,219,126,18,33
 R32_PAGEEND
 R32_PAGE R32_SpriteSkullNear
 R32_AT 80
 .byte 24,24,126,126,90,90,255,255,219,219,126,126,36,36,66,66
 R32_AT 128
 .byte 192,192,192,192,160,160,160,160,192,192,192,192,128,128,128,128,128,128,128,128
 R32_AT 186
 .byte 24,24,126,126,90,90,255,255,219,219,126,126,18,18,33,33
 R32_PAGEEND
 R32_PAGE R32_SpriteKingFar
 R32_AT 80
 .byte 165,231,126,219,255,126,102,195
 R32_AT 186
 .byte 165,231,126,219,255,126,51,97
 R32_PAGEEND
 R32_PAGE R32_SpriteKingNear
 R32_AT 80
 .byte 165,165,231,231,126,126,219,219,255,255,126,126,102,102,195,195
 R32_AT 186
 .byte 165,165,231,231,126,126,219,219,255,255,126,126,51,51,97,97
 R32_PAGEEND
 R32_PAGE R32_SpriteMedFar
 R32_AT 80
 .byte 60,126,102,66,66,102,126,60
 R32_AT 150
 .byte 60,102,219,189,189,189,189,189
 R32_AT 220
 .byte 120,204,204,120,24,30,24,28
 R32_PAGEEND
 R32_PAGE R32_SpriteMedNear
 R32_AT 80
 .byte 60,60,126,126,102,102,66,66,66,66,102,102,126,126,60,60
 R32_AT 150
 .byte 24,60,102,219,189,165,165,165,165,165,165,165,189,189,189,255
 R32_AT 220
 .byte 120,120,204,204,204,120,120,24,24,30,30,24,24,28,28
 R32_PAGEEND
 ENDM
 MAC R32_WALLCOLORS
 .byte $9c,$4c,$6c
 ENDM
 MAC R32_WALLDARKS
 .byte $96,$46,$66
 ENDM
 MAC R32_SPRITECOLORS
 .byte $da,$0e,$1e
 ENDM
 MAC R32_SKY
 .byte $90,$90,$90,$90,$90,$90,$90,$90,$92,$92,$92,$92,$92,$92,$92,$92
 .byte $92,$92,$92,$92,$90,$90,$90,$90,$90,$90,$90,$90,$80,$80,$80,$80
 .byte $80,$80,$80,$80,$00,$00,$00,$00,$00,$00,$00,$00,$02,$02,$02,$02
 .byte $02,$02,$02,$02,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04
 .byte $06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$08,$08,$08,$08
 ENDM
 MAC R32_TORCHL
 .byte $00,$80,$c0,$e0,$c0,$80,$80,$80,$80,$c0,$c0
 ENDM
 MAC R32_TORCHR
 .byte $10,$30,$30,$70,$30,$10,$10,$10,$10,$30,$30
 ENDM
 MAC R32_TORCHC
 .byte $1e,$2e,$2c,$3a,$2e,$0c,$f4,$f4,$f2,$f4,$f4
 ENDM
 MAC R32_TORCHF
 .byte $0e,$1e,$1e,$2e,$1e,$0e,$f4,$f4,$f2,$f4,$f4
 ENDM
 include "ray32_common.asm"
 include "ray32_b0.asm"
end
 bank 10
 asm
 include "ray32_b1.asm"
end
 bank 11
 asm
R32_UserCallback
end
 asm
 jmp R32_XEnter
end
 asm
 include "ray32_b2.asm"
end
 bank 12
R32Start
 asm
 jmp R32_Reset
end
 asm
 include "ray32_b3.asm"
end

 bank 13
 asm
 include "ray32_path0.asm"
end

 bank 14
 asm
 include "ray32_path1.asm"
end

 bank 15
 asm
 include "ray32_path2.asm"
end
