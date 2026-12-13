; The first 48 OBJ slots mix 16x16 actors with 32x32 vehicles. Effects
; and scenery use the remaining 80 slots. The atlas uses small slots only.
; All coordinates are signed, relative to the camera, at the object's centre.
FRONT_LIMIT = 48 * 4

.a16
clearObjects:
    ; Hide unused objects below the visible area.
    ldx #508
    lda #$e000
@empty:
    sta OAM,x
    dex
    dex
    dex
    dex
    bpl @empty
    ldx #30
@high:
    stz OAM_HI,x
    dex
    dex
    bpl @high
    stz frontNext
    lda #FRONT_LIMIT
    sta smallNext
    rts

frontSmall:
    sta objAttr
    lda #8
    bra frontObject
large:
    sta objAttr
    lda #16
frontObject:
    sta objRadius
    ldy frontNext
    cpy #FRONT_LIMIT
    jcs objDone
    bra drawObject
small:
    sta objAttr
    lda #8
    sta objRadius
    ldy smallNext
    cpy #512
    jcs objDone
drawObject:
    lda sy
    clc
    adc objRadius
    jmi objDone
    lda sy
    sec
    sbc objRadius
    bmi @vertical
    cmp #224
    bcs objDone
@vertical:
    xba
    and #$ff00
    sta objCount
    lda sx
    clc
    adc objRadius
    bmi objDone
    lda sx
    sec
    sbc objRadius
    bmi @clip
    cmp #256
    bcs objDone
    bra @write
@clip:
    ; Set the ninth X bit when the left edge wraps off-screen.
    pha
    phx
    tya
    lsr
    lsr
    lsr
    lsr
    tax
    tya
    and #12
    lsr
    phy
    tay
    lda highMasks,y
    ora OAM_HI,x
    sta OAM_HI,x
    ply
    plx
    pla
    and #255
@write:
    ora objCount
    sta OAM,y
    lda objAttr
    sta OAM+2,y
    lda objRadius
    cmp #16
    bne @advance
    phx
    tya
    lsr
    lsr
    lsr
    lsr
    tax
    tya
    and #12
    lsr
    phy
    tay
    lda highMasks,y
    asl
    ora OAM_HI,x
    sta OAM_HI,x
    ply
    plx
@advance:
    tya
    clc
    adc #4
    cpy #FRONT_LIMIT
    bcs @small
    sta frontNext
    rts
@small:
    sta smallNext
objDone:
    rts

highMasks:
    .word 1,4,16,64

drawPlayer:
    lda px
    sec
    sbc camX
    sta sx
    lda py
    sec
    sbc camY
    sta sy
    lda walking
    bne drawWalker
    lda vehicle
    asl
    asl
    asl
    asl
    ora heading
    xba
    asl
    sta carAddr
    lda #CAR_END
    sta chosen
    lda paint
    xba
    asl
    ora #COLOR {0}
    jsr large
    rts

.proc drawWalker
    ; The dynamic 32-pixel slot shows Rook's stance and held item.
    lda heading
    inc
    and #14
    lsr
    sta t0
    lda speed
    beq pose
    lda dayClock
    lsr
    lsr
    and #6
    tax
    lda stride,x
pose:
    ora t0
    ldx weapon
    clc
    adc outfit,x
    xba
    asl
    sta carAddr
    lda #COLOR {6}
    jsr large
    jsr selectCar
    ldx chosen
    cpx #CAR_END
    beq done
    ; Inward chevrons bracket the actual vehicle even in a queue.
    lda carDir,x
    and #1
    asl
    tay
    lda frame
    and #16
    lsr
    lsr
    lsr
    clc
    adc offset,y
    sta t2
    lda carY,x
    sec
    sbc camY
    sta sy
    lda carX,x
    sec
    sbc camX
    sta t3
    sec
    sbc t2
    sta sx
    lda #SMALL {44} | COLOR {7}
    jsr frontSmall
    lda t3
    clc
    adc t2
    sta sx
    lda #SMALL {44} | COLOR {7} | $4000
    jmp frontSmall
stride: .word 0,8,0,16
outfit: .word 0,24,48,72,96
offset: .word 14,20
done:
    rts
.endproc

.proc drawEffects
    lda px
    sec
    sbc camX
    sta sx
    lda py
    sec
    sbc camY
    sta sy
    lda pulse
    beq exhaust
    dec
    lsr
    lsr
    asl
    bne :+
    lda #SMALL {46} | COLOR {7}
    jsr small
    bra sparks
:
    tay
    lda wave,y
    jsr large
    ; Expanding sparks track the approximate damage radius.
sparks:
    lda #17
    sec
    sbc pulse
    asl
    asl
    sta t1
    ldx #0
points:
    lda t1
    sta t2
    txa
    bit #2
    beq :+
    lda t1
    eor #$ffff
    inc
    sta t2
:
    lda #128
    sta sx
    lda #112
    sta sy
    txa
    bit #4
    beq horizontal
    lda t2
    clc
    adc sy
    sta sy
    bra emit
horizontal:
    lda t2
    clc
    adc sx
    sta sx
emit:
    lda #SMALL {46} | COLOR {7}
    jsr small
    inx
    inx
    cpx #8
    bcc points
    rts
exhaust:
    lda walking
    bne done
    lda invulnerable
    cmp #40
    bcc trail
    lda #SMALL {29} | COLOR {5}
    jmp small
trail:
    lda boosting
    bne fire
    lda health
    cmp #32
    bcc smoke
    lda pad
    bit #B_BUTTON
    beq done
    lda speed
    beq done
smoke:
    lda frame
    lsr
    and #6
    ora #SMALL {24} | COLOR {5}
    bra offset
fire:
    lda frame
    and #2
    ora #SMALL {30} | COLOR {7}
offset:
    sta t0
    lda heading
    asl
    tay
    lda sx
    sec
    sbc fireX,y
    sta sx
    lda sy
    sec
    sbc fireY,y
    sta sy
    lda t0
    jsr small
done:
    rts
wave:
    .word LARGE {19} | COLOR {7}, LARGE {19} | COLOR {7}
    .word LARGE {18} | COLOR {7}, LARGE {18} | COLOR {7}
fireY:
    .word $ffee,$fff0,$fff3,$fff9
fireX:
    .word 0,7,13,16,18,16,13,7
    .word 0,$fff9,$fff3,$fff0,$ffee,$fff0,$fff3,$fff9
.endproc
