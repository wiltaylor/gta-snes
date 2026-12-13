; Fixed scenery and walkers for the four roads incident on the nearest
; intersection. Neighbourhoods share IDs so smashed props stay smashed.
.a16
clearStreets:
    ldx #FALL_END-2
@reset:
    stz fallTime,x
    dex
    dex
    bpl @reset
    stz nextFall
    ldx #$3ffe
    lda #0
@clear:
    sta f:BROKEN,x
    dex
    dex
    bpl @clear
    rts

.proc streetLife
    lda nearNode
    and #$0200
    xba
    lsr
    ora #.bankbyte(STREET_BIN)
    sta localPtr+2
    lda nearNode
    and #511
    .repeat 7
        asl
    .endrepeat
    sta localPtr
    stz localHead
loop:
    ldy localHead
    lda [localPtr],y
    jeq end
    sta localX
    iny
    iny
    lda [localPtr],y
    sta localY
    iny
    iny
    lda [localPtr],y
    sta localKind
    iny
    iny
    lda [localPtr],y
    sta localID
    tax
    lda f:BROKEN,x
    jne next
    lda localX
    ldy localY
    jsr distance
    lda distX
    cmp #165
    jcs next
    lda distY
    cmp #152
    jcs next
    lda localKind
    cmp #4
    jcs walker
    lda state
    cmp #PLAY
    bne prop
    lda liveShots
    ora blastTime
    beq pulseTest
    lda #8
    sta t4
    sta t5
    lda localX
    ldy localY
    jsr shotContact
    bne break
pulseTest:
    lda pulse
    cmp #8
    bcc normal
    lda distX
    clc
    adc distY
    cmp #60
    bcc break
normal:
    lda walking
    bne prop
    lda speed
    cmp #$0100
    bcc prop
    lda distX
    cmp #11
    bcs prop
    lda distY
    cmp #11
    bcs prop
break:
    lda #1
    sta f:BROKEN,x
    inc smashes
    inc smashed
    lda localX
    sta debrisX
    lda localY
    sta debrisY
    lda #14
    sta debrisTime
    lda #32
    jsr offence
    lda #50
    jsr award
    lda #FX_CRASH
    sta sound
    lda #5
    sta shake
    jmp next
prop:
    lda localKind
    asl
    ora #SMALL {12} | COLOR {5}
    sta t1
    jmp draw
walker:
    ; Shifted triangular walking path stays on the pavement. Dash away
    ; from disturbances, otherwise alternate between two animation poses.
    ; Only the simulation clock advances this path. A pause or map visit
    ; must not teleport pedestrians into an oncoming car.
    lda dayClock
    lsr
    clc
    adc #16
    clc
    adc localID
    and #127
    sta t1
    and #63
    ldy t1
    cpy #64
    bcc positive
    eor #63
positive:
    sec
    sbc #32
    sta t0
    lda localKind
    cmp #5
    bne vertical
    lda localX
    clc
    adc t0
    sta localX
    lda #SMALL {8} | COLOR {0}
    cpy #64
    bcc choose
    ora #$4000
    bra choose
vertical:
    lda localY
    clc
    adc t0
    sta localY
    lda #SMALL {0} | COLOR {0}
    cpy #64
    bcc choose
    lda #SMALL {4} | COLOR {0}
choose:
    sta t1
    lda localID
    and #14
    tax
    lda jackets,x
    ora t1
    sta t1
    lda localX
    ldy localY
    jsr distance
    lda distX
    clc
    adc distY
    cmp #64
    bcs calm
    lda speed
    cmp #$0180
    bcs flee
    lda pulse
    beq calm
flee:
    lda localKind
    cmp #5
    bne moveX
    lda dy
    bmi north
    lda localY
    clc
    adc #3
    sta localY
    bra fast
north:
    lda localY
    sec
    sbc #3
    sta localY
    bra fast
moveX:
    lda dx
    bmi west
    lda localX
    clc
    adc #3
    sta localX
    bra fast
west:
    lda localX
    sec
    sbc #3
    sta localX
fast:
    lda frame
    bra animate
calm:
    lda frame
    lsr
    lsr
animate:
    clc
    adc localID
    and #6
    cmp #4
    bne :+
    lda #0
:
    ora t1
    sta t1
    jsr pedestrianContact
    bcs next
draw:
    lda localX
    sec
    sbc camX
    sta sx
    lda localY
    sec
    sbc camY
    sta sy
    lda t1
    jsr small
next:
    lda localHead
    clc
    adc #8
    sta localHead
    cmp #128
    jcc loop
end:
    jsr drawFalls
    lda debrisTime
    beq done
    dec debrisTime
    lda debrisX
    sec
    sbc camX
    sta sx
    lda debrisY
    sec
    sbc camY
    sta sy
    lda debrisTime
    and #2
    ora #SMALL {28} | COLOR {5}
    jsr small
