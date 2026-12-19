Reset
 sei
 cld
 ldx #$ff
 txs
 lda #0
 if MAILSIZE > 0
 ; keep the mailbox: clear below it, then above it
 ldx #(mail - $80 - 1)
MClear
 sta $80,x
 dex
 bpl MClear
 ldx #$7f
MClear2
 sta $80,x
 dex
 cpx #(mail - $80 + MAILSIZE - 1)
 bne MClear2
 lda mail
 and #7
 sta level
 lda #0
 else
 ldx #$7f
MClear
 sta $80,x
 dex
 bpl MClear
 endif
 ldx #$2c
MTiaClear
 sta $00,x
 dex
 bpl MTiaClear
 lda #1
 sta status
 lda #2
 sta VBLANK
 ifconst R32_FX
 jsr FxInitCall
 endif
Frame
 lda #2
 sta VBLANK
 sta VSYNC
 sta WSYNC
 sta WSYNC
 sta WSYNC
 lda #0
 sta VSYNC
 ; 37 lines of vertical blank: allow enough time for sprite positioning.
 ifconst R32_FX
 lda SC_R+SCMode
 beq MVB3D
 lda #40
 bne MVBSet
MVB3D
 lda #68
MVBSet
 sta TIM64T
 else
 lda #43
 sta TIM64T
 endif
 lda SWCHB
 and #1
 bne MNoReset
 lda #0
 sta level
 sta sweeps
 lda #1
 sta status
MNoReset
 lda status
 cmp #1
 beq MUpdateV
 cmp #0
 bne MPosition
 ifconst R32_FX
 jmp MPosition
 endif
 lda ray
 cmp #RayCount
 bcc MPosition
MUpdateV
 jsr GameCall
MPosition
 ifconst R32_FX
 jsr FxFrameCall
 jsr MusicCall
 lda status
 bne MNoView
 lda SC_R+SCMode
 beq MNoView
 jsr View2DCall
 jmp MHudOver
MNoView
 endif
 jsr SetupSprites
 jsr WorkVBlank
 ifnconst R32_FX ; with r32 fx there is no corner radar: SELECT shows the whole map
 jsr RadarCall
 endif
 jsr SetupPointers
 ifconst R32_FX
 lda #9 ; weapon rows: one less while firing (it sits one row lower)
 ldx flash
 beq MRows
 lda #8
MRows
 ifconst R32_GUN2 ; the second weapon's rows follow the first's in every table
 sta tmp
 ldy #0
 lda SC_R+118
 and #2
 beq MRowsOne
 lda tmp ; rows 11.. of every table
 clc
 adc #11
 sta tmp
 ldy #11
MRowsOne
 sty stepy
 else
 sta tmp
 endif
 endif
MWaitV
 ifconst R32_FX
 bit $285
 bmi MWaitVEnd
 endif
 lda INTIM
 bmi MWaitVEnd
 bne MWaitV
MWaitVEnd
 sta WSYNC
 lda #0
 sta VBLANK
 ; Fork-derived reflected playfield: PF1-PF2-PF2-PF1 = 32 columns
 ; (Guillaume Laudet/Kezax, MIT). Two TIA lines alternate full silhouette
 ; and the source renderer's ColorsData AND silhouette mask. Dark sides
 ; remain stippled; bright sides read continuously. PF2 midpoint stores
 ; are aligned with the right half of the visible beam.
 ldy #0
 ldx RenderRows,y
MLineA
 sta WSYNC
 lda Background,y
 sta COLUBK
 ifconst R32_FX
 lda SCTex,y
 sta COLUPF
 else
 lda tx
 sta COLUPF
 endif
 lda r0,x
 sta PF1
 lda r1,x
 sta PF2
 lda (ptr),y
 sta GRP0
 ifconst R32_FX
 bit tmp
 nop
 else
 nop
 nop
 nop
 endif
 lda r2,x
 sta PF2
 lda r3,x
 sta PF1
 lda #0
 ifconst R32_FX
 cpy #27
 bcc MNoSight
 cpy #30
 else
 cpy #39
 bcc MNoSight
 cpy #42
 endif
 bcs MNoSight
 lda #2
MNoSight
 sta ENAM1
