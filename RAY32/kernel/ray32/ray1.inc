R1Entry
 ; Two 256-entry pages per table: 8 headings × 32 rays.
 ; Direct addressing replaces repeated indirect-pointer construction.
 ifconst R32_FX
 ; 64 headings from the 32-heading tables: the in-between one is the same rays, four places along
 lda angle
 lsr
 sta tmp ; table heading
 lda ray
 bcc R1Index
 adc #3 ; carry set: + 4
 cmp #32
 bcc R1Index
 lda tmp
 and #15
 cmp #15
 beq R1Edge ; the next heading is in the other bank: repeat the last ray
 inc tmp
 lda ray
 sec
 sbc #4
 jmp R1Index
R1Edge
 lda #31
R1Index
 sta inv
 lda tmp
 and #7
 asl
 asl
 asl
 asl
 asl
 ora inv
 tay
 lda tmp
 and #8
 bne R1HighDir
 else
 lda angle
 and #7
 asl
 asl
 asl
 asl
 asl
 ora ray
 tay
 lda angle
 and #8
 bne R1HighDir
 endif
 lda R1X,y
 sta hit
 lda R1Y,y
 sta tmp
 jmp R1DirsReady
R1HighDir
 lda R1X+256,y
 sta hit
 lda R1Y+256,y
 sta tmp
R1DirsReady
 lda hit
 and #$f0
 sta mask
 lda px
 and #15
 ora mask
 tax
 ifconst R32_FX
 lda hit
 lsr
 lsr
 lsr
 lsr
 tay
 lda R1DeltaByCode,y
 else
 lda R1DeltaByCode,x
 endif
 sta dx
 lda hit
 and #1
 bne R1Xneg
 lda #1
 sta stepx
 lda R1Pos,x
 jmp R1Xdone
R1Xneg
 lda #$ff
 sta stepx
 lda R1Neg,x
R1Xdone
 sta tx
 lda tmp
 and #$f0
 sta mask
 lda py
 and #15
 ora mask
 tax
 ifconst R32_FX
 lda tmp
 lsr
 lsr
 lsr
 lsr
 tay
 lda R1DeltaByCode,y
 else
 lda R1DeltaByCode,x
 endif
 sta dy
 lda tmp
 and #1
 bne R1Yneg
 lda #16
 sta stepy
 lda R1Pos,x
 jmp R1Ydone
R1Yneg
 lda #$f0
 sta stepy
 lda R1Neg,x
R1Ydone
 sta ty
 lda px
 lsr
 lsr
 lsr
 lsr
 sta cell
 lda py
 and #$f0
 ora cell
 sta cell
 ldx level
 lda R1MapHi,x
 sta ptr+1
 lda #0
 sta ptr
 ; All geometry rays remain independent; sample entities at 4-column
 ; intervals, with additional rays around the aim point.
 lda ray
 and #3
 beq R1SampleYes
 cmp #2
 bne R1SampleNo
 lda ray
 cmp #12
 bcc R1SampleNo
 cmp #20
 bcs R1SampleNo
R1SampleYes
 lda #1
 sta paircount
 lda R1MedLo,x
 sta ptr2
 lda R1MedHi,x
 sta ptr2+1
 ldy #0
 lda (ptr2),y
 sta mask
 iny
 lda (ptr2),y
 sta inv
 iny
 lda (ptr2),y
 sta height
 jmp R1SampleReady
R1SampleNo
 lda #0
 sta paircount
R1SampleReady
 ; DDA: compare quantized perpendicular crossing times, step exactly one grid boundary
 lda #0
 sta hit
R1Step
 lda INTIM
 bmi R1AbortNear
 cmp band
 bcs R1BudgetOK
 ; Out of time (the margin `band` also covers the work after the last step): give the ray up and
 ; recast it later from scratch. The result of a ray never depends on the time left (an earlier
 ; version substituted a fake far wall here, so distant walls flickered while standing still);
 ; rays are bounded by distance instead (see R1Empty), so every ray fits in a fresh frame.
R1AbortNear
 jmp MainReturn
R1BudgetOK
 lda tx
 cmp ty
 bcs R1StepY
 sta hit
 clc
 adc dx
 sta tx
 ldx #0
 lda cell
 clc
 adc stepx
 jmp R1Lookup
R1StepY
 lda ty
 sta hit
 clc
 adc dy
 sta ty
 ldx #1
 lda cell
 clc
 adc stepy
R1Lookup
 sta cell
 tay
 lda (ptr),y
 beq R1Empty
 jmp R1Wall
R1Empty
 ; Bound distant geometry at the minimum representable wall height: R1Height is 1 from hit 43 on,
 ; so a longer ray would draw the same thing and only cost time.
 lda hit
 cmp #43
 bcc R1NearGeometry
 jmp R1Wall
R1NearGeometry
 lda paircount
 bne R1EntitySample
 jmp R1Step
R1EntitySample
 ; choose nearest live visible enemy from traversed empty cells
 lda hit
 clc
 adc #4
 bcc R1DOK
 lda #255
R1DOK
 sta tmp
 cmp #64
 bcc R1InRange
 jmp R1Again
R1InRange
 cmp tdist
 bcc R1CheckEnemies
 beq R1CompareTie
 jmp R1CheckItems
R1CompareTie
 ; ties favor the columns closer to the crosshair
 ldx ray
 lda R1CenterDistance,x
 ldx tray
 cmp R1CenterDistance,x
 bcs R1CheckItems
R1CheckEnemies
 lda cell
 cmp enemy+0
 bne R1ENext0
 ldy ehp+0
 beq R1ENext0
 ldx #0
 jmp R1EFound
