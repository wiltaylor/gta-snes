.proc useActions
    lda forcedExit
    beq use
    dec forcedExit
    stz seeking
    rts
use:
    lda doorSide
    bne done
    lda pad
    bit #X_BUTTON
    bne held
    stz seeking
    rts
held:
    lda tap
    bit #X_BUTTON
    beq repeat
    lda walking
    beq leaveCar
    inc seeking
repeat:
    ; Holding the exit press must never pull the driver back inside.
    lda seeking
    beq done
    jsr selectCar
    ldx chosen
    cpx #CAR_END
    jcc takeCar
    lda tap
    bit #X_BUTTON
    beq done
    lda #MSG_WALK
    jmp notify
done:
    rts
.endproc

.proc leaveCar
    stz seeking
    ; Preserve the marked mission car. Otherwise reuse a free slot or
    ; the one farther from the player.
    ldx #COP_END
    lda missionCar
    bne other
    lda carMode,x
    beq park
    lda carMode+2,x
    beq other
    jsr carDistance
    lda distX
    clc
    adc distY
    sta t0
    inx
    inx
    jsr carDistance
    lda distX
    clc
    adc distY
    cmp t0
    bcs park
    dex
    dex
    bra park
other:
    inx
    inx
park:
    lda vehicle
    sta carKind,x
    lda paint
    sta carColor,x
    lda heading
    clc
    adc #2
    lsr
    lsr
    and #3
    sta carDir,x
    lda px
    sta carX,x
    lda py
    sta carY,x
    stz carStun,x
    stz carPushX,x
    stz carPushY,x
    stz carDamage,x
    lda #PARKED
    sta carMode,x
    ; Save the last parked position before moving Rook out of the car.
    ; A passenger can then wait on the opposite side of this same car.
    lda job
    cmp #JOB_DROP
    bne :+
    lda actorPhase
    cmp #RIDING
    bne :+
    lda px
    sta actorX
    lda py
    sta actorY
:
    inc walking
    lda heading
    inc
    and #14
    sta heading
    jsr swapGear
    stz speed
    stz fracX
    stz fracY
    ; Start on a side of the car, not at the nose of an eastbound car.
    ; Test the entire walking footprint, then try the other side and ends.
    lda carDir,x
    and #1
    asl
    asl
    tax
    ldy #4
tryDoor:
    phy
    lda px
    clc
    adc doorX,x
    sta t3
    lda py
    clc
    adc doorY,x
    sta t4
    phx
    jsr doorClear
    plx
    ply
    bcs exitHere
    inx
    inx
    txa
    and #6
    tax
    dey
    bne tryDoor
    ; If boxed in on all sides, still allow the player to disembark.
    bra exited
exitHere:
    lda t3
    sta px
    lda t4
    sta py
exited:
    lda #FX_CLICK
    sta sound
    lda #MSG_ON_FOOT
    jmp notify
doorX: .word 20,$ffec,0,0
doorY: .word 0,0,20,$ffec

doorClear:
    ldx #6
corner:
    lda t4
    clc
    adc cornerY,x
    tay
    lda t3
    clc
    adc cornerX,x
    jsr solid
    bne blocked
    dex
    dex
    bpl corner
    ldx #CAR_END-2
occupied:
    lda carMode,x
    beq next
    lda t3
    sec
    sbc carX,x
    absolute
    cmp #16
    bcs next
    lda t4
    sec
    sbc carY,x
    absolute
    cmp #16
    bcc blocked
next:
    dex
    dex
    bpl occupied
    ldx #COP_END-2
police:
    lda officerHP,x
    beq safe
    lda t3
    sec
    sbc officerX,x
    absolute
    cmp #11
    bcs safe
    lda t4
    sec
    sbc officerY,x
    absolute
    cmp #12
    bcc blocked
safe:
    dex
    dex
    cpx #CIV_END
    bcs police
    sec
    rts
blocked:
    clc
    rts
cornerX: .word 4,4,$fffc,$fffc
cornerY: .word 4,$fffc,4,$fffc
.endproc

; One selector drives the marker, the dashboard and the grab itself.
; Score distance as max(dx,dy) + min(dx,dy)/2. Give passing traffic
; precedence over a recently parked ride while both are within reach.
.proc selectCar
    lda #CAR_END
    sta chosen
    lda #64
    sta nearest
    ldx #0
look:
    lda carMode,x
    beq next
    cmp #BURN
    beq next
    cmp #WRECKED
    beq next
    jsr carDistance
    lda distX
    cmp distY
    bcs horizontal
    lsr
    clc
    adc distY
    bra rate
horizontal:
    lda distY
    lsr
    clc
    adc distX
rate:
    cpx #COP_END
    bne ordinary
    ldy missionCar
    beq ordinary
    cmp #48
    bcs next
    stx chosen
    rts
ordinary:
    cmp #43
    bcs next
    ldy carMode,x
    cpy #PARKED
    bne compare
    clc
    adc #20
compare:
    cmp nearest
    bcs next
    sta nearest
    stx chosen
next:
    inx
    inx
    cpx #CAR_END
    bcc look
    rts
.endproc

; Carry is set for the player's own parked cars. A marked mission
; vehicle also occupies a parked slot but still counts as a theft.
.proc ownCar
    cpx #COP_END
    bcc other
    bne own
    lda missionCar
    bne other
own:
    sec
    rts
other:
    clc
    rts
.endproc

.proc takeCar
    stz seeking
    jsr ownCar
    bcs own
    lda #85
    jsr offence
    lda #MSG_THEFT
    jsr notify
    bra enter
own:
    lda #MSG_CAR
    jsr notify
enter:
    lda carKind,x
    sta vehicle
    lda carColor,x
    sta paint
    lda carDir,x
    asl
    asl
    sta heading
    lda carX,x
    sta px
    lda carY,x
    sta py
    stz carMode,x
    ; Leave the traffic slot empty for a beat even if its spawn check
    ; would otherwise fall on this exact frame.
    lda #60
    sta carTimer,x
    stz walking
    jsr swapGear
    stz fracX
    stz fracY
    stz speed
    lda #FX_CLICK
    sta sound
    rts
.endproc
