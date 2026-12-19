 if (* & $1FFF) > 7952
 echo "*** RAY32 ERROR: bank too big for the rules call block. Remove about", ((* & $1FFF) - 7952), "bytes"
 err
 endif
 echo "RAY32 FX: free before the call block", (7952 - (* & $1FFF))
 ds (7952 - (* & $1FFF)), 0
 lda $1FEA
 jsr [R32Move & $FFFF]
 lda $1FE5
 rts
 lda $1FEA
 jsr [R32CollectMed & $FFFF]
 lda $1FE5
 rts
 lda $1FEA
 jsr [R32Chase & $FFFF]
 lda $1FE5
 rts
 lda $1FE4
 jsr [R32_Step2D & $FFFF]
 lda $1FE5
 rts
 lda $1FE4
 jsr [R32_Aim2D & $FFFF]
 lda $1FE5
 rts
 lda $1FE4
 jsr [R32_Near2D & $FFFF]
 lda $1FE5
 rts
 ldx R32_level
 lda $1FEC,x
 jsr [R32_HuntCode & $FFFF]
 lda $1FE5
 rts
 lda $1FEA
 jmp [R32Yield & $FFFF]
 lda $1FE5
 jmp [R32_RulesTop & $FFFF]
 ds (8040 - (* & $1FFF)), 0
 lda $1FE2
 jmp [R32_FxInit & $FFFF]
 ds (8046 - (* & $1FFF)), 0
 lda $1FE2
 jmp [R32_FxFrame & $FFFF]
 ds (8052 - (* & $1FFF)), 0
 lda $1FE2
 jmp [R32_HudKernel & $FFFF]
 ds (8058 - (* & $1FFF)), 0
 lda $1FE3
 jmp [R32_MusicTick & $FFFF]
 ds (8064 - (* & $1FFF)), 0
 lda $1FE4
 jmp [R32_View2D & $FFFF]
 ds (8070 - (* & $1FFF)), 0
 lda $1FE5
 jmp [R32_RulesTop & $FFFF]
