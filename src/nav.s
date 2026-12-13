; For travel beyond the local intersection, guide the driver onto the
; right bridge or street. Beyond a turn radius of 46 pixels, point back to
; the intersection first unless the driver is already on the correct road.
.a16
.proc navigate
    lda hideGuide
    beq :+
    stz routeGoal
    rts
:
    lda goal
    bne selected
    lda pin
selected:
    sta routeGoal
    jeq done
    ldx job
    beq crossing
    lda focusX
    sta goalX
    lda focusY
    sta goalY
    bra measure
crossing:
    jsr unpackNode
    lda nodeX
    sta goalX
    lda nodeY
    sta goalY
measure:
    lda goalX
    ldy goalY
    jsr distance
    lda distX
    clc
    adc distY
    lsr
    lsr
    lsr
    sta navRange
    ; Leave the view clear once the tag and actor fit between the HUD
    ; panels, even if a moving target has crossed a node boundary.
    lda job
    beq routeToNode
    lda distX
    cmp #104
    bcs routeToNode
    lda distY
    cmp #68
    jcc done
routeToNode:
    lda nearNode
    cmp routeGoal
    bne far
    lda distX
    cmp #28
    bcs marker
    lda distY
    cmp #28
    bcs marker
    lda pin
    beq marker
    stz pin
    stz routeGoal
    lda #MSG_CLEARED
    jsr notify
    rts
marker:
    lda job
    jne bearing
ring:
    lda goalX
    sec
    sbc camX
    sta sx
    lda goalY
    sec
    sbc camY
    sta sy
    lda #LARGE {16} | COLOR {7}
    jsr large
    lda navRange
    cmp #7
    bcc done
    jmp bearing
far:
    lda nearNode
    ldy routeGoal
    jsr route
    cmp #4
    bcs done
    sta navDir
    asl
    tay
    lda nearNode
    jsr unpackNode
    lda nodeX
    sta navX
    lda nodeY
    sta navY
    lda nearNode
    clc
    adc nodeStep,y
    jsr unpackNode
    lda nodeX
    ldy nodeY
    jsr distance
    lda distX
    cmp #304
    bcs turnBack
    lda distY
    cmp #304
    bcs turnBack
    lda navDir
    and #1
    bne eastWest
    lda distX
    cmp #46
    bcs turnBack
    bra forward
eastWest:
    lda distY
    cmp #46
    bcs turnBack
forward:
    lda navDir
    asl
    bra arrow
done:
    rts
turnBack:
    lda navX
    ldy navY
    jsr distance
bearing:
    lda distY
    asl
    cmp distX
    bcc horizontal
    lda distX
    asl
    cmp distY
    bcc vertical
    lda dx
    bmi west
    lda dy
    bmi ne
    lda #3
    bra arrow
ne:
    lda #1
    bra arrow
west:
    lda dy
    bmi nw
    lda #5
    bra arrow
nw:
    lda #7
    bra arrow
horizontal:
    lda dx
    bmi leftSide
    lda #2
    bra arrow
leftSide:
    lda #6
    bra arrow
vertical:
    lda dy
    bmi north
    lda #4
    bra arrow
north:
    lda #0
arrow:
    asl
    tay
    lda offsetsX,y
    sta sx
    lda offsetsY,y
    sta sy
    lda compass,y
    ora #COLOR {7}
    jmp small
compass:
    .word SMALL {32},SMALL {33},SMALL {34},SMALL {33}|$8000
    .word SMALL {32}|$8000,SMALL {33}|$c000,SMALL {34}|$4000,SMALL {33}|$4000
offsetsX: .word 128,160,175,160,128,96,81,96
offsetsY: .word 65,80,112,144,159,144,112,80
.endproc
