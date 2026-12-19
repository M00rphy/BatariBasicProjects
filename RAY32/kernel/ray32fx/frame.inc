; RAY32 FX frame housekeeping, run once per frame in vertical blank.
FxInit
 lda #0
 ldx #127
FIClear
 sta SC_W,x
 dex
 bpl FIClear
 lda #255
 sta SC_W+SCKey1
 sta SC_W+SCKey2
 sta SC_W+SCKey3
 sta SC_W+SCTarget
 jmp MainReturn

FxFrame
 lda SC_R+SCFrame
 clc
 adc #1
 sta SC_W+SCFrame
 lda SC_R+SCHurt
 beq FFHit
 sec
 sbc #1
 sta SC_W+SCHurt
FFHit
 lda SC_R+SCHit
 beq FFRun
 sec
 sbc #1
 sta SC_W+SCHit
FFRun
 jsr Clock
 jsr Texture
 jsr ModeChange
 jsr HudNumbers
 jmp MainReturn

; one "second" every 64 frames while playing (and one extra in every 16, so it keeps real time); RESET clears it
Clock
 lda SWCHB
 and #1
 bne CKRun
 sta SC_W+SCClockS
 sta SC_W+SCClockM
 rts
CKRun
 lda status
 bne CKDone
 lda SC_R+SCFrame
 and #63
 bne CKDone
 lda SC_R+SCClockS
 clc
 adc #1
 tax
 and #15 ; clock-extra
 cmp #15 ; clock-extra
 bne CKSet
 inx
CKSet
 cpx #60
 bcc CKStore
 lda SC_R+SCClockM
 cmp #99
 bcs CKDone
 adc #1
 sta SC_W+SCClockM
 txa
 sbc #59 ; carry is clear here: subtracts 60
 tax
CKStore
 stx SC_W+SCClockS
CKDone
 rts

; one wall colour per view row, ten rows per frame after a level change
Texture
 lda SC_R+SCMode
 bne TXDone
 lda level
 ldx SC_R+SCHurt
 beq TXKey
 ora #$80 ; hurt: the same bricks in red
TXKey
 cmp SC_R+SCTarget
 beq TXGo
 sta SC_W+SCTarget
 lda #0
 sta SC_W+SCIndex
TXGo
 ldy SC_R+SCIndex
 cpy #79
 bcs TXDone
 ldx level
 lda LevelHue,x
 ldx SC_R+SCTarget
 bpl TXHue
 lda #R32_CHurtHue
TXHue
 sta ptr
 lda #10
 sta tmp
TXCopy
 cpy #40
 bcs TXBottom
 tya
 eor #255
 clc
 adc #40
 jmp TXGot
TXBottom
 tya
 sbc #40
TXGot
 tax
 lda TexLum,x
 ora ptr
 sta SC_W+10,y
 iny
 cpy #79
 bcs TXStore
 dec tmp
 bne TXCopy
TXStore
 tya
 sta SC_W+SCIndex
TXDone
 rts

; the game switched views: rebuild the 3D cache from scratch
ModeChange
 lda SC_R+SCMode
 cmp SC_R+SCLastMode
 beq MSDone
 sta SC_W+SCLastMode
 lda #0
 ldx #59
MSClear
 sta $80,x
 dex
 bpl MSClear
 sta s0size
 sta s1size
 sta ray
 sta castMode
 sta tray
 sta mray
 lda #255
 sta target
 sta tdist
 sta medtarget
 sta mdist
MSDone
 rts

HudNumbers
 lda SC_R+SCMode
 bne HU3 ; the 2D view has no HUD: leave that time to the map
 lda SC_R+SCHud1
 cmp SC_R+SCKey1
 beq HU1
 sta SC_W+SCKey1
 ldx #HUDCNT
 jsr HNumber
HU1
 lda SC_R+SCHud2
 cmp SC_R+SCKey2
 beq HU2
 sta SC_W+SCKey2
 ldx #HUDHP
 jsr HNumber
HU2
 lda SC_R+SCHud3
 cmp SC_R+SCKey3
 beq HU3
 sta SC_W+SCKey3
 ldx #HUDAMMO
 jsr HNumber
HU3
 rts

