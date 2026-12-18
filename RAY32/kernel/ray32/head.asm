 processor 6502
 include "ray32/tia.inc"
 include "ray32/layout.inc"
 include "2600basic_variable_redefs.h"
 ifnconst R32_CUSTOM_ASSETS
R32_CUSTOM_ASSETS = 0
 endif
 ORG $0000
 RORG $f000
 include "ray32/ray0.inc"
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
 include "ray32/ray1.inc"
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
 include "ray32/game.inc"
