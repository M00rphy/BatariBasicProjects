GEntry
 lda status
 cmp #1
 beq GInit
 cmp #0
 if MAILSIZE >= 8
 bne GNotPlay
 jmp GPlay
GNotPlay
 else
 beq GPlay
 endif
 jmp MainReturn
GInit
 ifconst R32_FX
 lda #1
 sta SC_W+SCFresh
 endif
 if R32_CUSTOM_LEVELS ; r32 level: start x,y
 ldx level
 lda R32_StartX,x
 sta px
 lda R32_StartY,x
 sta py
 lda R32_StartA,x
 sta angle
 else
 lda #24
 sta px
 sta py
 lda #0
 sta angle
 endif
 lda #100
 sta health
 lda #0
 sta kills
 sta tick
 sta cooldown
 sta medmask
 sta flash
 sta s0size
 sta s1size
 sta castMode
 sta status
 ldx level
 lda GCount,x
 sta stagecount
 lda GEnemyLo,x
 sta ptr
 lda GEnemyHi,x
 sta ptr+1
 lda GHPLo,x
 sta ptr2
 lda GHPHi,x
 sta ptr2+1
 ldy #SLOTS-1
GInitEnemies
 lda (ptr),y
 sta enemy,y
 lda (ptr2),y
 sta ehp,y
 dey
 bpl GInitEnemies
 if MAILSIZE >= 8
 ; Continuity: a host game may leave the hero's pose in the mailbox:
 ; mail+4 = px (0 = none), mail+5 = py, mail+6 = angle, mail+7 = health
 lda mail+4
 beq GNoRestore
 jsr GMapPointer
 lda mail+5
 and #$f0
 sta tmp
 lda mail+4
 lsr
 lsr
 lsr
 lsr
 ora tmp
 tay
 lda (ptr),y
 bne GNoRestore
 lda mail+4
 sta px
 lda mail+5
 sta py
 lda mail+6
 sta angle
 lda mail+7
 beq GNoRestore
 sta health
GNoRestore
 lda #0
 sta mail+4
 endif
 jmp GNewSweep
GPlay
 inc sweeps
 inc tick
 ; retain the ray results for display; combat uses the same nearest visible entity.
 ifconst R32_FX
 lda SC_R+SCHit
 beq GClear
 ldx target
 bmi GHold
 lda ehp,x
 beq GHold
GClear
 endif
 lda #0
 sta s0size
 ifconst R32_FX
GHold
 lda #0
 endif
 sta s1size
 lda target
 cmp #255
 beq GDrawMed
 tax
 lda ehp,x
 beq GDrawMed
 lda #0
 sta s0kind
 lda level
 cmp #1
 bne GCheckBoss
 cpx #3
 bcc GCheckBoss
 lda #1
 sta s0kind
GCheckBoss
 lda level
 cmp #2
 bne GEnemySize
 cpx #2
 bne GEnemySize
 lda #2
 sta s0kind
GEnemySize
 ldx tray
 ifconst R32_FX
 jsr FxAim
 ldx tray
 endif
 lda GRayX,x
 sec
 sbc #4
 sta s0x
 lda #1
 sta s0size
 lda tdist
 cmp #25
 bcs GDrawMed
 lda #2
 sta s0size
 lda s0x
 sec
 ifconst R32_FX ; close up the sprite is 32 pixels wide: centre it and keep it on screen
 sbc #12
 else
 sbc #4
 endif
 bcs GSetEnemyX
 lda #0
GSetEnemyX
 ifconst R32_FX
 cmp #125
 bcc GEnemyXOk
 lda #124
GEnemyXOk
 endif
 sta s0x
GDrawMed
 lda medtarget
 cmp #255
 beq GTrigger
 ifconst R32_FX
 ldx level
 lda GMedLo,x
 sta ptr
 lda GMedHi,x
 sta ptr+1
 ldy medtarget
 lda (ptr),y
 jsr FxCell
 jsr FxBearing
 pha
 ifconst R32_KEYS
 lda #0
 ldx level
 cpx #R32_KEYS
 bcs GPlain
 ldx medtarget
 bmi GPlain
 lda GItemArt,x
GPlain
 sta tmp
 endif
 pla
 tax
 else
 ldx mray
 endif
 lda GRayX,x
 sec
 sbc #4
 sta s1x
 lda #1
 sta s1size
 ifconst R32_FX
 lda #31 ; first view row of an item on the floor (56-row view)
 else
 lda #44
 endif
 ifconst R32_KEYS
 sec
 sbc tmp
 endif
 sta s1top
 lda mdist
 cmp #25
 bcs GTrigger
 lda #2
 sta s1size
 ifconst R32_FX
 lda #33
 else
 lda #46
 endif
 ifconst R32_KEYS
 sec
 sbc tmp
 endif
 sta s1top
 lda s1x
 sec
 sbc #4
 bcs GSetMedX
 lda #0
