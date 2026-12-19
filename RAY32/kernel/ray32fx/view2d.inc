; 2D view of the same game state. SELECT switches views.
; Grid movement: one cell per step, fire shoots along the facing direction.
RowX = $80   ; 12: sprite x per map row
RowT = $8c   ; 12: 0 none, 1..3 enemy kind, 4 medkit
P2X = $98
P2Row = $99
P2N = $9a
View2D
 jsr Prepare2D
 jsr Kernel2D
 jmp MainReturn

Logic2DOver
 jsr Logic2D
 jmp MainReturn

; A = cell. Carry set = wall. Keeps A in cell.
Solid
 sta cell
 ldx level
 lda WHi,x
 sta ptr+1
 lda #0
 sta ptr
 ldy cell
 lda (ptr),y
 lsr
 rts
; carry set = a living enemy stands on cell (X = its slot)
EnemyAt
 ldx #6
EA1
 lda enemy,x
 cmp cell
 bne EA2
 lda ehp,x
 bne EAyes
EA2
 dex
 bpl EA1
 clc
 rts
EAyes
 sec
 rts
PlayerCell
 lda px
 lsr
 lsr
 lsr
 lsr
 sta tmp
 lda py
 and #$f0
 ora tmp
 rts

Logic2D
 inc tick
 ; walk
 ldx SC_R+SCWalk
 beq L2Walk
 dex
 stx SC_W+SCWalk
 jmp L2Fire
L2Walk
 ldx #3
L2Dir
 lda SWCHA
 and DirBit,x
 beq L2Go
 dex
 bpl L2Dir
 jmp L2Fire
L2Go
 lda DirAngle,x
 sta angle
 lda #9
 sta SC_W+SCWalk
 stx dy
 jsr PlayerCell
 ldx dy
 clc
 adc DirStep,x
 jsr Solid
 bcs L2Fire
 jsr EnemyAt
 bcs L2Fire
 lda cell
 asl
 asl
 asl
 asl
 ora #8
 sta px
 lda cell
 and #$f0
 ora #8
 sta py
L2Fire
 lda cooldown
 beq L2CanFire
 dec cooldown
 jmp L2Items
L2CanFire
 bit INPT4
 bmi L2Items
 lda SCAmmoR
 beq L2Items
 sec
 sbc #1
 sta SCAmmoW
 lda #14
 sta cooldown
 lda #3
 sta flash
 lda #8
 sta AUDC0
 lda #5
 sta AUDF0
 lda #8
 sta AUDV0
 lda angle
 clc
 adc #4
 lsr
 lsr
 lsr
 and #3
 tax
 lda ShotStep,x
 sta dx
 jsr PlayerCell
 sta dy
 lda #12
 sta P2N
L2Ray
 lda dy
 clc
 adc dx
 sta dy
 jsr Solid
 bcs L2Items
 jsr EnemyAt
 bcs L2Hit
 dec P2N
 bne L2Ray
 beq L2Items
L2Hit
 dec ehp,x
 bne L2Items
 inc kills
 lda kills
 cmp stagecount
 bne L2Items
 lda level
 cmp #R32_NLEVELS-1
 bne L2Next
 lda #3
 sta status
 rts
L2Next
 inc level
 lda #0
 sta castMode
 lda #1
 sta status
 rts
L2Items
 jsr PlayerCell
 sta cell
 ldx level
 lda WMeds,x
 sta ptr
 lda WMedsHi,x
 sta ptr+1
 ldy #2
L2Med
 lda (ptr),y
 cmp cell
 bne L2MedN
 lda Bit2D,y
 and medmask
 bne L2MedN
 lda health
 cmp #99
 bcc L2Take
 lda SCAmmoR
 cmp #99
 bcs L2MedN
L2Take
 lda Bit2D,y
 ora medmask
 sta medmask
 lda health
 clc
 adc #35
 cmp #100
 bcc L2H
 lda #99
L2H
 sta health
 lda SCAmmoR
 clc
 adc #15
 cmp #100
 bcc L2A
 lda #99
