; Physical contact is separate from the pulse. A disabled AI still has
; solid bumpers, including while it is sliding away from a previous hit.
.a16
.proc carContact
    lda liveShots
    ora blastTime
    beq pulseCheck
    lda carDir,x
    and #1
    asl
    tay
    lda halfX,y
    clc
    adc #2
    sta t4
    lda halfY,y
    clc
    adc #2
    sta t5
    lda carX,x
    ldy carY,x
    jsr shotContact
    beq pulseCheck
    clc
    adc carDamage,x
    sta carDamage,x
    cmp #12
    jcs wreckCar
pulseCheck:
    lda pulse
    cmp #8
    bcc bump
    lda distX
    cmp #50
    bcs bump
    clc
    adc distY
    cmp #67
    bcs bump
    lda distY
    cmp #50
    jcc wreckCar
bump:
    lda carMode,x
    cmp #VACANT
    bne :+
    stz isCop
:
    lda distX
    cmp #28
    bcs clear
    lda distY
    cmp #28
    bcs clear
    lda carDir,x
    and #1
    asl
    tay
    lda walking
    beq driving
    ; Civilian drivers yield at the door. Patrols still try to catch Rook.
    lda isCop
    beq clear
    lda carStun,x
    bne clear
    lda halfX,y
    clc
    adc #5
    cmp distX
    bcc clear
    lda halfY,y
    clc
    adc #6
    cmp distY
    bcc clear
    lda #49
    sta carStun,x
    lda #12
    jmp hurt
clear:
    rts
driving:
    lda halfX,y
    clc
    adc bodyX
    sta t0
    sec
    sbc distX
    beq clear
    bcc clear
    sta t1
    lda halfY,y
    clc
    adc bodyY
    sta t2
    sec
    sbc distY
    beq clear
    bcc clear
    ; Resolve along the axis of least penetration. Retain the tangential
    ; component of movement so a sideswipe needn't stop either vehicle.
    cmp t1
    bcc vertical
    stz hitAxis
    lda dy
    sta hitOffset
    lda dx
    sta hitSign
    lda velX
    jsr closing
    lda t0
    jsr signed
    clc
    adc px
    sta t3
    ldy carY,x
    jsr carSpace
    bcc blockX
    lda t3
    sta carX,x
    jmp impact
blockX:
    lda lastX
    sta px
    bra blocked
vertical:
    lda #2
    sta hitAxis
    lda dx
    sta hitOffset
    lda dy
    sta hitSign
    lda velY
    jsr closing
    lda t2
    jsr signed
    clc
    adc py
    sta t3
    tay
    lda carX,x
    jsr carSpace
    bcc blockY
    lda t3
    sta carY,x
    jmp impact
blockY:
    lda lastY
    sta py
blocked:
    stz speed
    jsr location
    jmp impact
closing:
    jsr signed
    bpl :+
    lda #0
:
    sta hitSpeed
    rts
signed:
    ldy hitSign
    bpl :+
    eor #$ffff
    inc
:
    rts
halfX: .word 7,13
halfY: .word 13,7
.endproc

; The same 7-pixel clearance as driving. Don't push parked mission targets
; away from their marker or force another vehicle into a wall or the bay.
; Input A,Y is the candidate centre. Preserve X and t0..t3.
.proc carSpace
    sta t4
    sty t5
    cpx #COP_END
    bne check
    lda job
    cmp #JOB_STEAL
    beq blocked
check:
    lda t5
    sec
    sbc #7
    tay
    lda t4
    sec
    sbc #7
    jsr solid
    bne blocked
    lda t4
    clc
    adc #7
    jsr solid
    bne blocked
    lda t5
    clc
    adc #7
    tay
    lda t4
    sec
    sbc #7
    jsr solid
    bne blocked
    lda t4
    clc
    adc #7
    jsr solid
    bne blocked
    sec
    rts
blocked:
    clc
    rts