GSetMedX
 sta s1x
GTrigger
 jmp game ; bB-generated game policy, called at a completed ray sweep.
R32Move
.R32Move
 ifconst R32_FX
 lda angle
 and #63
 sta angle
 lsr
 tax
 else
 lda angle
 and #31
 sta angle
 tax
 endif
 lda SWCHA
 and #$10
 beq GMoving
 lda SWCHA
 and #$20
 beq GBackward
 jmp GPickup
GBackward
 txa
 eor #16
 tax
GMoving
 lda GMoveX,x
 sta dx
 lda GMoveY,x
 sta dy
 jsr GMapPointer
 lda px
 clc
 adc dx
 sta tx
 ; X axis with margin at wall
 lda dx
 bmi GMarginXN
 lda tx
 clc
 adc #2
 jmp GTestX
GMarginXN
 lda tx
 sec
 sbc #2
GTestX
 lsr
 lsr
 lsr
 lsr
 sta tmp
 lda py
 and #$f0
 ora tmp
 tay
 lda (ptr),y
 bne GTryY
 jsr GPlayerFree
 bcc GTryY
 lda tx
 cmp px
 beq GTryY
 sta px
 lda #0
 sta castMode
GTryY
 lda py
 clc
 adc dy
 sta ty
 lda dy
 bmi GMarginYN
 lda ty
 clc
 adc #2
 jmp GTestY
GMarginYN
 lda ty
 sec
 sbc #2
GTestY
 and #$f0
 sta tmp
 lda px
 lsr
 lsr
 lsr
 lsr
 ora tmp
 tay
 lda (ptr),y
 bne GPickup
 jsr GPlayerFree
 bcc GPickup
 lda ty
 cmp py
 beq GPickup
 sta py
 lda #0
 sta castMode
GPickup
 lda px
 lsr
 lsr
 lsr
 lsr
 sta tmp
 lda py
 and #$f0
 ora tmp
 sta cell
 rts
 ifconst R32_KEYS
GItemArt .byte 0,70,140 ; medkit, exit, key
 endif
R32CollectMed
.R32CollectMed
 ldx level
 lda GMedLo,x
 sta ptr
 lda GMedHi,x
 sta ptr+1
 ldy #2
GMedLoop
 lda (ptr),y
 cmp cell
 bne GMedNext
 lda GBit,y
 and medmask
 bne GMedNext
 lda GBit,y
 ora medmask
 sta medmask
 rts
GMedNext
 dey
 bpl GMedLoop
 rts
 ifconst R32_FX
; FX: the ray that first touches a cell is not where the enemy stands (the sprite jumped from side to
; side and shots missed). Replace `tray` by the ray that points at the enemy itself: angles in 256
; units per turn are exactly one ray each. Drawing and the hit test both use tray.
FxAim
 ldx target
 lda enemy,x
 jsr FxCell
 cpx SC_R+SCSmT
 bne FGSnap
 lda SC_R+SCSmX
 sec
 sbc tmp
 clc
 adc #16
 cmp #33
 bcs FGSnap ; more than one cell away: do not glide
 lda SC_R+SCSmY
 sec
 sbc mask
 clc
 adc #16
 cmp #33
 bcs FGSnap
 lda SC_R+SCSmX
 cmp tmp
 beq FGY
 bcs FGXdown
 adc #2
 bne FGXset
FGXdown
 sbc #2
FGXset
 sta SC_W+SCSmX
FGY
 lda SC_R+SCSmY
 cmp mask
 beq FGDone
 bcs FGYdown
 adc #2
 bne FGYset
FGYdown
 sbc #2
FGYset
 sta SC_W+SCSmY
 jmp FGDone
FGSnap
 stx SC_W+SCSmT
 lda tmp
 sta SC_W+SCSmX
 lda mask
 sta SC_W+SCSmY
FGDone
 lda SC_R+SCSmX
 sta tmp
 lda SC_R+SCSmY
 sta mask
 jsr FxBearing
 sta tray
 rts
; A = cell -> its centre in tmp (x) and mask (y); keeps X
FxCell
 tay
 asl
 asl
 asl
 asl
 ora #8
 sta tmp
 tya
 and #$f0
 ora #8
 sta mask
 rts
; A = the ray (0..31) that points at tmp, mask
FxBearing
 lda tmp
 ldy #0
 sec
 sbc px
 bcs FAdx
 eor #255
 adc #1
 iny
FAdx
 sta dx
 sty stepx ; 1 = enemy to the west
 lda mask
 ldy #0
 sec
 sbc py
 bcs FAdy
 eor #255
 adc #1
 iny