L2A
 sta SCAmmoW
L2MedN
 dey
 bpl L2Med
 ; enemies act twice a second: phase 0 walk, phase 16 bite
 lda tick
 and #31
 cmp #7
 bcc L2Chase
 cmp #16
 beq L2Bite
 rts
L2Bite
 jsr PlayerCell
 sta dy
 ldx #6
L2B1
 lda ehp,x
 beq L2B2
 jsr Delta
 lda stepx
 clc
 adc stepy
 cmp #2
 bcs L2B2
 lda health
 sec
 sbc #4
 bcs L2B3
 lda #0
L2B3
 sta health
 bne L2BDone
 lda #2
 sta status
L2BDone
 rts
L2B2
 dex
 bpl L2B1
 rts
; X = enemy, dy = player cell. stepx/stepy = absolute cell distance.
Delta
 lda enemy,x
 and #15
 sta tx
 lda dy
 and #15
 sec
 sbc tx
 bcs D1
 eor #255
 adc #1
D1
 sta stepx
 lda enemy,x
 lsr
 lsr
 lsr
 lsr
 sta ty
 lda dy
 lsr
 lsr
 lsr
 lsr
 sec
 sbc ty
 bcs D2
 eor #255
 adc #1
D2
 sta stepy
 rts
L2Chase
 sta P2N ; enemy slot 0..6
 jsr PlayerCell
 sta dy
L2C1
 ldx P2N
 lda ehp,x
 beq L2CNext
 jsr Delta
 lda stepx
 clc
 adc stepy
 cmp #2
 bcc L2CNext
 cmp #8
 bcs L2CNext
 lda stepx
 beq L2CY
 lda dy
 and #15
 cmp tx ; carry set = player to the right
 lda enemy,x
 adc #0
 bcs L2CXr
L2CXr
 lda dy
 and #15
 cmp tx
 bcc L2CXl
 lda enemy,x
 clc
 adc #1
 jmp L2CXtry
L2CXl
 lda enemy,x
 sec
 sbc #1
L2CXtry
 jsr TryEnemy
 bcs L2CNext
L2CY
 lda stepy
 beq L2CNext
 ldx P2N
 lda enemy,x
 and #$f0
 sta tmp
 lda dy
 and #$f0
 cmp tmp
 bcc L2CYu
 lda enemy,x
 clc
 adc #16
 jmp L2CYtry
L2CYu
 lda enemy,x
 sec
 sbc #16
L2CYtry
 jsr TryEnemy
L2CNext
 rts
; A = candidate cell for enemy P2N. Carry set = moved.
TryEnemy
 cmp dy
 beq TEno
 jsr Solid
 bcs TEno
 jsr EnemyAt
 bcs TEno
 ldx P2N
 lda cell
 sta enemy,x
 sec
 rts
TEno
 clc
 rts

Prepare2D
 ldx #11
 lda #0
PR1
 sta RowT,x
 sta RowX,x
 dex
 bpl PR1
 jsr PlayerCell
 pha
 and #15
 asl
 asl
 asl
 clc
 adc #32
 sta P2X
 pla
 lsr
 lsr
 lsr
 lsr
 sta P2Row
 ldx level
 lda WMeds,x
 sta ptr
 lda WMedsHi,x
 sta ptr+1
 ldy #2
PRMed
 lda Bit2D,y
 and medmask
 bne PRMedN
 lda (ptr),y
 cmp #255
 beq PRMedN
 pha
 lsr
 lsr
 lsr
 lsr
 tax
 pla
 and #15
 asl
 asl
 asl
 clc
 adc #32
 sta RowX,x
 lda #4
 sta RowT,x
PRMedN
 dey
 bpl PRMed
 ldy #6
PRFoe
 lda ehp,y
 beq PRFoeN
 lda enemy,y
 lsr
 lsr
 lsr
 lsr
 tax
 lda RowT,x
 beq PRPut
 cmp #4
 beq PRPut
 ; two foes on one row take turns
 tya
 clc
 adc SCFrameR
 and #1
 beq PRFoeN
