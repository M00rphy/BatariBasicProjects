; RAY32 FX frame housekeeping, run once per frame in vertical blank.
FxInit
 lda #0
 ldx #127
FIClear
 sta SC_W,x
 dex
 bpl FIClear
 lda #255
 sta SC_W+SCKeyHP
 sta SC_W+SCKeyAmmo
 sta SC_W+SCKeyCnt
 sta SC_W+SCTarget
 sta SC_W+SCAmmoLvl
 lda #2
 sta SC_W+SCSel
 jmp MainReturn

FxFrame
 lda SC_R+SCFrame
 clc
 adc #1
 sta SC_W+SCFrame
 ldx #0
 and #16
 beq FFAnim
 ldx #106
FFAnim
 stx SC_W+SCAnim
 jsr Texture
 jsr Ammo
 jsr ModeSwitch
 jsr Retry
 jsr HudNumbers
 jmp MainReturn

; one wall colour per view row, ten rows per frame after a level change
Texture
 lda level
 cmp SC_R+SCTarget
 beq TXGo
 sta SC_W+SCTarget
 lda #0
 sta SC_W+SCIndex
TXGo
 ldy SC_R+SCIndex
 cpy #80
 bcs TXDone
 ldx level
 lda LevelHue,x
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
 cpy #80
 bcs TXStore
 dec tmp
 bne TXCopy
TXStore
 tya
 sta SC_W+SCIndex
TXDone
 rts

; 60 bullets per level, +15 per medkit; health is shown with two digits.
; The 2D view counts its own shots and medkits.
Ammo
 lda health
 cmp #100
 bcc AMHp
 lda #99
 sta health
AMHp
 ; reload on a new level, a retry or console RESET
 lda SWCHB
 and #1
 beq AMLoad
 lda level
 cmp SC_R+SCAmmoLvl
 beq AMShot
AMLoad
 lda level
 sta SC_W+SCAmmoLvl
 lda #60
 sta SCAmmoW
 lda #0
 sta SC_W+SCPrevMed
AMShot
 lda flash
 cmp SC_R+SCPrevFlash
 sta SC_W+SCPrevFlash
 bcc AMMed
 beq AMMed
 lda SC_R+SCMode
 bne AMMed
 lda SCAmmoR
 beq AMMed
 sec
 sbc #1
 sta SCAmmoW
AMMed
 lda medmask
 cmp SC_R+SCPrevMed
 beq AMEmpty
 sta SC_W+SCPrevMed
 cmp #0
 beq AMEmpty
 lda SC_R+SCMode
 bne AMEmpty
 lda SCAmmoR
 clc
 adc #15
 cmp #100
 bcc AMStore
 lda #99
AMStore
 sta SCAmmoW
AMEmpty
 lda SCAmmoR
 bne AMDone
 lda #2
 sta cooldown ; holds the trigger while empty
AMDone
 rts

; SELECT toggles 2D / 3D; both views share the game state
ModeSwitch
 lda SWCHB
 and #2
 cmp SC_R+SCSel
 beq MSDone
 sta SC_W+SCSel
 cmp #0
 bne MSDone
 lda status
 bne MSDone
 lda SC_R+SCMode
 eor #1
 sta SC_W+SCMode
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

; end screens: fire continues after about one second. Death retries the
; level; victory goes back to the title (restarts the bB program).
Retry
 lda status
 cmp #2
 bcc RTNone
 ldx SC_R+SCEndT
 cpx #60
 bcs RTReady
 inx
 stx SC_W+SCEndT
 rts
RTReady
 bit INPT4
 bmi RTDone
 cmp #3
 beq RTTitle
 lda #0
 sta SC_W+SCEndT
 sta sweeps
 lda #255
 sta SC_W+SCAmmoLvl
 lda #1
 sta status
 rts
RTTitle
 ldx #5
RTCopy
 lda RTStub,x
 sta $80,x
 dex
 bpl RTCopy
 jmp $0080
RTStub .byte $ad,$e0,$1f,$6c,$fc,$1f ; lda bank1 hotspot / jmp (reset)
RTNone
 lda #0
 sta SC_W+SCEndT
RTDone
 rts

HudNumbers
 lda health
 cmp SC_R+SCKeyHP
 beq HU1
 sta SC_W+SCKeyHP
 ldx #HUDHP
 jsr HNumber
HU1
 lda SCAmmoR
 cmp SC_R+SCKeyAmmo
 beq HU2
 sta SC_W+SCKeyAmmo
 ldx #HUDAMMO
 jsr HNumber
HU2
 lda stagecount
 sec
 sbc kills
 cmp SC_R+SCKeyCnt
 beq HU3
 sta SC_W+SCKeyCnt
 ldx #HUDCNT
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

TexLum
 .byte 2,2,0,4,2,2,0,6,4,4,4,0,8,6,6,6
 .byte 6,0,8,6,6,6,6,6,0,8,8,8,8,8,8,8
 .byte 8,0,10,8,8,8,8,8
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
 lda #$1e
 sta COLUP0
 lda #$0e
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
 lda #$04
 sta COLUBK
 jmp HRow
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
IconSkull
 .byte 0,42,118,255,219,219,126,60
IconCross
 .byte 0,56,56,254,254,254,56,56
IconBullet
 .byte 0,124,124,56,56,56,56,16