FAdy
 sta dy
 sty stepy ; 1 = enemy to the north
 ; tmp = larger, A = smaller, mask = smaller * 32 / larger
 ldy #0
 lda dx
 cmp dy
 bcs FAxm
 iny
 ldx dy
 stx tmp
 bne FAdiv
FAxm
 sta tmp
 lda dy
FAdiv
 ldx #5
FAloop
 asl
 bcs FAsub
 cmp tmp
 bcc FAno
FAsub
 sbc tmp
 sec
FAno
 rol mask
 dex
 bne FAloop
 lda mask
 and #31
 tax
 lda FxAtan,x
 cpy #0
 beq FAq
 eor #255
 sec
 adc #64 ; 64 - a
FAq
 ldx stepx
 beq FAe
 eor #255
 sec
 adc #128 ; 128 - a
FAe
 ldx stepy
 beq FAs
 eor #255
 clc
 adc #1
FAs
 sta tmp
 lda angle
 asl
 asl
 ifnconst R32_FX
 asl
 endif
 sta mask
 lda tmp
 sec
 sbc mask
 clc
 adc #16
 cmp #32
 bcc FAset
 cmp #144
 lda #31
 bcc FAset
 lda #0
FAset
 rts
FxAtan
 .byte 0,1,3,4,5,6,8,9,10,11,12,13,15,16,17,18,19,20,21,22,23,24,25,25,26,27,28,29,29,30,31,31
 endif
R32Chase
.R32Chase
 ldx target
 lda enemy,x
 sta hit
 and #15
 sta tx
 lda cell
 and #15
 cmp tx
 beq GMoveEnemyY
 bcc GEnemyLeft
 lda hit
 clc
 adc #1
 jmp GCheckEnemyX
GEnemyLeft
 lda hit
 sec
 sbc #1
GCheckEnemyX
 sta ty
 jsr GEnemyFree
 bcc GMoveEnemyY
 lda ty
 sta enemy,x
 jmp GChaseReturn
GMoveEnemyY
 lda hit
 and #$f0
 sta tx
 lda cell
 and #$f0
 cmp tx
 beq GChaseReturn
 bcc GEnemyUp
 lda hit
 clc
 adc #16
 jmp GCheckEnemyY
GEnemyUp
 lda hit
 sec
 sbc #16
GCheckEnemyY
 sta ty
 jsr GEnemyFree
 bcc GChaseReturn
 lda ty
 sta enemy,x
GChaseReturn
 rts
R32Yield
.R32Yield
GNewSweep
 lda status
 bne GResetRay
 lda castMode
 cmp #2
 bne GMaybeShiftLeft
 jsr GShiftRight
 jmp GResetRay
GMaybeShiftLeft
 cmp #3
 bne GResetRay
 jsr GShiftLeft
GResetRay
 lda #0
 sta ray
 lda #255
 sta target
 sta tdist
 sta medtarget
 sta mdist
 lda #0
 sta tray
 sta mray
 jmp MainReturn
GEnd
 lda #0
 sta s0size
 sta s1size
 sta AUDV0
 jmp GNewSweep
GMapPointer
 ldy level
 lda GMapHi,y
 sta ptr+1
 lda #0
 sta ptr
 rts
GPlayerFree
 ; The collision cell may not contain a live enemy. Y is the candidate.
 tya
 ldy #SLOTS-1
GPCheck
 cmp enemy,y
 bne GPNext
 ldx ehp,y
 bne GBlocked
GPNext
 dey
 bpl GPCheck
 sec
 rts
GEnemyFree
 jsr GMapPointer
 ldy ty
 lda (ptr),y
 bne GBlocked
 lda ty
 cmp cell
 beq GBlocked
 ldy #SLOTS-1
GCheckOverlap
 cpy target
 beq GNextOverlap
 cmp enemy,y
 bne GNextOverlap
 pha
 lda ehp,y
 beq GOverlapFree
 pla
 jmp GBlocked
GOverlapFree
 pla
GNextOverlap
 dey
 bpl GCheckOverlap
 sec
 rts
GBlocked
 clc
 rts
 ; The original fork mentions reusing rays for pure rotation.
 ; Here a heading step equals exactly eight angular ray samples.
 ; Shift the previous 24 rays by one PF byte group, reverse bit order
 ; between PF1/PF2, then cast the 8 new rays and resample old entities.
GShiftRight
 ldy #9
GSRRows
 lda r2,y
 tax
 lda GReverse,x
 sta r3,y
 lda r1,y
 tax
 lda GReverse,x
 sta r2,y
 lda r0,y
 tax
 lda GReverse,x
 sta r1,y
 lda #0
 sta r0,y
 dey
 bpl GSRRows
 ldx #11
