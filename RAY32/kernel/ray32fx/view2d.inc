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

; ---- primitives the game calls in the 2D view ----
; move one cell in the joystick direction (and face it); leaves `cell` = player cell
Step2D
 ldx #3
S2Dir
 lda SWCHA
 and DirBit,x
 beq S2Go
 dex
 bpl S2Dir
 bmi S2Done
S2Go
 lda DirAngle,x
 sta angle
 stx dy
 jsr PlayerCell
 ldx dy
 clc
 adc DirStep,x
 jsr Solid
 bcs S2Done
 jsr EnemyAt
 bcs S2Done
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
S2Done
 jsr PlayerCell
 sta cell
 rts

; first enemy straight ahead before a wall: target (255 = none), tray = centre
Aim2D
 lda #255
 sta target
 lda angle
 clc
 adc #8
 lsr
 lsr
 lsr
 lsr
 and #3
 tax
 lda DirStep,x
 sta dx
 jsr PlayerCell
 sta dy
 lda #12
 sta paircount
A2Ray
 lda dy
 clc
 adc dx
 sta dy
 jsr Solid
 bcs A2Done
 jsr EnemyAt
 bcs A2Hit
 dec paircount
 bne A2Ray
A2Done
 rts
A2Hit
 stx target
 lda #16
 sta tray
 rts

; nearest living enemy: target, tdist = steps * 8 (255 = none); leaves `cell` = player cell
Near2D
 lda #255
 sta target
 sta tdist
 jsr PlayerCell
 sta dy
 ldx #6
N2Loop
 lda ehp,x
 beq N2Next
 jsr Delta
 lda stepx
 clc
 adc stepy
 cmp #8
 bcs N2Next
 asl
 asl
 asl
 cmp tdist
 bcs N2Next
 sta tdist
 stx target
N2Next
 dex
 bpl N2Loop
 jsr PlayerCell
 sta cell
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
 ifconst R32_KEYS
 lda level
 cmp #R32_KEYS
 lda #0
 bcs PRKind
 tya
PRKind
 clc
 adc #4
 else
 lda #4
 endif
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
 lda #MeColor
 sta COLUP0
 ldx level
 lda WallC,x
 ldx SC_R+SCHurt
 beq K2Wall
 lda #R32_CHurt
K2Wall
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
 bit $285 ; already expired: do not wait a whole timer lap
 bmi K2Go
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
 adc #8
 lsr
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
DirAngle .byte 0,16,32,48
DirStep .byte 1,16,255,240
Bit2D .byte 1,2,4
IconLo .byte <IBlank,<IVel,<ISkull,<IKing,<IMed,<IExit,<IKey
MeLo .byte <IEast,<ISouth,<IWest,<INorth
 include "fxdata2.inc"