MLineB
 sta WSYNC
 ifconst R32_FX
 lda SCTex,y
 sta COLUPF
 lda ColorsData ; wall joints are blank on every other line (same cycles as a plain load)
 and r0,x
 sta PF1
 lda ColorsData+1
 and r1,x
 sta PF2
 else
 lda ty
 sta COLUPF
 ; One of the side-masked lines ported from RayCastDraw:
 ;  LDA ColorsData / AND TempPF0 / STA PF1
 lda ColorsData
 and r0,x
 sta PF1
 lda ColorsData+1
 and r1,x
 sta PF2
 endif
 lda (ptr2),y
 sta GRP1
 ifconst R32_FX
 lda ColorsData+2
 and r2,x
 bit tmp
 sta PF2
 lda ColorsData+3
 and r3,x
 sta PF1
 else
 nop
 nop
 lda ColorsData+2
 and r2,x
 sta PF2
 lda ColorsData+3
 and r3,x
 sta PF1
 endif
 iny
 ifconst R32_FX
 cpy #56 ; 56 rows: what is not drawn is time for the rays
 else
 cpy #80
 endif
 beq MWeapon
 ldx RenderRows,y
 jmp MLineA
MWeapon
 ; clear sprites while rendering the torch, two lines per row.
 ; one transition line is included in the 192-line visible region.
 sta WSYNC
 lda #0
 sta GRP0
 sta GRP1
 sta ENAM1
 sta CTRLPF
 sta PF0
 sta PF1
 sta PF2
 lda #$ce
 sta COLUP0
 lda #<TorchColor
 sta ptr
 lda #>TorchColor
 sta ptr+1
 lda flash
 beq MWeaponNormal
 lda #<TorchColorFlash
 sta ptr
 lda #>TorchColorFlash
 sta ptr+1
 ifconst R32_FX
 lda #$02 ; two blank panel lines: the recoil
 sta WSYNC
 sta COLUBK
 sta WSYNC
 endif
MWeaponNormal
  ifnconst R32_FX
; heading arrow of the minimap: GRadar leaves 11 * heading in `row`
 lda row
 clc
 adc #<RadarArrow
 sta ptr2
 lda #>RadarArrow
 adc #0
 sta ptr2+1
 endif
 ifconst R32_GUN2 ; first row of the weapon tables, chosen in vertical blank
 ldy stepy
 else
 ldy #0
 endif
MWeaponRow
 ifnconst R32_FX
 ldx TorchRadarRow,y
 stx ENAM0
 endif
 sta WSYNC
 lda #$02
 sta COLUBK
 lda #$0e
 sta COLUPF
 ifconst R32_FX
 lda #0
 bit tmp
 sta PF0
 lda #0
 nop
 sta PF1
 else
 lda (ptr2),y
 sta PF0
 lda dx,x
 sta PF1
 endif
 lda TorchL,y
 sta PF2
 lda (ptr),y
 sta COLUPF
 lda TorchR,y
 sta PF0
 lda #0
 sta PF1
 sta PF2
 sta WSYNC
 lda #$02
 sta COLUBK
 lda #$0e
 sta COLUPF
 ifconst R32_FX
 lda #0
 bit tmp
 sta PF0
 lda #0
 nop
 sta PF1
 else
 lda (ptr2),y
 sta PF0
 lda dx,x
 sta PF1
 endif
 lda TorchL,y
 sta PF2
 lda (ptr),y
 sta COLUPF
 lda TorchR,y
 sta PF0
 lda #0
 sta PF1
 sta PF2
 iny
 ifconst R32_FX
 cpy tmp
 bcc MWeaponRow
 else
 cpy #11
 bcc MWeaponRow
 endif
 ifconst R32_FX
 jsr HudCall
MHudOver
 else
 ; 8 scanlines HUD. Left: HP bar, right: enemy progress.
 ; compute before the first HUD line, replacing torch PF.
MHUD
 sta WSYNC
 lda #0
 sta COLUBK
 lda #$ce
 sta COLUPF
 lda #$f0
 sta PF0
 lda mask
 sta PF1
 lda #0
 sta PF2
 nop
 nop
 nop
 nop
 nop
 nop
 lda #$1c
 sta COLUPF
 lda #$30
 sta PF0
 lda inv
 sta PF1
 lda #0
 sta PF2
 dec paircount
 bne MHUD
 ; one separator line
 sta WSYNC
 lda #0
 sta PF0
 sta PF1
 sta PF2
 endif
 ; 30 overscan lines
 lda #2
 sta VBLANK
 ifconst R32_FX
 lda SC_R+SCMode
 beq MOS3D
 lda #39
 bne MOSSet
MOS3D
 lda #66