GSRHeights
 lda RayHeights,x
 sta RayHeights+4,x
 dex
 bpl GSRHeights
 lda RayHeights+4
 and #$f0
 sta tmp
 lsr
 lsr
 lsr
 lsr
 sta height
 ora tmp
 sta RayHeights
 sta RayHeights+1
 sta RayHeights+2
 sta RayHeights+3
 ldy #9
GSRSeed
 lda #0
 cpy height
 bcs GSRSeedWrite
 lda #255
GSRSeedWrite
 sta r0,y
 dey
 bpl GSRSeed
 ldx ColorsData+2
 lda GReverse,x
 sta ColorsData+3
 ldx ColorsData+1
 lda GReverse,x
 sta ColorsData+2
 ldx ColorsData
 lda GReverse,x
 sta ColorsData+1
 lda ColorsData+1
 and #1
 beq GSRSeedColor
 lda #255
GSRSeedColor
 sta ColorsData
 lda s0x
 clc
 adc #32
 cmp #144
 bcs GSRHideE
 sta s0x
 jmp GSRMed
GSRHideE
 lda #0
 sta s0size
GSRMed
 lda s1x
 clc
 adc #32
 cmp #144
 bcs GSRHideM
 sta s1x
 rts
GSRHideM
 lda #0
 sta s1size
 rts
GShiftLeft
 ldy #9
GSLRows
 lda r1,y
 tax
 lda GReverse,x
 sta r0,y
 lda r2,y
 tax
 lda GReverse,x
 sta r1,y
 lda r3,y
 tax
 lda GReverse,x
 sta r2,y
 lda #0
 sta r3,y
 dey
 bpl GSLRows
 ldx #0
GSLHeights
 lda RayHeights+4,x
 sta RayHeights,x
 inx
 cpx #12
 bcc GSLHeights
 lda RayHeights+11
 and #$0f
 sta height
 asl
 asl
 asl
 asl
 ora height
 sta RayHeights+12
 sta RayHeights+13
 sta RayHeights+14
 sta RayHeights+15
 ldy #9
GSLSeed
 lda #0
 cpy height
 bcs GSLSeedWrite
 lda #255
GSLSeedWrite
 sta r3,y
 dey
 bpl GSLSeed
 ldx ColorsData+1
 lda GReverse,x
 sta ColorsData
 ldx ColorsData+2
 lda GReverse,x
 sta ColorsData+1
 ldx ColorsData+3
 lda GReverse,x
 sta ColorsData+2
 lda ColorsData+2
 and #1
 beq GSLSeedColor
 lda #255
GSLSeedColor
 sta ColorsData+3
 lda s0x
 sec
 sbc #32
 bcc GSLHideE
 cmp #8
 bcc GSLHideE
 sta s0x
 jmp GSLMed
GSLHideE
 lda #0
 sta s0size
GSLMed
 lda s1x
 sec
 sbc #32
 bcc GSLHideM
 cmp #8
 bcc GSLHideM
 sta s1x
 rts
GSLHideM
 lda #0
 sta s1size
 rts
GBit .byte 1,2,4
GRadar
 lda px
 lsr
 lsr
 lsr
 lsr
 sta tmp
 lda py
 lsr
 lsr
 lsr
 lsr
 sec
 sbc #1
 tax
 lda RadarRow,x
 clc
 adc tmp
 tay
 ldx level
 lda RadarLo,x
 sta ptr
 lda RadarHi,x
 sta ptr+1
 ldx #0
MRadarLoop
 lda (ptr),y
 lsr ; map one cell (4 px) to the right: the heading arrow gets pixels 0-15
 sta dx,x
 tya
 clc
 adc #12
 tay
 inx
 cpx #5
 bcc MRadarLoop
 ; Remap the last two rows to X indexes whose bit 1 is clear. X
 ; also controls ENAM0, so row 2 alone lights the green player marker.
 lda cell
 sta hit
 lda stepy
 sta cell
 lda #0
 sta height
 ; Heading for the arrow drawn beside the map (main loop reads it from `row`):
 ; 11 bytes per heading in RadarArrow, order east, south, west, north.
 lda angle
 clc
 ifconst R32_FX
 adc #8
 and #63
 lsr
 else
 adc #4
 and #31
 endif
 lsr
 lsr
 lsr
 sta tmp
 asl
 asl
 asl
 clc
 adc tmp
 adc tmp
 adc tmp
 sta row
 jmp MainReturn
MRadarEast
 lda stepx
 ora #$10
 sta stepx
 jmp MainReturn
MRadarSouth
 lda cell
 ora #$20
 sta cell
 jmp MainReturn
MRadarWest
 lda stepx
 ora #$40
 sta stepx
 jmp MainReturn
