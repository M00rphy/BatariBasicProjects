R32BasicEnd
 if R32_CUSTOM_ASSETS
 include "radar.inc"
 else
 include "ray32/defaults/radar.inc"
 endif
 if R32_CUSTOM_ASSETS
 include "gamedata.inc"
 else
 include "ray32/defaults/gamedata.inc"
 endif
R32Bank2End
scoretable = $ffc0-(R32Bank2End-R32BasicEnd)
 echo "Bank 2 bytes used: ", [*- $f000]d
 if * > $ffc0
  echo ""
  echo "*** RAY32 ERROR: your BASIC code is too big. Remove about", [* - $ffc0]d, "bytes"
  echo "*** (fewer lines/ifs, shorter expressions) and compile again."
  echo ""
  ERR
 else
  echo "RAY32: BASIC code has", [$ffc0 - *]d, "bytes free."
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
 include "ray32/main.inc"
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
