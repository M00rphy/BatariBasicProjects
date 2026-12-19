; SLOTS = enemy slots per level (default 7). Each slot below 7 frees two bytes: the freed bytes
; become a MAILBOX (mail..mail+MAILSIZE-1) that survives the 3D Reset, so a host game can park state.
 ifnconst R32_SLOTS
R32_SLOTS = 7
 endif
R32_MAILSIZE = 14 - 2 * R32_SLOTS
; 128 bytes, no Superchip
R32_r0 = $80
R32_r1 = $8a
R32_r2 = $94
R32_r3 = $9e
; 32-ray fork representation: 4 PF byte groups, 4 side bits bytes, 16 packed heights
R32_ColorsData = $a8
R32_RayHeights = $ac
R32_px = $bc
R32_py = $bd
R32_angle = $be
R32_level = $bf
R32_health = $c0
R32_kills = $c1
R32_tick = $c2
R32_cooldown = $c3
R32_enemy = $c4
R32_ehp = $c4 + R32_SLOTS
R32_mail = $c4 + 2 * R32_SLOTS ; mail0 bits0-2 = 3D start level
R32_medmask = $d2
R32_ray = $d3
R32_sweeps = $d4
R32_target = $d5
R32_tdist = $d6
R32_tray = $d7
R32_medtarget = $d8
R32_mdist = $d9
R32_mray = $da
; render state latched only after a full ray sweep
R32_s0kind = $db
R32_s0x = $dc
R32_castMode = $dd ; 0 full, 1 idle, 2 turn left, 3 turn right
R32_s0size = $de
R32_s1x = $df
R32_s1top = $e0
R32_s1size = $e1
R32_status = $e2 ; 0 running, 1 initializing, 2 dead, 3 victorious, 4 level passed
R32_flash = $e3
R32_stagecount = $e4
; temporary registers shared by mutually exclusive tasks
R32_tx = $e5
R32_ty = $e6
R32_dx = $e7
R32_dy = $e8
R32_stepx = $e9
R32_stepy = $ea
R32_cell = $eb
R32_hit = $ec
R32_tmp = $ed
R32_mask = $ee
R32_inv = $ef
R32_height = $f0
R32_row = $f1
R32_band = $f2
R32_ptr = $f3 ; f3-f4
R32_ptr2 = $f5 ; f5-f6
R32_paircount = $f7
; F8-FF stack






R32_RayCount = 32

; RAY32 FX: Superchip map. Write port $F000, read port $F080 (64kSC).
R32_SC_W = $f000
R32_SC_R = $f080
R32_SCKey1 = 0           ; HUD: last value drawn
R32_SCKey2 = 1
R32_SCKey3 = 2
R32_SCHud1 = 4           ; HUD numbers, written by the game
R32_SCHud2 = 5
R32_SCHud3 = 125
R32_SCTarget = 6
R32_SCIndex = 7
R32_SCFrame = 8
R32_SCFrameR = R32_SC_R+R32_SCFrame
R32_SCTex = R32_SC_R+10      ; 80 rows of wall colour
R32_HUDHP = 90
R32_HUDAMMO = 98
R32_HUDCNT = 106
R32_SCStep = 114         ; 2 bytes
R32_SCBeat = 116
R32_SCMode = 117         ; 0 = 3D, 1 = 2D, written by the game
R32_SCLastMode = 120
R32_SCFresh = 119        ; set by the engine when a level starts
R32_SCHurt = 121         ; frames left of the red "you were hit" tint, written by the game
R32_SCHit = 127          ; frames left of the enemy blinking (hit or dying), written by the game
R32_SCSfx = 89           ; position in the sound effect table, 0 = none (texture row 79 is never shown)
R32_SCSmX = 122          ; drawn enemy position (glides towards its cell)
R32_SCSmY = 123
R32_SCSmT = 124
; names used by the bB rules (read port ...R, write port ...W)
R32_HurtW = R32_SC_W+R32_SCHurt
R32_HitW = R32_SC_W+R32_SCHit
R32_SfxW = R32_SC_W+R32_SCSfx
R32_ModeR = R32_SC_R+R32_SCMode
R32_ModeW = R32_SC_W+R32_SCMode
R32_FreshR = R32_SC_R+R32_SCFresh
R32_FreshW = R32_SC_W+R32_SCFresh
R32_Hud1W = R32_SC_W+R32_SCHud1
R32_Hud2W = R32_SC_W+R32_SCHud2
R32_Hud3W = R32_SC_W+R32_SCHud3
; free for the game
R32_AmmoR = R32_SC_R+3
R32_AmmoW = R32_SC_W+3
R32_TimerR = R32_SC_R+9
R32_TimerW = R32_SC_W+9
R32_SelR = R32_SC_R+118
R32_SelW = R32_SC_W+118
R32_WalkR = R32_SC_R+126
R32_WalkW = R32_SC_W+126
R32_mail0 = R32_mail
R32_mail1 = R32_mail+1
R32_mail2 = R32_mail+2
R32_mail3 = R32_mail+3
R32_mail4 = R32_mail+4
R32_mail5 = R32_mail+5
R32_mail6 = R32_mail+6
R32_mail7 = R32_mail+7

 ifnconst R32_CUSTOM_ASSETS
R32_CUSTOM_ASSETS = 0
 endif

 ifnconst R32_CUSTOM_LEVELS
R32_CUSTOM_LEVELS = 0
 endif
 ifnconst R32_NLEVELS
R32_NLEVELS = 3
 endif

 MAC R32_ROW
 if R32_MODE == 1
 .byte {1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13},{14},{15},{16}
 endif
 if R32_MODE == 5