PRPut
 lda enemy,y
 and #15
 asl
 asl
 asl
 clc
 adc #32
 sta RowX,x
 ; shape: the enemy's look from the level data
 sty tmp
 lda level
 asl
 asl
 asl
 ora tmp
 tay
 lda Looks,y
 clc
 adc #1
 sta RowT,x
 ldy tmp
PRFoeN
 dey
 bpl PRFoe
 rts

 align 256
Kernel2D
 lda #0
 sta GRP0
 sta GRP1
 sta ENAM0
 sta ENAM1
 sta PF0
 sta PF1
 sta PF2
 sta NUSIZ0
 sta NUSIZ1
 sta COLUBK
 sta HMCLR
 lda #1
 sta CTRLPF
 lda #$1e
 sta COLUP0
 ldx level
 lda WallC,x
 sta COLUPF
 sec
 lda P2X
 sbc #POS2
 ldx #0
 jsr Pos2
 sta WSYNC
 sta HMOVE
 ldx level
 lda RowBase,x
 sta row
 lda #0
 sta band ; row counter
K2Wait
 lda INTIM
 bmi K2Go
 bne K2Wait
K2Go
 sta WSYNC
 lda #0
 sta VBLANK
 sta HMCLR
K2Row
 ; gap line 1: blank, coarse-position this row's sprite
 ldx band
 lda RowX,x
 sec
 sbc #POS2R
 bcs K2P
 lda #0
K2P
 sta P2N
 sta WSYNC
 lda #0
 sta PF1
 sta PF2
 sta GRP0
 lda P2N
 sec
K2PL
 sbc #15
 bcs K2PL
 eor #7
 asl
 asl
 asl
 asl
 sta HMP1
 sta RESP1
 lda #0
 sta GRP1
 ; gap line 2: fine move, pick shapes and colour
 sta WSYNC
 sta HMOVE
 ldx band
 ldy RowT,x
 lda IconLo,y
 sta ptr2
 lda #>IBlank
 sta ptr2+1
 sta ptr+1
 lda IconC,y
 sta COLUP1
 lda #<IBlank
 cpx P2Row
 bne K2NoMe
 lda angle
 clc
 adc #4
 lsr
 lsr
 lsr
 and #3
 tay
 lda MeLo,y
K2NoMe
 sta ptr
 ldx row
 ldy #9
K2Line
 sta WSYNC
 lda Map1L,x
 sta PF1
 lda Map2L,x
 sta PF2
 lda (ptr),y
 sta GRP0
 lda (ptr2),y
 sta GRP1
 nop
 nop
 nop
 nop
 bit tmp
 lda Map2R,x
 sta PF2
 lda Map1R,x
 sta PF1
 dey
 bpl K2Line
 ; separator line: clear the mirrored playfield before it shows again
 sta WSYNC
 lda #0
 sta PF1
 sta PF2
 sta GRP0
 inc row
 inc band
 lda band
 cmp #12
 beq K2End
 jmp K2Row
K2End
 sta WSYNC
 lda #0
 sta PF1
 sta PF2
 sta GRP0
 sta GRP1
 ldx #FILL2D
K2Fill
 sta WSYNC
 dex
 bne K2Fill
 rts
Pos2
 sta WSYNC
 sec
P2L
 sbc #15
 bcs P2L
 eor #7
 asl
 asl
 asl
 asl
 sta HMP0,x
 sta RESP0,x
 rts
POS2 = 3
POS2R = 39
FILL2D = 35
DirBit .byte $80,$20,$40,$10   ; right, down, left, up
DirAngle .byte 0,8,16,24
DirStep .byte 1,16,255,240
ShotStep .byte 1,16,255,240
Bit2D .byte 1,2,4
IconLo .byte <IBlank,<IVel,<ISkull,<IKing,<IMed
IconC .byte 0,$8a,$0e,$46,$ca
MeLo .byte <IEast,<ISouth,<IWest,<INorth
 include "fxdata2.inc"
