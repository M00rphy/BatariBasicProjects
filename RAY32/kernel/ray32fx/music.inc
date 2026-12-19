; At Doom's Gate: riff on channel 1, drums on channel 0. One call per frame (vertical blank).
; 16th note = 5.58 frames: SCBeat accumulates 46/256 step per frame.
MusicTick
 lda SC_R+SCBeat
 clc
 adc #46
 sta SC_W+SCBeat
 bcc MTNotes
 lda SC_R+SCStep
 clc
 adc #1
 sta SC_W+SCStep
 lda SC_R+SCStep+1
 adc #0
 and #1
 sta SC_W+SCStep+1
MTNotes
 ldx SC_R+SCStep
 lda SC_R+SCStep+1
 bne MTSecond
 lda MusA0,x
 sta tx
 lda MusB0,x
 sta ty
 jmp MTPlay
MTSecond
 lda MusA1,x
 sta tx
 lda MusB1,x
 sta ty
MTPlay
 lda tx
 ldx #1
 jsr MTVoice
 ldx SC_R+SCSfx
 beq MTShot
 lda SfxTab,x
 beq MTSfxEnd
 and #15
 sta AUDV0
 lda SfxTab,x
 lsr
 lsr
 lsr
 lsr
 sta AUDC0
 lda SfxTab+1,x
 sta AUDF0
 inx
 inx
 stx SC_W+SCSfx
 jmp MTDone
MTSfxEnd
 sta SC_W+SCSfx
MTShot
 lda flash ; the shot owns channel 0 while it sounds
 bne MTDone
 lda ty
 ldx #0
 jsr MTVoice
MTDone
 jmp MainReturn

; A = step byte, X = channel. Top bits: 00 rest, 01 attack, 10 hold, 11 drum.
MTVoice
 cmp #$c0
 bcs MTDrum
 cmp #$40
 bcc MTRest
 tay
 and #$1f
 sta AUDF0,x
 lda VoiceC,x
 sta AUDC0,x
 cpy #$80
 bcs MTHold
 ; a one-frame gap on each attack separates repeated notes
 lda SC_R+SCBeat
 cmp #46
 bcc MTRest
MTHold
 lda VoiceVol,x
 bne MTVol
MTDrum
 and #3
 tay
 lda DrumC,y
 sta AUDC0,x
 lda DrumF,y
 sta AUDF0,x
 lda SC_R+SCBeat
 cmp #92
 bcs MTRest
 lda DrumV,y
 bne MTVol
MTRest
 lda #0
MTVol
 sta AUDV0,x
 rts
VoiceC .byte 1,1
VoiceVol .byte 0,11
DrumC .byte 8,8,8
DrumF .byte 31,8,2
DrumV .byte 12,8,5
 include "fxmusic.inc"
 include "fxsfx.inc"