MOSSet
 sta TIM64T
 else
 lda #37
 sta TIM64T
 endif
 jsr WorkOverscan
 ifconst R32_FX
 lda flash
 beq MWaitO
 dec flash
 jmp MWaitO
 endif
 lda flash
 beq MQuiet
 dec flash
 bne MWaitO
MQuiet
 lda #0
 sta AUDV0
MWaitO
 ifconst R32_FX
 bit $285
 bmi MWaitOEnd
 endif
 lda INTIM
 bmi MWaitOEnd
 bne MWaitO
MWaitOEnd
 sta WSYNC
 jmp Frame

; Complete whole DDA rays only if enough time remains. Each call returns
; with bank 3 restored, all visible-raster changes restricted to blanking.
WorkVBlank
 lda #12 ; abandon a ray below this many timer ticks (it also covers the work after the last step); 7 overran PAL frames, 15 starved long rays
 sta band
WVLoop
 ifconst R32_FX
 bit $285
 bmi WDone
 endif
 lda INTIM
 bmi WDone
 cmp #20
 bcc WDone
 lda status
 bne WDone
 lda ray
 cmp #RayCount
 bcs WDone
 lda angle
 ifconst R32_FX
 and #32 ; 64 headings
 else
 and #16
 endif
 bne WVSecond
 jsr Ray0Call
 jmp WVLoop
WVSecond
 jsr Ray1Call
 jmp WVLoop
WorkOverscan
 ifconst R32_FX
 ; end screens and the 2D view have no ray sweeps: run the game's rules every 4th frame
 lda status
 cmp #2
 bcs MRules
 cmp #0
 bne MWork
 lda SC_R+SCMode
 beq MWork
MRules
 lda SC_R+SCFrame
 and #3
 bne WDone
 inc tick
 jmp RulesCall
MWork
 endif
 lda #8
 sta band
WOLoop
 ifconst R32_FX
 bit $285
 bmi WDone
 endif
 lda INTIM
 bmi WDone
 cmp #19
 bcc WDone
 jmp WorkOne
WDone
 rts
WorkOne
 lda status
 cmp #1
 beq WGame
 cmp #0
 bne WOneDone
 lda ray
 cmp #RayCount
 bcs WGame
 lda angle
 ifconst R32_FX
 and #32 ; 64 headings
 else
 and #16
 endif
 bne WRay1
 jsr Ray0Call
 jmp WOLoop
WRay1
 jsr Ray1Call
 jmp WOLoop
WGame
 lda SWCHA
 and #$c0
 cmp #$c0
 bne WGameTurn
 lda INTIM
 cmp #21
 bcc WOneDone
 jmp GameCall ; tail call: leaves 6 more stack bytes for compiled bB
WGameTurn
 lda INTIM
 cmp #29
 bcc WOneDone
 jmp GameCall ; MainReturn returns directly to the frame supervisor
WOneDone
 rts

SetupSprites
 lda status
 cmp #2
 bcc MLiveSprites
 jmp MEndSprites
MLiveSprites
 lda #$20
 sta NUSIZ0
 lda s0size
 cmp #2
 bne MEnemyNormal
 ifconst R32_FX
 lda #$27 ; close up: quad width
 else
 lda #$25
 endif
 sta NUSIZ0
MEnemyNormal
 ifconst R32_WIDE
 lda s0kind
 cmp #R32_WIDE
 bne MNotWide
 lda #$25
 ldx s0size
 cpx #2
 bne MWideSet
 lda #$27
MWideSet
 sta NUSIZ0
MNotWide
 endif
 ldx s0kind
 lda SpriteColor,x
 sta COLUP0
 lda #R32_CMedkit
 ifconst R32_KEYS
 ldx s1top
 cpx #100
 bcc MItemDone ; medkit (44 / 46)
 lda #R32_CExit ; exit (230 / 232)
 cpx #200
 bcs MItemDone
 lda #R32_CKey ; key (160 / 162)
MItemDone
 endif
 sta COLUP1
 lda #$20
 ldx s1size
 cpx #2
 bne MMedNormal
 lda #$25
MMedNormal
 sta NUSIZ1
MSPositions
 lda s0x
 ifconst R32_WIDE
 ldx s0kind
 cpx #R32_WIDE
 bne MCentred
 ldx s0size
 sec
 sbc MWideOff-1,x
 bcs MCentred
 lda #0