.endproc

.proc impact
    lda carStun,x
    beq first
    ; Sustained pressure is a shove. Apply a speed cap but no extra
    ; crash sounds, heat or score while the bumpers remain in contact.
    lda hitSpeed
    cmp #$0150
    bcc done
    lda #$0150
    sta speed
done:
    rts
first:
    lda #20
    sta carStun,x
    lda hitSpeed
    cmp #$0040
    jcc police
    ; A hard shunt counts for Pileup and the story diversion. Reserve
    ; wrecks, fire and cash awards for deliberate attacks.
    cmp #$01c0
    bcc slow
    inc smashed
    ; Two hard impacts will also stop a marked getaway van.
    cpx #COP_END
    bne :+
    lda job
    cmp #JOB_CHASE
    bne :+
    ; A short stall gives the driver time to get out and steal the van.
    lda #80
    sta carStun,x
    lda carDamage,x
    clc
    adc #6
    sta carDamage,x
    cmp #12
    jcs wreckCar
:
    lda #24
    jsr offence
slow:
    lda speed
    lsr
    sta speed
    lda #FX_CRASH
    sta sound
    lda #4
    sta shake
    ; Normal impulse grows with closing speed. A glancing impact
    ; carries the other car off the driving line, away from our centre.
    lda hitSpeed
    asl
    xba
    and #15
    clc
    adc #2
    sta t0
    ldy hitSign
    bpl :+
    eor #$ffff
    inc
:
    sta t1
    lda t0
    cmp #5
    bcc straight
    clc
    adc #2
    ldy hitOffset
    bne side
    ; On a square hit, slide toward the road centre, away from walls.
    pha
    lda hitAxis
    bne eastWest
    lda carY,x
    bra lane
eastWest:
    lda carX,x
lane:
    bit #128
    bne positive
    pla
    bra negative
positive:
    pla
    bra store
side:
    bpl store
negative:
    eor #$ffff
    inc
    bra store
straight:
    lda #0
store:
    ldy hitAxis
    bne vertical
    sta carPushY,x
    lda t1
    sta carPushX,x
    bra police
vertical:
    sta carPushX,x
    lda t1
    sta carPushY,x
police:
    lda isCop
    jeq done
    lda #49
    sta carStun,x
    lda #12
    jmp hurt
.endproc

; Signed impulses lose one unit per frame. Convert quarters of a pixel
; to a short decelerating slide, stopping each axis independently.
.macro slide coord, other, impulse, horizontal
    .local negative, move, stop, done
    lda impulse,x
    beq done
    bmi negative
    dec impulse,x
    clc
    adc #3
    lsr
    lsr
    bra move
negative:
    inc impulse,x
    eor #$ffff
    clc
    adc #4
    lsr
    lsr
    eor #$ffff
    inc
move:
    clc
    adc coord,x
    sta t3
    .if horizontal
        ldy other,x
    .else
        tay
        lda other,x
    .endif
    jsr carSpace
    bcc stop
    lda t3
    sta coord,x
    bra done
stop:
    stz impulse,x
done:
.endmacro

coastCar:
    dec carStun,x
    slide carX,carY,carPushX,1
    slide carY,carX,carPushY,0
    rts

.proc wreckCar
    cpx #COP_END
    bne :+
    lda job
    cmp #JOB_STEAL
    beq done
:
    lda isCop
    beq scoreCivil
    lda #100
    jsr offence
    lda #250
    jsr award
    lda #MSG_POLICE
    jsr notify
    bra explode
scoreCivil:
    lda #65
    jsr offence
    lda #100
    jsr award
    lda #MSG_WRECK
    jsr notify
explode:
    lda #BURN
    sta carMode,x
    lda #28
    sta carTimer,x
    inc smashes
    inc smashed
    lda #10
    sta shake
    lda #FX_BLAST
    sta sound
done:
    rts
.endproc
