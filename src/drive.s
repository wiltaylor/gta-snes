; Absolute D-pad steering. Heading runs clockwise from north in 16 steps.
; Diagonals and the intermediate steering steps are normalised by the ROM
; velocity table. Fractions accumulate independently on each axis.
.a16
movePlayer:
    lda px
    sta lastX
    lda py
    sta lastY
    lda invulnerable
    beq :+
    dec invulnerable
:
    stz boosting
    lda walking
    beq @motor
    lda #4
    sta radius
    lda #$0100
    sta maxSpeed
    lda pad
    bit #A_BUTTON
    beq @direction
    lda #$0190
    sta maxSpeed
    bra @direction
@motor:
    lda #7
    sta radius
    lda vehicle
    asl
    tax
    lda topSpeeds,x
    sta maxSpeed
    ; Keep the car still for the few frames a passenger crosses the sill.
    lda doorSide
    jne @brake
    lda pad
    bit #B_BUTTON
    jne @brake
    bit #A_BUTTON
    beq @recharge
    lda nitro
    beq @direction
    lda pad
    and #$0f00
    beq @direction
    inc boosting
    dec nitro
    lda #$0430
    sta maxSpeed
    bra @direction
@recharge:
    lda frame
    and #1
    bne @direction
    lda nitro
    cmp #100
    bcs @direction
    inc nitro
@direction:
    lda pad
    xba
    and #15
    asl
    tax
    lda walking
    beq @move
    lda pad
    bit #B_BUTTON
    beq @move
    ; Plant Rook's feet and turn without walking.
    lda padDirections,x
    bmi :+
    sta heading
:
    lda #0
    jmp @save
@move:
    lda padDirections,x
    bmi @coast
    sta wantDir
    lda speed
    ldy walking
    bne @snap
    cmp #$70
    bcs @turn
@snap:
    lda wantDir
    sta heading
    bra @accelerate
@turn:
    lda wantDir
    sec
    sbc heading
    and #15
    beq @accelerate
    cmp #8
    bcc @clockwise
    dec heading
    bra @wrap
@clockwise:
    inc heading
@wrap:
    lda heading
    and #15
    sta heading
    lda speed
    sec
    sbc #15
    sta speed
    bra @travel
@accelerate:
    lda speed
    cmp maxSpeed
    bcs @limit
    clc
    adc #$16
    cmp maxSpeed
    bcc @save
    lda maxSpeed
    bra @save
@limit:
    beq @travel
    sec
    sbc #$14
    cmp maxSpeed
    bcs @save
    lda maxSpeed
    bra @save
@brake:
    lda speed
    sec
    sbc #$54
    bra @stop
@coast:
    lda walking
    beq :+
    lda #0
    bra @save
:
    lda speed
    sec
    sbc #$12
@stop:
    bpl @save
    lda #0
@save:
    sta speed
@travel:
    lda speed
    and #$fff0
    ora heading
    asl
    tax
    lda f:MOTION_BIN,x
    sta velX
    lda heading
    clc
    adc #12
    and #15
    sta t0
    lda speed
    and #$fff0
    ora t0
    asl
    tax
    lda f:MOTION_BIN,x
    sta velY
    jsr stepX
    jsr stepY
    lda heading
    and #7
    asl
    tax
    lda extent,x
    sta bodyX
    txa
    eor #8
    tax
    lda extent,x
    sta bodyY
    jmp location

; Effective half-widths at 22.5 degree intervals. Height is a quarter
; turn away. Keep the two 14-pixel lanes clear of a straight car.
extent: .word 7,9,11,12,13,12,11,9

topSpeeds: .word $0280,$0250,$0200,$02c0,$0230
padDirections:
    .word $ffff,4,12,$ffff,8,6,10,8,0,2,14,0,$ffff,4,12,$ffff

; Check both corners of the leading edge before accepting each move. Doing
; axes independently allows sliding down an alley or along a seawall.
.macro moveAxis procName, position, other, velocity, fraction, horizontal
.proc procName
    lda fraction
    clc
    adc velocity
    sta t1
    and #255
    sta fraction
    lda t1
    xba
    and #255
    beq done
    cmp #128
    bcc positive
    ora #$ff00
    clc
    adc position
    sta t1
    sec
    sbc radius
    bra check
positive:
    clc
    adc position
    sta t1
    clc
    adc radius
check:
    sta t2
    lda other
    sec
    sbc radius
    .if horizontal
        tay
        lda t2
    .else
        ldy t2
    .endif
    jsr solid
    bne crash
    lda other
    clc
    adc radius
    .if horizontal
        tay
        lda t2
    .else
        ldy t2
    .endif
    jsr solid
    bne crash
    lda t1
    sta position
done:
    rts
crash:
    jmp wallHit
.endproc
.endmacro

moveAxis stepX, px, py, velX, fracX, 1
moveAxis stepY, py, px, velY, fracY, 0

; Look up a world pixel in A,Y. Each bank contains 32 tile rows.
solid:
    lsr
    lsr
    and #$07fe
    sta probe
    tya
    xba
    and #$001f
    ora #.bankbyte(WORLD_MAP)
    sta probe+2
    tya
    and #$00f8
    xba
    ora probe
    sta probe
    lda [probe]
    and #$2000
    rts

wallHit:
    lda speed
    cmp #$0240
    bcc @slow
    lda invulnerable
    bne @slow
    lda #4
    jsr hurt
@slow:
    lda speed
    cmp #$0100
    bcc @done
    lda #$0100
    sta speed
@done:
    rts

location:
    lda px
    clc
    adc #128
    xba
    and #31
    sta nearNode
    lda py
    clc
    adc #128
    lsr
    lsr
    lsr
    and #$03e0
    ora nearNode
    sta nearNode
    tax
    lda f:DISTRICT_BIN,x
    and #255
    sta borough
    rts
