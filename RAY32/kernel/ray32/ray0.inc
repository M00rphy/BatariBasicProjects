R0Entry
 ; Two 256-entry pages per table: 8 headings × 32 rays.
 ; Direct addressing replaces repeated indirect-pointer construction.
 ifconst R32_FX
 ; 64 headings from the 32-heading tables: the in-between one is the same rays, four places along
 lda angle
 lsr
 sta tmp ; table heading
 lda ray
 bcc R0Index
 adc #3 ; carry set: + 4
 cmp #32
 bcc R0Index
 lda tmp
 and #15
 cmp #15
 beq R0Edge ; the next heading is in the other bank: repeat the last ray
 inc tmp
 lda ray
 sec
 sbc #4
 jmp R0Index
R0Edge
 lda #31
R0Index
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
 bne R0HighDir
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
 bne R0HighDir
 endif
 lda R0X,y
 sta hit
 lda R0Y,y
 sta tmp
 jmp R0DirsReady
R0HighDir
 lda R0X+256,y
 sta hit
 lda R0Y+256,y
 sta tmp
R0DirsReady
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
 lda R0DeltaByCode,y
 else
 lda R0DeltaByCode,x
 endif
 sta dx
 lda hit
 and #1
 bne R0Xneg
 lda #1
 sta stepx
 lda R0Pos,x
 jmp R0Xdone
R0Xneg
 lda #$ff
 sta stepx
 lda R0Neg,x
R0Xdone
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
 lda R0DeltaByCode,y
 else
 lda R0DeltaByCode,x
 endif
 sta dy
 lda tmp
 and #1
 bne R0Yneg
 lda #16
 sta stepy
 lda R0Pos,x
 jmp R0Ydone
R0Yneg
 lda #$f0
 sta stepy
 lda R0Neg,x
R0Ydone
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
 lda R0MapHi,x
 sta ptr+1
 lda #0
 sta ptr
 ; All geometry rays remain independent; sample entities at 4-column
 ; intervals, with additional rays around the aim point.
 lda ray
 and #3
 beq R0SampleYes
 cmp #2
 bne R0SampleNo
 lda ray
 cmp #12
 bcc R0SampleNo
 cmp #20
 bcs R0SampleNo
R0SampleYes
 lda #1
 sta paircount
 lda R0MedLo,x
 sta ptr2
 lda R0MedHi,x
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
 jmp R0SampleReady
R0SampleNo
 lda #0
 sta paircount
R0SampleReady
 ; DDA: compare quantized perpendicular crossing times, step exactly one grid boundary
 lda #0
 sta hit
R0Step
 lda INTIM
 bmi R0AbortNear
 cmp band
 bcs R0BudgetOK
 ; Out of time (the margin `band` also covers the work after the last step): give the ray up and
 ; recast it later from scratch. The result of a ray never depends on the time left (an earlier
 ; version substituted a fake far wall here, so distant walls flickered while standing still);
 ; rays are bounded by distance instead (see R0Empty), so every ray fits in a fresh frame.
R0AbortNear
 jmp MainReturn
R0BudgetOK
 lda tx
 cmp ty
 bcs R0StepY
 sta hit
 clc
 adc dx
 sta tx
 ldx #0
 lda cell
 clc
 adc stepx
 jmp R0Lookup
R0StepY
 lda ty
 sta hit
 clc
 adc dy
 sta ty
 ldx #1
 lda cell
 clc
 adc stepy
R0Lookup
 sta cell
 tay
 lda (ptr),y
 beq R0Empty
 jmp R0Wall
R0Empty
 ; Bound distant geometry at the minimum representable wall height: R0Height is 1 from hit 43 on,
 ; so a longer ray would draw the same thing and only cost time.
 lda hit
 cmp #43
 bcc R0NearGeometry
 jmp R0Wall
R0NearGeometry
 lda paircount
 bne R0EntitySample
 jmp R0Step
R0EntitySample
 ; choose nearest live visible enemy from traversed empty cells
 lda hit
 clc
 adc #4
 bcc R0DOK
 lda #255
R0DOK
 sta tmp
 cmp #64
 bcc R0InRange
 jmp R0Again
R0InRange
 cmp tdist
 bcc R0CheckEnemies
 beq R0CompareTie
 jmp R0CheckItems
R0CompareTie
 ; ties favor the columns closer to the crosshair
 ldx ray
 lda R0CenterDistance,x
 ldx tray
 cmp R0CenterDistance,x
 bcs R0CheckItems
R0CheckEnemies
 lda cell
 cmp enemy+0
 bne R0ENext0
 ldy ehp+0
 beq R0ENext0
 ldx #0
 jmp R0EFound
R0ENext0
 cmp enemy+1
 bne R0ENext1
 ldy ehp+1
 beq R0ENext1
 ldx #1
 jmp R0EFound
