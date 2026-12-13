; World-space arcade projectiles. Position uses the same whole pixels and
; eight fractional bits as the driver. Patrols have their own five slots,
; so holding fire never starves a response from an officer.
.a16
.proc clearCombat
    ldx #combatEnd-combatStart-2
clear:
    stz combatStart,x
    dex
    dex
    bpl clear
    lda #HANDGUN
    sta otherWeapon
    lda walking
    jne swapGear
    rts
.endproc

swapGear:
    lda weapon
    ldy otherWeapon
    sty weapon
    sta otherWeapon
    stz flash
    stz doorMeter
    stz aimTime
    rts

.macro decActive timer
    lda timer
    beq :+
    dec timer
:
.endmacro

.proc combatTick
    stz doorMeter
    stz liveShots
    decActive fireWait
    decActive flash
    decActive aimTime
    decActive sparkTime
    decActive blastTime
    lda tap
    bit #R_BUTTON
    beq aim
    lda weapon
    inc
    inc
    cmp #ROCKET+2
    bcc equip
    lda #PULSE_GEAR
equip:
    sta weapon
    lda #FX_CLICK
    sta sound
    lda #62
    sta aimTime
aim:
    lda walking
    beq trigger
    lda pad
    bit #B_BUTTON
    beq trigger
    lda #3
    sta aimTime
trigger:
    lda weapon
    bne gun
    lda tap
    bit #Y_BUTTON
    beq move
    lda reload
    bne move
    lda #16
    sta pulse
    lda #56
    sta reload
    lda #FX_PULSE
    sta sound
    lda #18
    jsr offence
    lda #MSG_PULSE
    jsr notify
    bra move
gun:
    lda pad
    bit #Y_BUTTON
    beq move
    lda fireWait
    bne move
    jsr playerShot
move:
    jmp advanceShots
.endproc

.proc playerShot
    ldy #0
find:
    lda shotTime,y
    beq ready
    iny
    iny
    cpy #PLAYER_END
    bcc find
    rts
ready:
    ldx weapon
    txa
    sta shotType,y
    lda delay,x
    sta fireWait
    lda duration,x
    sta shotTime,y
    lda noises,x
    sta sound
    lda #4
    sta flash
    lda #20
    sta aimTime
    lda alarm,x
    jsr offence
    lda px
    sta shotX,y
    lda py
    sta shotY,y
    lda #0
    sta shotFracX,y
    sta shotFracY,y
    lda heading
    sta shotAngle,y
    ora velocity,x
    asl
    tax
    lda f:MOTION_BIN,x
    asl
    sta shotVX,y
    ldx weapon
    lda heading
    clc
    adc #12
    and #15
    ora velocity,x
    asl
    tax
    lda f:MOTION_BIN,x
    asl
    sta shotVY,y
    rts
;                    pulse, pistol, SMG, rifle, rocket
delay:     .word     0,16,5,9,48
duration:  .word     0,24,22,23,31
velocity:  .word     0,$0300,$0280,$0400,$0280
alarm:     .word     0,10,4,8,36
noises:    .word     0,FX_PISTOL,FX_SMG,FX_RIFLE,FX_ROCKET
.endproc

.macro shotAxis pos, fraction, velocity
    lda fraction,x
    clc
    adc velocity,x
    sta t0
    and #255
    sta fraction,x
    lda t0
    xba
    and #255
    cmp #128
    bcc :+
    ora #$ff00
:
    clc
    adc pos,x
    sta pos,x
.endmacro

; A single rectangle for the player's live shots. Most traffic and
; pedestrians can skip the slot loop. Allow for the widest bumper.
.macro extendBounds pos, low, high
    lda pos,x
    sec
    sbc #15
    cmp low
    bcs :+
    sta low
:
    clc
    adc #30
    cmp high
    bcc :+
    sta high
:
.endmacro

.proc advanceShots
    lda #$ffff
    sta shotLeft
    sta shotTop
    stz shotRight
    stz shotBottom
    ldx #SHOT_END-2
loop:
    lda shotTime,x
    jeq next
    dec shotTime,x
    jeq expire
    shotAxis shotX,shotFracX,shotVX
    shotAxis shotY,shotFracY,shotVY
    lda shotX,x
    ldy shotY,x
    jsr solid
    bne contact
    cpx #PLAYER_END
    bcs hostile
    inc liveShots
    extendBounds shotX,shotLeft,shotRight
    extendBounds shotY,shotTop,shotBottom
    bra next
expire:
    lda shotType,x
    cmp #ROCKET
    bne next
contact:
    jsr shotImpact
    bra next
hostile:
    lda wanted
    beq clear
    lda shotX,x
    ldy shotY,x
    jsr distance
    lda walking
    beq car
    lda distX
    cmp #7
    bcs next
    lda distY
    cmp #9
    bcs next
    lda #11
    bra damage
car:
    lda bodyX
    cmp distX
    bcc next
    lda bodyY
    cmp distY
    bcc next
    lda #7
damage:
    jsr hurt
    jsr shotImpact
clear:
    stz shotTime,x