done:
    rts
jackets:
    .word COLOR {2},COLOR {4},COLOR {1},COLOR {3}
    .word COLOR {5},COLOR {2},COLOR {3},COLOR {1}
.endproc

; Test the displayed position after walking and dodging, not the fixed
; midpoint of a pavement path. The same ID appears in adjacent road lists.
.proc pedestrianContact
    lda state
    cmp #PLAY
    jne miss
    lda liveShots
    ora blastTime
    beq bumper
    lda #7
    sta t4
    lda #9
    sta t5
    lda localX
    ldy localY
    jsr shotContact
    bne hit
bumper:
    lda walking
    bne miss
    lda speed
    cmp #$0080
    bcc miss
    lda px
    cmp lastX
    bne moving
    lda py
    cmp lastY
    beq miss
moving:
    lda localX
    ldy localY
    jsr distance
    lda bodyX
    clc
    adc #5
    cmp distX
    bcc miss
    lda bodyY
    clc
    adc #5
    cmp distY
    bcc miss
    ; Only bumper impacts slow the car.
    lda speed
    lsr
    sta t2
    lsr
    clc
    adc t2
    sta speed
hit:
    ldx localID
    lda #1
    sta f:BROKEN,x
    jsr startFall
    lda #110
    jsr offence
    lda #FX_CRASH
    sta sound
    lda #6
    sta shake
    lda #MSG_PERSON
    jsr notify
    sec
    rts
miss:
    clc
    rts
.endproc

; localX/Y are the displayed position. t1 supplies the jacket palette.
.proc startFall
    ldx nextFall
    lda #128
    sta fallTime,x
    lda localX
    sta fallX,x
    lda localY
    sta fallY,x
    lda velX
    jsr drift
    sta fallDX,x
    lda velY
    jsr drift
    sta fallDY,x
    lda t1
    and #$3e00
    ldy velX
    bpl :+
    ora #$4000
:
    sta fallLook,x
    txa
    inc
    inc
    and #FALL_END-1
    sta nextFall
    rts
drift:
    cmp #$ff80
    bcs still
    cmp #$0080
    bcc still
    bit #$8000
    bne negative
    lda #1
    rts
negative:
    lda #$ffff
    rts
still:
    lda #0
    rts
.endproc

.proc drawFalls
    ldx #FALL_END-2
loop:
    lda fallTime,x
    beq next
    dec fallTime,x
    cmp #16
    bcs pose
    bit #4
    bne next
pose:
    lda #128
    sec
    sbc fallTime,x
    cmp #13
    bcs rest
    tay
    lda fallX,x
    clc
    adc fallDX,x
    sta fallX,x
    lda fallY,x
    clc
    adc fallDY,x
    sta fallY,x
    lda arc,y
    and #255
    sta t0
    tya
    lsr
    and #6
    bra body
rest:
    stz t0
    lda #6
body:
    ora #SMALL {20}
    ora fallLook,x
    sta t1
    lda fallX,x
    sec
    sbc camX
    sta sx
    lda fallY,x
    sec
    sbc camY
    sec
    sbc t0
    sta sy
    lda t1
    jsr small
next:
    dex
    dex
    bpl loop
    rts
arc: .byte 0,2,4,5,6,7,7,6,5,4,2,1,0,0
.endproc

.proc pickups
    stz nearShop
    lda garageWait
    beq :+
    dec garageWait
:
    ldx nearNode
    lda f:PLACES_BIN,x
    and #255
    beq done
    sta t2
    lda nearNode
    jsr unpackNode
    lda nodeX
    ldy nodeY
    jsr distance
    lda nodeX
    sec
    sbc camX
    sta sx
    lda nodeY
    sec
    sbc camY
    sta sy
    lda t2
    cmp #255
    beq service
    dec
    asl
    tax
    lda tapeFlags,x
    bne done
    lda distX
    cmp #29
    bcs tape
    lda distY
    cmp #29
    bcs tape
    inc tapeFlags,x
    inc tapes
    lda #500
    jsr award
    lda #FX_COIN
    sta sound
    lda #MSG_CASSETTE
    jmp notify
tape:
    lda frame
    and #16
    beq :+
    inc sy
    inc sy
:
    lda #SMALL {16} | COLOR {7}
    jmp small
done:
    rts
service:
    lda challenge
    cmp #HOTSEAT
    beq done
    lda distX
    cmp #29
    bcs show
    lda distY
    cmp #29
    bcs show
    lda challenge
    ora walking
    bne repair
    lda job
    cmp #JOB_SURVIVE
    beq repair
    inc nearShop
repair:
    lda garageWait
    bne show
    lda #100
    sta health
    sta nitro
    lda #240
    sta garageWait
    lda #FX_CLEAR
    sta sound
    lda #MSG_REPAIR
    jsr notify
show:
    lda #SMALL {17} | COLOR {7}
    jmp small
.endproc
