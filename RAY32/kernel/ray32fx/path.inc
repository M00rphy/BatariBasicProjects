; Shortest path to the player: one step of enemy R32_tmp if it is within R32_cell cells.
; The routes are computed at build time (maps never change), so this needs no RAM.
; The same code sits at the same address in the three path banks, one level per bank.
 ldx R32_tmp
 lda R32_ehp,x
 bne .alive
 rts
.alive
 lda R32_enemy,x
 sta R32_tx          ; enemy cell
 lda R32_px
 lsr
 lsr
 lsr
 lsr
 sta R32_ty
 lda R32_py
 and #$f0
 ora R32_ty
 sta R32_ty          ; player cell
 cmp R32_tx
 bne .apart
 rts
.apart
 and #15
 sta R32_hit
 lda R32_tx
 and #15
 sec
 sbc R32_hit
 bcs .dx
 eor #255
 adc #1
.dx
 sta R32_hit         ; columns apart
 lda R32_tx
 lsr
 lsr
 lsr
 lsr
 sta R32_ptr
 lda R32_ty
 lsr
 lsr
 lsr
 lsr
 sec
 sbc R32_ptr
 bcs .dy
 eor #255
 adc #1
.dy
 clc
 adc R32_hit
 cmp R32_cell
 beq .near
 bcs .done           ; too far to notice the player
.near
 ldy R32_tx
 lda .idx,y
 cmp #255
 beq .done
 sta R32_hit         ; floor number of the enemy
 ldy R32_ty
 lda .idx,y
 cmp #255
 beq .done
 tay
 lda .lo,y
 sta R32_ptr
 lda .hi,y
 sta R32_ptr+1
 lda R32_hit
 lsr
 lsr
 tay
 lda (R32_ptr),y     ; four 2-bit directions per byte
 sta R32_ty
 lda R32_hit
 and #3
 tay
 lda R32_ty
.shift
 dey
 bmi .got
 lsr
 lsr
 bpl .shift
.got
 and #3
 tay
 lda R32_tx
 clc
 adc .step,y
 sta R32_ty          ; next cell
 ldy #6
.other
 lda R32_enemy,y
 cmp R32_ty
 bne .free
 lda R32_ehp,y
 bne .done           ; somebody is standing there
.free
 dey
 bpl .other
 lda R32_ty
 sta R32_enemy,x
.done
 rts
.step .byte 1,16,255,240