next:
    dex
    dex
    jpl loop
    rts
.endproc

.proc shotImpact
    stz shotTime,x
    lda shotType,x
    cmp #ROCKET
    beq blast
    lda shotX,x
    sta sparkX
    lda shotY,x
    sta sparkY
    lda #6
    sta sparkTime
    rts
blast:
    lda shotX,x
    sta blastX
    lda shotY,x
    sta blastY
    lda #24
    sta blastTime
    lda #10
    sta shake
    lda #FX_BLAST
    sta sound
    rts
.endproc

; Test one live target at A,Y with half-size t4,t5. X and t0..t3
; survive. Return zero for no hit, or the amount of arcade damage.
; Two passes of the blast catch objects visited before the struck one.
.proc shotContact
    sta t6
    sty t7
    lda blastTime
    cmp #23
    bcc check
    lda blastX
    sec
    sbc t6
    absolute
    cmp #37
    bcs check
    sta target
    lda blastY
    sec
    sbc t7
    absolute
    cmp #37
    bcs check
    clc
    adc target
    cmp #52
    bcc heavy
check:
    lda liveShots
    beq miss
    lda t6
    cmp shotLeft
    bcc miss
    cmp shotRight
    bcs miss
    lda t7
    cmp shotTop
    bcc miss
    cmp shotBottom
    bcs miss
    phx
    ldx #PLAYER_END-2
loop:
    lda shotTime,x
    beq skip
    lda shotX,x
    sec
    sbc t6
    absolute
    cmp t4
    bcs skip
    lda shotY,x
    sec
    sbc t7
    absolute
    cmp t5
    bcs skip
    jsr shotImpact
    ldy shotType,x
    plx
    lda damage,y
    rts
skip:
    dex
    dex
    bpl loop
    plx
miss:
    lda #0
    rts
heavy:
    lda #32
    rts
damage: .word 0,3,2,6,32
.endproc

; Aim and flash share a bearing. Rook's facing at the moment of the shot
; is the only input to the velocity table. No target search or homing.
.proc drawCombat
    lda weapon
    beq shots
    lda aimTime
    ora flash
    beq shots
    lda px
    sec
    sbc camX
    sta t0
    lda py
    sec
    sbc camY
    sta t1
    lda heading
    asl
    tax
    lda flash
    beq sight
    lda offsetsX,x
    clc
    adc t0
    sta sx
    lda offsetsY,x
    clc
    adc t1
    sta sy
    lda #SMALL {29} | COLOR {5}
    jsr frontSmall
sight:
    lda aimTime
    beq shots
    lda offsetsX,x
    asl
    clc
    adc t0
    sta sx
    lda offsetsY,x
    asl
    clc
    adc t1
    sta sy
    lda #SMALL {2} | COLOR {7}
    jsr frontSmall
shots:
    ldx #SHOT_END-2
loop:
    lda shotTime,x
    beq next
    lda shotX,x
    sec
    sbc camX
    sta sx
    lda shotY,x
    sec
    sbc camY
    sta sy
    cpx #PLAYER_END
    bcs enemy
    lda shotAngle,x
    inc
    and #14
    tay
    lda shotType,x
    cmp #HANDGUN
    beq friendly
    cmp #ROCKET
    bne streak
    lda rockets,y
    ora #COLOR {5}
    bra emit
streak:
    cmp #SMG
    bne rifle
    lda tracers,y
    ora #COLOR {1}
    bra emit
rifle:
    lda tracers,y
    ora #COLOR {2}
    bra emit
friendly:
    lda #SMALL {10} | COLOR {5}
    bra emit
enemy:
    lda #SMALL {6} | COLOR {5}
emit:
    jsr frontSmall
next:
    dex
    dex
    bpl loop
    lda sparkTime
    beq blast
    lda sparkX
    sec
    sbc camX
    sta sx
    lda sparkY
    sec
    sbc camY
    sta sy
    lda #SMALL {28} | COLOR {5}
    jsr frontSmall
blast:
    lda blastTime
    beq done
    dec
    lsr
    lsr
    asl
    tay
    lda blastX
    sec
    sbc camX
    sta sx
    lda blastY
    sec
    sbc camY
    sta sy
    lda cloud,y
    ora #COLOR {5}
    jsr large
done:
    rts
cloud: .word LARGE {15},LARGE {15},LARGE {14},LARGE {13},LARGE {13},LARGE {12}
tracers:
    .word SMALL {40},SMALL {41},SMALL {43},SMALL {41}|$8000
    .word SMALL {40}|$8000,SMALL {41}|$c000,SMALL {43}|$4000,SMALL {41}|$4000
rockets:
    .word SMALL {39},SMALL {42},SMALL {45},SMALL {42}|$8000
    .word SMALL {39}|$8000,SMALL {42}|$c000,SMALL {45}|$4000,SMALL {42}|$4000
offsetsY:
    .word $fff0,$fff1,$fff5,$fffa
offsetsX:
    .word 0,6,11,15,16,15,11,6,0,$fffa,$fff5,$fff1,$fff0,$fff1,$fff5,$fffa
.endproc