MCentred
 endif
 ldx #0
 jsr Position
 lda s1x
 ldx #1
 jsr Position
 lda #28 ; player marker: centre cell of the minimap (map starts at pixel 20)
 ldx #2
 jsr Position
 lda status
 cmp #2
 bcs MEndSight
 lda #79
 bne MPositionSight
MEndSight
 lda #159
MPositionSight
 ldx #3
 jsr Position
 sta WSYNC
 sta HMOVE
 lda #0
 sta GRP0
 sta GRP1
 sta ENAM0
 sta ENAM1
 sta PF0
 lda #1
 sta CTRLPF
 ldx level
 lda WallColor,x
 ldx status
 cpx #2
 bne MCheckWin
 lda #R32_CDefeat
MCheckWin
 cpx #3
 bne MWallSet
 lda #R32_CVictory
MWallSet
 sta COLUPF
 rts
MEndSprites
 ; End glyphs use both quad-width players, not an extra cartridge.
 lda #0
 ldx #59
MEndClear
 sta r0,x
 dex
 bpl MEndClear
 lda #$27
 sta NUSIZ0
 lda #7
 sta NUSIZ1
 lda #R32_CDefeatText
 ldx status
 cpx #3
 bne MEndColor
 lda #R32_CVictory
MEndColor
 sta COLUP0
 sta COLUP1
 lda #48
 sta s0x
 lda #80
 sta s1x
 jmp MSPositions
SetupPointers
 lda status
 cmp #2
 bcc MSPLive
 ifconst R32_FX
 lda #112
 else
 lda #100
 endif
 sta ptr
 sta ptr2
 lda #>SpriteSkullFar
 ldx #>SpriteSkullNear
 ldy status
 cpy #3
 bne MSPEndGlyph
 lda #>SpriteVelFar
 ldx #>SpriteVelNear
MSPEndGlyph
 sta ptr+1
 stx ptr2+1
 jmp MSPHud
MSPLive
 lda #0
 sta ptr
 sta ptr2
 lda #>SpriteVelFar
 sta ptr+1
 lda #>SpriteMedFar
 sta ptr2+1
 lda s0size
 beq MSPMed
 ifconst R32_FX
 lda #56
 else
 lda #44
 endif
 ldx s0size
 cpx #2
 bne MSPEnemyPtr
 ifconst R32_FX
 lda #0 ; the near pages hold the art stretched, from the top of the page
 else
 lda #48
 endif
MSPEnemyPtr
 sta ptr
 ifconst R32_FX
 lda SC_R+SCHit
 and #2
 beq MSPShow
 lda #0
 sta ptr
 beq MSPMed
MSPShow
 lda SC_R+SCFrame
 and #16
 beq MSPStill
 lda ptr
 bne MSPFarStep
 lda #70 ; near: the second frame is 176 bytes on (70 + the 106 below)
MSPFarStep
 clc
 adc #106
 sta ptr
MSPStill
 endif
 lda s0kind
 asl
 clc
 adc s0size
 tax
 lda SpriteHi-1,x
 sta ptr+1
MSPMed
 lda s1size
 beq MSPHud
 lda #80
 sec
 sbc s1top
 sta ptr2
 lda s1size
 cmp #2
 bne MSPHud
 lda #>SpriteMedNear
 sta ptr2+1
MSPHud
 ldx level
 lda WallDark,x
 sta tx
 lda WallColor,x
 sta ty
 ldx health
 lda HPbits,x
 sta mask
 lda stagecount
 sec
 sbc kills
 tax
 lda KillBits,x
 sta inv
 lda #8
 sta paircount
 rts
Position
 sta WSYNC
 sec
MPosLoop
 sbc #15
 bcs MPosLoop
 eor #7
 asl
 asl
 asl
 asl
 sta HMP0,x
 sta RESP0,x
 rts
RenderRows
 ifconst R32_FX ; 56 rows, the same ten wall heights squeezed
 .byte 9,9,9,8,8,8,7,7,7,6,6,6,5,5,4,4,4,3,3,3,2,2,2,1,1,0,0,0
 .byte 0,0,0,1,1,2,2,2,3,3,3,4,4,4,5,5,6,6,6,7,7,7,8,8,8,9,9,9
 else
 .byte 9,9,9,9,8,8,8,8,7,7,7,7,6,6,6,6,5,5,5,5,4,4,4,4,3,3,3,3,2,2,2,2,1,1,1,1,0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,6,6,6,6,7,7,7,7,8,8,8,8,9,9,9,9
 endif