R0ENext1
 cmp enemy+2
 bne R0ENext2
 ldy ehp+2
 beq R0ENext2
 ldx #2
 jmp R0EFound
R0ENext2
 ldx stagecount
 cpx #4
 bcc R0CheckItems
 cmp enemy+3
 bne R0ENext3
 ldy ehp+3
 beq R0ENext3
 ldx #3
 jmp R0EFound
R0ENext3
 cpx #5
 bcc R0CheckItems
 cmp enemy+4
 bne R0ENext4
 ldy ehp+4
 beq R0ENext4
 ldx #4
 jmp R0EFound
R0ENext4
 cpx #6
 bcc R0CheckItems
 cmp enemy+5
 bne R0ENext5
 ldy ehp+5
 beq R0ENext5
 ldx #5
 jmp R0EFound
R0ENext5
 cpx #7
 bcc R0CheckItems
 cmp enemy+6
 bne R0ENext6
 ldy ehp+6
 beq R0ENext6
 ldx #6
 jmp R0EFound
R0ENext6
 jmp R0CheckItems
R0EFound
 stx target
 lda tmp
 sta tdist
 lda ray
 sta tray
R0CheckItems
 lda tmp
 cmp mdist
 bcs R0Again
 lda cell
 cmp mask
 bne R0TryMed1
 lda medmask
 and #1
 bne R0Again
 ldx #0
 beq R0FoundMed
R0TryMed1
 cmp inv
 bne R0TryMed2
 lda medmask
 and #2
 bne R0Again
 ldx #1
 bne R0FoundMed
R0TryMed2
 cmp height
 bne R0Again
 lda medmask
 and #4
 bne R0Again
 ldx #2
R0FoundMed
 stx medtarget
 lda tmp
 sta mdist
 lda ray
 sta mray
R0Again
 jmp R0Step
R0Wall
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
 bne R0EdgeNo
 lda ray
 beq R0EdgeNo
 cpx SC_R+66
 beq R0EdgeNo
 lda #0
 .byte $2c ; BIT abs: skip the next load
R0EdgeNo
 lda #1
 sta paircount
 stx SC_W+66
 endif
 ldx hit
 ifconst R32_FX
 ; FX (Superchip): only 64 height entries are stored; everything past 43 is 1
 cpx #64
 bcc R0HClamp
 ldx #63
R0HClamp
 endif
 lda R0Height,x
 sta height
 lda ray
 lsr
 tax
 bcs R0HeightLo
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
 jmp R0HeightDone
R0HeightLo
 lda RayHeights,x
 sta tmp
 and #$0f
 sta row
 lda tmp
 and #$f0
 ora height
 sta RayHeights,x
R0HeightDone
 ldx ray
 lda R0Mask,x
 sta mask
 eor #255
 sta inv
 lda R0ColorOffset,x
 tay
 lda paircount
 beq R0ClearSide
 lda ColorsData,y
 ora mask
 jmp R0StoreSide
R0ClearSide
 lda ColorsData,y
 and inv
R0StoreSide
 sta ColorsData,y
 ; Temporal extension of the fork's XOR delta coding: update only PF
 ; bytes crossed by a ray's changed height, not all ten raster rows.
 lda height
 cmp row
 beq R0Done
 bcc R0Shrinking
 sec
 sbc row
 tay
 lda R0Offset,x
 clc
 adc row
 tax
 jmp R0DeltaLoop
R0Shrinking
 lda row
 sec
 sbc height
 tay
 lda R0Offset,x
 clc
 adc height
 tax
R0DeltaLoop
 lda r0,x
 eor mask
 sta r0,x
 inx
 dey
 bne R0DeltaLoop
R0Done
 inc ray
 lda castMode
 beq R0Return
 cmp #1
 bne R0Rotated
 lda ray
 cmp #12
 bcc R0Resample
 cmp #20
 bcs R0Resample
 clc
 adc #1
 and #$fe
 sta ray
 jmp MainReturn
R0Rotated
 cmp #2
 bne R0TurnRight
 lda ray
 cmp #8
 bcc R0Return
 bcs R0Resample
R0TurnRight
 lda ray
 cmp #24
 bcs R0Return
R0Resample
 clc
 adc #3
 and #$fc
 sta ray
R0Return
 jmp MainReturn
 ifnconst R32_FX
R0CenterDistance
 .byte 16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
 endif
 if R32_CUSTOM_ASSETS
 include "raydata0.inc"
 else
 include "ray32/defaults/raydata0.inc"
 endif
 ifconst R32_FX ; after the page-aligned tables: the code above needs the room
R0DeltaByCode
 .byte 6,7,8,9,10,12,14,16,20,24,30,40,56,80,112,127
R0CenterDistance
 .byte 16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
 endif
