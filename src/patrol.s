; A patrol slot keeps its officer even if the empty cruiser is stolen.
; Fast traffic gets a car chase. When the player slows down, a nearby
; patrol parks and an officer steps out on a clear side of the cruiser.
.a16
.proc deployOfficer
    lda carStun,x
    bne chase
    lda walking
    bne pedestrian
    lda speed
    cmp #$0110
    bcs chase
    lda #55
    bra range
pedestrian:
    lda #76
range:
    sta t0
    lda distX
    clc
    adc distY
    cmp t0
    bcs chase
    lda carDir,x
    and #1
    asl
    asl
    tay
    lda dx
    cpy #0
    beq side
    lda dy
side:
    bmi try
    iny
    iny
try:
    jsr door
    beq deploy
    tya
    eor #2
    tay
    jsr door
    bne chase
deploy:
    lda #VACANT
    sta carMode,x
    lda #180
    sta carTimer,x
    lda #6
    sta officerHP,x
    stz officerFlash,x
    stz officerGrab,x
    txa
    clc
    adc #4
    sta officerWait,x
    sec
    rts
chase:
    clc
    rts
door:
    lda carX,x
    clc
    adc stepX,y
    sta officerX,x
    lda carY,x
    clc
    adc stepY,y
    sta officerY,x
    phy
    tay
    lda officerX,x
    jsr solid
    ply
    cmp #0
    rts
stepX: .word 14,$fff2,0,0
stepY: .word 0,0,14,$fff2
.endproc

.proc patrolTick
    ldx #CIV_END
loop:
    lda officerHP,x
    jeq next
    lda officerX,x
    ldy officerY,x
    jsr distance
    txa
    sec
    sbc #CIV_END
    lsr
    cmp wanted
    jcs retire
    lda distX
    cmp #164
    jcs retire
    lda distY
    cmp #150
    jcs retire
    lda officerFlash,x
    beq :+
    dec officerFlash,x
:
    jsr officerContact
    bcs retire
    lda distX
    clc
    adc distY
    cmp #104
    bcs walk
    inc policeNear
    lda officerGrab,x
    bne walk
    lda officerWait,x
    beq fire
    dec officerWait,x
    bra walk
fire:
    jsr returnFire
walk:
    jsr pursueOnFoot
    bra next
retire:
    stz officerHP,x
    stz officerGrab,x
    stz officerFlash,x
    lda carMode,x
    cmp #BURN
    beq next
    cmp #WRECKED
    beq next
    cmp #VACANT
    bne wait
    ; The car stays available while it is still visible.
    lda carX,x
    sec
    sbc px
    absolute
    cmp #148
    bcs remove
    lda carY,x
    sec
    sbc py
    absolute
    cmp #132
    bcc next
remove:
    stz carMode,x
wait:
    lda #80
    sta carTimer,x
next:
    inx
    inx
    cpx #COP_END
    jcc loop
    rts
.endproc

.proc officerContact
    lda pulse
    cmp #8
    bcc bumper
    lda distX
    clc
    adc distY
    cmp #56
    bcc down
bumper:
    lda walking
    bne checkShot
    lda speed
    cmp #$0100
    bcc checkShot
    lda bodyX
    clc
    adc #4
    cmp distX
    bcc checkShot
    lda bodyY
    clc
    adc #4
    cmp distY
    bcs down
checkShot:
    lda liveShots
    ora blastTime
    beq alive
    lda #7
    sta t4
    lda #9
    sta t5
    lda officerX,x
    ldy officerY,x
    jsr shotContact
    beq alive
    cmp officerHP,x
    bcs down
    sta t0
    lda officerHP,x
    sec
    sbc t0
    sta officerHP,x
    stz officerGrab,x
    lda #28
    sta officerWait,x
alive:
    clc
    rts
down:
    lda officerX,x
    sta localX
    lda officerY,x
    sta localY
    lda #COLOR {4}
    sta t1
    phx
    jsr startFall
    plx
    lda #105
    jsr offence
    lda #MSG_OFFICER
    jsr notify
    sec
    rts
.endproc