Background
 .byte 144,144,144,144,144,144,144,144,146,146,146,146,146,146,146,146,146,146,146,146,144,144,144,144,144,144,144,144,128,128,128,128,128,128,128,128,0,0,0,0,0,0,0,0,2,2,2,2,2,2,2,2,4,4,4,4,4,4,4,4,4,4,4,4,6,6,6,6,6,6,6,6,6,6,6,6,8,8,8,8
WallColor .byte $9c,$4c,$6c
WallDark .byte $96,$46,$66
SpriteColor .byte $2e,$0e,$1e
SpriteHi
 .byte >SpriteVelFar,>SpriteVelNear,>SpriteSkullFar,>SpriteSkullNear,>SpriteKingFar,>SpriteKingNear
TorchL .byte $00,$80,$c0,$e0,$c0,$80,$80,$80,$80,$c0,$c0
TorchR .byte $10,$30,$30,$70,$30,$10,$10,$10,$10,$30,$30
TorchColor .byte $1e,$2e,$2c,$3a,$2e,$0c,$f4,$f4,$f2,$f4,$f4
TorchColorFlash .byte $0e,$1e,$1e,$2e,$1e,$0e,$f4,$f4,$f2,$f4,$f4
 ifconst R32_WIDE
 ifconst R32_FX
MWideOff .byte 4,0 ; half of the added width, far / near (close up everybody is quad already)
 else
MWideOff .byte 4,8 ; half of the added width, far / near
 endif
 endif
KillBits .byte 0,1,3,7,15,31,63,127
HPbits
 .byte 0,128,128,128,128,128,128,128,128,128,128,128,128,192,192,192
 .byte 192,192,192,192,192,192,192,192,192,192,224,224,224,224,224,224
 .byte 224,224,224,224,224,224,240,240,240,240,240,240,240,240,240,240
 .byte 240,240,240,248,248,248,248,248,248,248,248,248,248,248,248,252
 .byte 252,252,252,252,252,252,252,252,252,252,252,252,254,254,254,254
 .byte 254,254,254,254,254,254,254,254,255,255,255,255,255,255,255,255
 .byte 255,255,255,255,255
TorchRadarRow .byte 0,0,1,1,2,2,4,4,5,5,9
 ifconst R32_GUN2
 .byte 0,0,1,1,2,2,4,4,5,5,9
 endif
 if R32_CUSTOM_ASSETS
 include "sprites.inc"
 else
 include "ray32/defaults/sprites.inc"
 endif
 ; Heading arrows (kept after the page-aligned sprite tables, so they use the bank's spare bytes instead of pushing a page).
 ; 4x5 cells on PF0 (bit 4..7 = pixels 0-3, 4-7, 8-11, 12-15); the map starts at pixel 20, so a gap separates them.
 ; 11 bytes per heading (E, S, W, N): the 11 double-scanline entries of the weapon strip, two per cell row.
 ; (A page crossing costs one cycle on some lines; the two nops removed from each line leave room for it.)
 ifnconst R32_FX
RadarArrow
 ifconst R32_FX ; the FX strip shows 9 entries, not 11: arrows drawn to fit
 .byte $40,$c0,$c0,$f0,$f0,$f0,$c0,$c0,$40,0,0 ; east
 .byte $60,$60,$60,$60,$60,$f0,$f0,$60,$60,0,0 ; south
 .byte $20,$30,$30,$f0,$f0,$f0,$30,$30,$20,0,0 ; west
 .byte $60,$60,$f0,$f0,$60,$60,$60,$60,$60,0,0 ; north
 ifconst R32_GUN2 ; second copy, for the second weapon
 .byte $40,$c0,$c0,$f0,$f0,$f0,$c0,$c0,$40,0,0 ; east
 .byte $60,$60,$60,$60,$60,$f0,$f0,$60,$60,0,0 ; south
 .byte $20,$30,$30,$f0,$f0,$f0,$30,$30,$20,0,0 ; west
 .byte $60,$60,$f0,$f0,$60,$60,$60,$60,$60,0,0 ; north
 endif
 else
 .byte $40,$40,$c0,$c0,$f0,$f0,$c0,$c0,$40,$40,0 ; east
 .byte $60,$60,$60,$60,$60,$60,$f0,$f0,$60,$60,0 ; south
 .byte $20,$20,$30,$30,$f0,$f0,$30,$30,$20,$20,0 ; west
 .byte $60,$60,$f0,$f0,$60,$60,$60,$60,$60,$60,0 ; north
 endif
 endif
