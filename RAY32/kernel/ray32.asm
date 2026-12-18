 processor 6502
 include "tia.inc"
 include "layout.inc"
 include "2600basic_variable_redefs.h"
ECHOFIRST SET 0
 ORG $0000
 RORG $f000
 include "ray0.inc"
 echo "Bank 0 bytes used: ", [*- $f000]d
 if * > $ffc0
  ERR
 endif
 ORG $0fc0
 RORG $ffc0
 lda $fff6
 jmp $f000
 lda $fff7
 jmp $f000
 lda $fff8
 jmp $f000
 lda $fff9
 rts
 lda $fff9
 jmp $f000
 nop
 lda $fff8
 jmp GRadar
 ORG $0ffa
 RORG $fffa
 .word ResetCall,ResetCall,ResetCall
 ORG $1000
 RORG $f000
 include "ray1.inc"
 echo "Bank 1 bytes used: ", [*- $f000]d
 if * > $ffc0
  ERR
 endif
 ORG $1fc0
 RORG $ffc0
 lda $fff6
 jmp $f000
 lda $fff7
 jmp $f000
 lda $fff8
 jmp $f000
 lda $fff9
 rts
 lda $fff9
 jmp $f000
 nop
 lda $fff8
 jmp GRadar
 ORG $1ffa
 RORG $fffa
 .word ResetCall,ResetCall,ResetCall
 ORG $2000
 RORG $f000
 include "game.inc"
 echo "Bank 2 bytes used: ", [*- $f000]d
 if * > $ffc0
  ERR
 endif
 ORG $2fc0
 RORG $ffc0
 lda $fff6
 jmp $f000
 lda $fff7
 jmp $f000
 lda $fff8
 jmp $f000
 lda $fff9
 rts
 lda $fff9
 jmp $f000
 nop
 lda $fff8
 jmp GRadar
 ORG $2ffa
 RORG $fffa
 .word ResetCall,ResetCall,ResetCall
 ORG $3000
 RORG $f000
 include "main.inc"
 echo "Bank 3 bytes used: ", [*- $f000]d
 if * > $ffc0
  ERR
 endif
 ORG $3fc0
 RORG $ffc0
 lda $fff6
 jmp $f000
 lda $fff7
 jmp $f000
 lda $fff8
 jmp $f000
 lda $fff9
 rts
 lda $fff9
 jmp $f000
 nop
 lda $fff8
 jmp GRadar
 ORG $3ffa
 RORG $fffa
 .word ResetCall,ResetCall,ResetCall