R32_C0 SET {1}
R32_S0 SET 1-((R32_MAPW>0)&&(R32_C0==0))
R32_C1 SET {2}
R32_S1 SET 1-((R32_MAPW>1)&&(R32_C1==0))
R32_C2 SET {3}
R32_S2 SET 1-((R32_MAPW>2)&&(R32_C2==0))
R32_C3 SET {4}
R32_S3 SET 1-((R32_MAPW>3)&&(R32_C3==0))
R32_C4 SET {5}
R32_S4 SET 1-((R32_MAPW>4)&&(R32_C4==0))
R32_C5 SET {6}
R32_S5 SET 1-((R32_MAPW>5)&&(R32_C5==0))
R32_C6 SET {7}
R32_S6 SET 1-((R32_MAPW>6)&&(R32_C6==0))
R32_C7 SET {8}
R32_S7 SET 1-((R32_MAPW>7)&&(R32_C7==0))
R32_C8 SET {9}
R32_S8 SET 1-((R32_MAPW>8)&&(R32_C8==0))
R32_C9 SET {10}
R32_S9 SET 1-((R32_MAPW>9)&&(R32_C9==0))
R32_C10 SET {11}
R32_S10 SET 1-((R32_MAPW>10)&&(R32_C10==0))
R32_C11 SET {12}
R32_S11 SET 1-((R32_MAPW>11)&&(R32_C11==0))
R32_C12 SET {13}
R32_S12 SET 1-((R32_MAPW>12)&&(R32_C12==0))
R32_C13 SET {14}
R32_S13 SET 1-((R32_MAPW>13)&&(R32_C13==0))
R32_C14 SET {15}
R32_S14 SET 1-((R32_MAPW>14)&&(R32_C14==0))
R32_C15 SET {16}
R32_S15 SET 1-((R32_MAPW>15)&&(R32_C15==0))
 .byte (1<<7)|(1<<6)|(R32_S0<<5)|(R32_S1<<4)|(R32_S2<<3)
 .byte (1<<7)|(R32_S0<<6)|(R32_S1<<5)|(R32_S2<<4)|(R32_S3<<3)
 .byte (R32_S0<<7)|(R32_S1<<6)|(R32_S2<<5)|(R32_S3<<4)|(R32_S4<<3)
 .byte (R32_S1<<7)|(R32_S2<<6)|(R32_S3<<5)|(R32_S4<<4)|(R32_S5<<3)
 .byte (R32_S2<<7)|(R32_S3<<6)|(R32_S4<<5)|(R32_S5<<4)|(R32_S6<<3)
 .byte (R32_S3<<7)|(R32_S4<<6)|(R32_S5<<5)|(R32_S6<<4)|(R32_S7<<3)
 .byte (R32_S4<<7)|(R32_S5<<6)|(R32_S6<<5)|(R32_S7<<4)|(R32_S8<<3)
 .byte (R32_S5<<7)|(R32_S6<<6)|(R32_S7<<5)|(R32_S8<<4)|(R32_S9<<3)
 .byte (R32_S6<<7)|(R32_S7<<6)|(R32_S8<<5)|(R32_S9<<4)|(R32_S10<<3)
 .byte (R32_S7<<7)|(R32_S8<<6)|(R32_S9<<5)|(R32_S10<<4)|(R32_S11<<3)
 .byte (R32_S8<<7)|(R32_S9<<6)|(R32_S10<<5)|(R32_S11<<4)|(R32_S12<<3)
 .byte (R32_S9<<7)|(R32_S10<<6)|(R32_S11<<5)|(R32_S12<<4)|(R32_S13<<3)

 endif
R32_ROWS SET R32_ROWS+1
 ENDM
 MAC R32_ENEMY
 if R32_MODE == 3
 .byte {1}|({2}<<4)
 endif
 if R32_MODE == 4
 .byte {3}
 endif
 if R32_MODE == 6
 .byte {4}
 endif
R32_NE SET R32_NE+1
 if R32_NE > R32_SLOTS
 echo "*** RAY32 ERROR: too many enemies in a level; R32_SLOTS =", R32_SLOTS
 err
 endif
 ENDM
 MAC R32_PAGE
 align 256
{1}
R32_PG SET *
 ENDM
 MAC R32_AT
 if (* - R32_PG) > {1}
 echo "*** RAY32 ERROR: sprite data overlaps offset", {1}
 err
 endif
 ds {1} - (* - R32_PG), 0
 ENDM
 MAC R32_PAGEEND
 if (* - R32_PG) > 256
 echo "*** RAY32 ERROR: sprite page larger than 256 bytes"
 err
 endif
 ds 256 - (* - R32_PG), 0
 ENDM
 MAC R32_MED
 if R32_MODE == 2
 .byte {1}|({2}<<4)
 endif
R32_NM SET R32_NM+1
 ENDM

R32_Ray0Call = $1F90
R32_Ray1Call = $1F96
R32_GameCall = $1F9C
R32_MainReturn = $1FA2
R32_ResetCall = $1FA6
R32_RadarCall = $1FAC
R32_FxInitCall = $1F68
R32_FxFrameCall = $1F6E
R32_HudCall = $1F74
R32_MusicCall = $1F7A
R32_View2DCall = $1F80
R32_RulesCall = $1F86
R32_XMove = $1F10
R32_XCollectMed = $1F1A
R32_XChase = $1F24
R32_XStep2D = $1F2E
R32_XAim2D = $1F38
R32_XNear2D = $1F42
R32_XHunt = $1F4C
R32_XYield = $1F58
R32_XEnter = $1F5E
.R32XMove = $1F10
.R32XCollectMed = $1F1A
.R32XChase = $1F24
.R32XStep2D = $1F2E
.R32XAim2D = $1F38
.R32XNear2D = $1F42
.R32XHunt = $1F4C
.R32XYield = $1F58