R1ENext0
 cmp enemy+1
 bne R1ENext1
 ldy ehp+1
 beq R1ENext1
 ldx #1
 jmp R1EFound
R1ENext1
 cmp enemy+2
 bne R1ENext2
 ldy ehp+2
 beq R1ENext2
 ldx #2
 jmp R1EFound
R1ENext2
 ldx stagecount
 cpx #4
 bcc R1CheckItems
 cmp enemy+3
 bne R1ENext3
 ldy ehp+3
 beq R1ENext3
 ldx #3
 jmp R1EFound
R1ENext3
 cpx #5
 bcc R1CheckItems
 cmp enemy+4
 bne R1ENext4
 ldy ehp+4
 beq R1ENext4
 ldx #4
 jmp R1EFound
R1ENext4
 cpx #6
 bcc R1CheckItems
 cmp enemy+5
 bne R1ENext5
 ldy ehp+5
 beq R1ENext5
 ldx #5
 jmp R1EFound
R1ENext5
 cpx #7
 bcc R1CheckItems
 cmp enemy+6
 bne R1ENext6
 ldy ehp+6
 beq R1ENext6
 ldx #6
 jmp R1EFound
R1ENext6
 jmp R1CheckItems
R1EFound
 stx target
 lda tmp
 sta tdist
 lda ray
 sta tray
R1CheckItems
 lda tmp
 cmp mdist
 bcs R1Again
 lda cell
 cmp mask
 bne R1TryMed1
 lda medmask
 and #1
 bne R1Again
 ldx #0
 beq R1FoundMed
R1TryMed1
 cmp inv
 bne R1TryMed2
 lda medmask
 and #2
 bne R1Again
 ldx #1
 bne R1FoundMed
R1TryMed2
 cmp height
 bne R1Again
 lda medmask
 and #4
 bne R1Again
 ldx #2
R1FoundMed
 stx medtarget
 lda tmp
 sta mdist
 lda ray
 sta mray
R1Again
 jmp R1Step
R1Wall
 ; Adapted from Kezax/Dentifrice's RayCast output (MIT, 2018):
 ; one side bit per ray, two 4-bit heights per byte.
 ; Keep an incremental 4-byte-wide playfield cache for stable NTSC.
 stx paircount
 ifconst R32_FX
 ; block edges: paircount = 0 (column stippled) on the first ray that sees another block or another
 ; face than the ray before it. SC 66 keeps that block; only a full recast goes left to right.
 txa
 lsr
 ror ; bit 7 = side
 ora cell
 tax
 lda castMode
 bne R1EdgeNo
 lda ray
 beq R1EdgeNo
 cpx SC_R+66
 beq R1EdgeNo
 lda #0
 .byte $2c ; BIT abs: skip the next load
R1EdgeNo
 lda #1
 sta paircount
 stx SC_W+66
 endif
 ldx hit
 ifconst R32_FX
 ; FX (Superchip): only 64 height entries are stored; everything past 43 is 1
 cpx #64
 bcc R1HClamp
 ldx #63
R1HClamp
 endif
 lda R1Height,x
 sta height
 lda ray
 lsr
 tax
 bcs R1HeightLo
 lda RayHeights,x
 sta tmp
 lsr
 lsr
 lsr
 lsr
 sta row
 lda height
 asl
 asl
 asl
 asl
 sta hit
 lda tmp
 and #$0f
 ora hit
 sta RayHeights,x
 jmp R1HeightDone
R1HeightLo
 lda RayHeights,x
 sta tmp
 and #$0f
 sta row
 lda tmp
 and #$f0
 ora height
 sta RayHeights,x
R1HeightDone
 ldx ray
 lda R1Mask,x
 sta mask
 eor #255
 sta inv
 lda R1ColorOffset,x
 tay
 lda paircount
 beq R1ClearSide
 lda ColorsData,y
 ora mask
 jmp R1StoreSide
R1ClearSide
 lda ColorsData,y
 and inv
R1StoreSide
 sta ColorsData,y
 ; Temporal extension of the fork's XOR delta coding: update only PF
 ; bytes crossed by a ray's changed height, not all ten raster rows.
 lda height
 cmp row
 beq R1Done
 bcc R1Shrinking
 sec
 sbc row
 tay
 lda R1Offset,x
 clc
 adc row
 tax
 jmp R1DeltaLoop
R1Shrinking
 lda row
 sec
 sbc height
 tay
 lda R1Offset,x
 clc
 adc height
 tax
R1DeltaLoop
 lda r0,x
 eor mask
 sta r0,x
 inx
 dey
 bne R1DeltaLoop
R1Done
 inc ray
 lda castMode
 beq R1Return
 cmp #1
 bne R1Rotated
 lda ray
 cmp #12
 bcc R1Resample
 cmp #20
 bcs R1Resample
 clc
 adc #1
 and #$fe
 sta ray
 jmp MainReturn
R1Rotated
 cmp #2
 bne R1TurnRight
 lda ray
 cmp #8
 bcc R1Return
 bcs R1Resample
R1TurnRight
 lda ray
 cmp #24
 bcs R1Return
R1Resample
 clc
 adc #3
 and #$fc
 sta ray
R1Return
 jmp MainReturn
 ifnconst R32_FX
R1CenterDistance
 .byte 16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
 endif
 if R32_CUSTOM_ASSETS
 include "raydata1.inc"
 else
 include "ray32/defaults/raydata1.inc"
 endif
 ifconst R32_FX ; after the page-aligned tables: the code above needs the room
R1DeltaByCode
 .byte 6,7,8,9,10,12,14,16,20,24,30,40,56,80,112,127
R1CenterDistance
 .byte 16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
 endif