; Each NPC shot heads for the position occupied when the alert flashed.
; It never tracks the player after it leaves the officer.
.proc returnFire
    lda officerX,x
    sta shotX,x
    lda officerY,x
    sta shotY,x
    stz shotFracX,x
    stz shotFracY,x
    lda px
    sec
    sbc officerX,x
    .repeat 4
        asl
    .endrepeat
    sta shotVX,x
    lda py
    sec
    sbc officerY,x
    .repeat 4
        asl
    .endrepeat
    sta shotVY,x
    lda #27
    sta shotTime,x
    stz shotType,x
    lda #5
    sta officerFlash,x
    txa
    asl
    clc
    adc #44
    sta officerWait,x
    lda sound
    bne done
    lda #FX_RETURN
    sta sound
done:
    rts
.endproc

; Pick a side door for a stopped car. A player on foot is followed at a
; distance. Progress belongs to one officer and resets on losing contact.
.proc pursueOnFoot
    lda px
    sta nodeX
    lda py
    sta nodeY
    lda distX
    cmp distY
    bcc vertical
    lda #SMALL {37} | COLOR {4}
    ldy dx
    bmi face
    ora #$4000
    bra face
vertical:
    lda #SMALL {18} | COLOR {4}
    ldy dy
    bmi face
    lda #SMALL {35} | COLOR {4}
face:
    sta officerPose,x
    lda walking
    beq car
    stz officerGrab,x
    lda distX
    clc
    adc distY
    cmp #32
    jcs step
    rts
car:
    lda speed
    cmp #$0100
    jcs reset
    lda bodyX
    cmp bodyY
    bcc side
    lda #12
    ldy dy
    bpl aimY
    lda #$fff4
aimY:
    clc
    adc nodeY
    sta nodeY
    bra check
side:
    lda #12
    ldy dx
    bpl :+
    lda #$fff4
:
    clc
    adc nodeX
    sta nodeX
check:
    lda officerX,x
    sec
    sbc nodeX
    absolute
    cmp #6
    bcs reset
    lda officerY,x
    sec
    sbc nodeY
    absolute
    cmp #6
    bcs reset
    inc officerGrab,x
    lda officerGrab,x
    cmp #PULL_TIME
    bcs extract
    cmp doorMeter
    bcc done
    sta doorMeter
done:
    rts
extract:
    phx
    jsr leaveCar
    jsr location
    plx
    stz officerGrab,x
    stz velX
    stz velY
    lda #48
    sta forcedExit
    sta invulnerable
    sta officerWait,x
    lda #7
    sta shake
    lda #FX_HURT
    sta sound
    lda #MSG_EJECT
    jmp notify
reset:
    stz officerGrab,x
step:
    txa
    clc
    adc dayClock
    and #3
    beq done
    lda officerX,x
    cmp nodeX
    beq moveY
    bcs left
    inc
    bra testX
left:
    dec
testX:
    sta t0
    ldy officerY,x
    jsr solid
    bne moveY
    lda t0
    sta officerX,x
moveY:
    lda officerY,x
    cmp nodeY
    beq done
    bcs up
    inc
    bra testY
up:
    dec
testY:
    sta t0
    tay
    lda officerX,x
    jsr solid
    bne done
    lda t0
    sta officerY,x
    rts
.endproc

.proc drawOfficers
    ldx #CIV_END
loop:
    lda officerHP,x
    beq next
    lda officerX,x
    sec
    sbc camX
    sta sx
    lda officerY,x
    sec
    sbc camY
    sta sy
    lda officerFlash,x
    beq patrol
    lda #SMALL {29} | COLOR {5}
    jsr frontSmall
patrol:
    lda dayClock
    lsr
    lsr
    and #2
    clc
    adc officerPose,x
    jsr frontSmall
    lda officerGrab,x
    bne warn
    lda officerWait,x
    cmp #12
    bcs next
warn:
    lda sy
    sec
    sbc #13
    sta sy
    lda #SMALL {47} | COLOR {5}
    jsr frontSmall
next:
    inx
    inx
    cpx #COP_END
    bcc loop
    rts
.endproc