; A = value 0..99, X = SC offset of an 8-byte buffer (row 7 is the top).
HNumber
 ldy #0
HTens
 cmp #10
 bcc HOnes
 sbc #10
 iny
 bne HTens
HOnes
 sta tmp ; ones
 asl
 asl
 adc tmp
 sta tmp ; ones*5
 tya
 sta inv
 asl
 asl
 adc inv
 tay ; tens*5
 lda #0
 sta SC_W,x
 sta SC_W+1,x
 sta SC_W+7,x
 lda #5
 sta inv
 txa
 clc
 adc #6
 tax
HGlyph
 sty mask
 lda FontL,y
 ldy tmp
 ora FontR,y
 sta SC_W,x
 ldy mask
 iny
 inc tmp
 dex
 dec inv
 bne HGlyph
 rts

 include "fxdata0.inc"
HudKernel
 sta WSYNC
 lda #0
 sta GRP0
 sta GRP1
 sta ENAM0
 sta PF0
 sta PF1
 sta PF2
 sta COLUBK
 lda #$06
 sta NUSIZ0
 sta NUSIZ1
 lda #HudColorL
 sta COLUP0
 lda #HudColorR
 sta COLUP1
 lda #HUDX0
 ldx #0
 jsr HPos
 lda #HUDX1
 ldx #1
 jsr HPos
 sta WSYNC
 sta HMOVE
 ldy #7
 sta WSYNC
 lda #HudColorB
 ifconst R32_KEYS
 ldx level
 cpx #R32_KEYS
 bcs HKNoKey
 tax
 lda medmask
 and #4
 beq HKKeep
 ldx #R32_CKeyHud
HKKeep
 txa
HKNoKey
 endif
 ldx SC_R+SCHurt
 beq HKBack
 lda #R32_CHurtHud
HKBack
 sta COLUBK
 lda status
 cmp #3
 beq HKWin
 jmp HRow
HKWin
 jmp HWin
 align 256
HRow
 sta WSYNC
 lda IconSkull,y
 sta GRP0
 lda SC_R+HUDHP,y
 sta GRP1
 lda SC_R+HUDCNT,y
 nop
 nop
 nop
 bit tmp
 sta GRP0
 lda IconCross,y
 nop
 nop
 sta GRP0
 lda IconBullet,y
 nop
 nop
 nop
 nop
 nop
 sta GRP1
 lda SC_R+HUDAMMO,y
 nop
 sta GRP1
 dey
 bpl HRow
 lda #0
 sta GRP0
 sta GRP1
 sta COLUBK
 jmp MainReturn
 align 256
HWin
 sta WSYNC
 lda IconClock,y
 sta GRP0
 lda SC_R+HUDHP,y
 sta GRP1
 lda SC_R+HUDCNT,y
 nop
 nop
 nop
 bit tmp
 sta GRP0
 lda IconSecs,y
 nop
 nop
 sta GRP0
 lda IconStar,y
 nop
 nop
 nop
 nop
 nop
 sta GRP1
 lda SC_R+HUDAMMO,y
 nop
 sta GRP1
 dey
 bpl HWin
 lda #0
 sta GRP0
 sta GRP1
 sta COLUBK
 jmp MainReturn
HPos
 sta WSYNC
 sec
HPosLoop
 sbc #15
 bcs HPosLoop
 eor #7
 asl
 asl
 asl
 asl
 sta HMP0,x
 sta RESP0,x
 rts
HUDX0 = 6
HUDX1 = 86
FontL
 .byte 224,160,160,160,224,64,192,64,64,224
 .byte 224,32,224,128,224,224,32,224,32,224
 .byte 160,160,224,32,32,224,128,224,32,224
 .byte 224,128,224,160,224,224,32,32,64,64
 .byte 224,160,224,160,224,224,160,224,32,224
FontR
 .byte 14,10,10,10,14,4,12,4,4,14
 .byte 14,2,14,8,14,14,2,14,2,14
 .byte 10,10,14,2,2,14,8,14,2,14
 .byte 14,8,14,10,14,14,2,2,4,4
 .byte 14,10,14,10,14,14,10,14,2,14
 align 256
 include "fxicons.inc"
