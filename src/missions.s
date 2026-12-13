; Story scenes run once per simulation tick. Only sceneResult can finish
; an encounter. Rendering, opening the atlas and resuming never advance it.
.a16
WAITING  = 0
APPROACH = 1
ENTERING = 2
RIDING   = 3
EXITING  = 4
WALK_OFF = 5
RETURNING = 6

.proc clearScene
    ldx #sceneEnd-sceneStart-2
clear:
    stz sceneStart,x
    dex
    dex
    bpl clear
    rts
.endproc

.proc setupScene
    jsr clearScene
    lda goal
    jeq done
    sta runNode
    ldx sceneTask
    lda escapeGoals,x
    sta escapeNode
    jsr setCurb
    lda job
    cmp #JOB_DROP
    bne hunt
    ; A checkpoint between stops represents a passenger already aboard.
    lda #RIDING
    sta actorPhase
    rts
hunt:
    cmp #JOB_HIT
    bne vehicleJob
    lda #6
    sta actorHP
    rts
vehicleJob:
    cmp #JOB_STEAL
    beq target
    cmp #JOB_CHASE
    bne done
target:
    inc missionCar
    lda nodeX
    sta carX+COP_END
    sta focusX
    lda nodeY
    sta carY+COP_END
    sta focusY
    lda #PARKED
    sta carMode+COP_END
    stz carDamage+COP_END
    stz carStun+COP_END
    stz carPushX+COP_END
    stz carPushY+COP_END
    stz carDir+COP_END
    lda job
    cmp #JOB_CHASE
    bne steal
    lda #2
    sta carKind+COP_END
    lda #3
    sta carColor+COP_END
    lda #12
    sta actorHP
    rts
steal:
    lda stepCount
    sta carKind+COP_END
    cmp #3
    bne paintCar
    lda #4
paintCar:
    sta carColor+COP_END
done:
    rts
.endproc

; The marked corner is on the pavement, outside both traffic lanes.
setCurb:
    lda goal
    jsr unpackNode
    lda nodeX
    clc
    adc #36
    ldx job
    cpx #JOB_DROP
    bne :+
    ; The doorstep touches the north face of the destination building.
    clc
    adc #20
:
    sta actorX
    sta spotX
    sta focusX
    lda nodeY
    clc
    adc #36
    sta actorY
    sta spotY
    sta focusY
    rts

focusDistance:
    lda focusX
    ldy focusY
    jmp distance

; Input A is the stop radius. Carry set means close enough on both axes.
inReach:
    cmp distX
    bcc @done
    cmp distY
@done:
    rts

sceneClear:
    lda #1
    sta sceneResult
    rts

.proc missionTick
    lda job
    beq done
    stz sceneCue
    stz workMeter
    lda goal
    beq done
    jsr focusDistance
    lda job
    cmp #JOB_CALL
    jeq phoneTick
    cmp #JOB_PICKUP
    jeq rideTick
    cmp #JOB_DROP
    jeq rideTick
    cmp #JOB_HIT
    jeq runnerTick
    cmp #JOB_CHASE
    jeq vanTick
    cmp #JOB_STEAL
    bne fixture
    lda walking
    bne done
    lda vehicle
    cmp stepCount
    jeq sceneClear
    lda #64
    jsr inReach
    bcc done
    lda #CUE_TAKE
    sta sceneCue
done:
    rts
fixture:
    cmp #JOB_FOOT
    beq foot
    cmp #JOB_PARK
    beq scanner
    lda #54
    jsr inReach
    bcc done
    lda #CUE_EQUIP
    ldx weapon
    bne cue
    lda #CUE_PULSE
    sta sceneCue
    lda pulse
    cmp #8
    jcs sceneClear
    rts
scanner:
    ldx challenge
    beq :+
    lda #CUE_KEEP
    sta sceneCue
:
    lda #60
    jsr inReach
    bcc reset
    lda #CUE_COP
    ldx walking
    bne cue
    ldx vehicle
    cpx stepCount
    bne cue
    lda #CUE_SCAN
    ldx challenge
    beq work
    lda #CUE_UNLOAD
    bra work
foot:
    lda #84
    jsr inReach
    bcc reset
    lda #CUE_WALK
    ldx walking
    beq cue
    lda #22
    jsr inReach
    bcs ready
    lda #CUE_CLOSER
cue:
    sta sceneCue
reset:
    stz stopped
    rts
ready:
    lda #CUE_USE
    ldx chapter
    cpx #10
    bne work
    lda #CUE_FIX
work:
    sta sceneCue
    lda pad
    bit #B_BUTTON
    beq reset
    lda speed
    bne reset
    inc stopped
    lda stopped
    bit #7
    bne gauge
    ldx #FX_CLICK
    stx sound
gauge:
    asl
    sta workMeter
    cmp #100
    jcc done
    lda job
    cmp #JOB_PARK
    bne finish
    ; The forged badge passes inspection.
    stz wanted
    stz heat
    stz cool
finish:
    jmp sceneClear
.endproc

; The phone is a deliberate interaction, never a drive-through trigger.
; Boosting past, braking and waiting nearby cannot accept a job.
.proc phoneTick
    lda #100
    jsr inReach
    bcs close
    stz actorTimer
    rts
close:
    ; Two short rings on approach. Stay quiet until the player returns.
    lda actorTimer
    cmp #15
    bcs prompt
    inc actorTimer
    cmp #0
    beq ring
    cmp #14
    bne prompt
ring:
    lda #FX_PHONE
    sta sound
prompt:
    lda #CUE_RING
    sta sceneCue
    lda #55
    jsr inReach
    bcc done
    lda speed
    bne done
    lda #CUE_ANSWER
    sta sceneCue
    lda pad
    bit #UP|DOWN|LEFT|RIGHT
    bne done
    lda tap
    bit #A_BUTTON
    beq done
    lda #FX_CLICK
    sta sound
    lda #2
    sta sceneResult
done:
    rts
.endproc

; Approach and departure use real positions. The door is chosen on the
; nearer side, with a fall back to the opposite side against a wall.
.proc chooseDoor
    lda heading
    asl
    tax
    lda offsetsX,x
    sta sideX
    lda offsetsY,x
    sta sideY
    lda heading
    inc
    inc
    and #12
    cmp #4
    beq south
    cmp #8
    beq west
    cmp #12
    beq north
    lda dx
    bra select
south:
    lda dy
    bra select
west:
    lda dx
    eor #$ffff
    bra select
north:
    lda dy
    eor #$ffff
select:
    ldx #1
    bit #$8000
    beq try
    jsr flip
try:
    jsr doorPoint
    lda walkX
    ldy walkY
    jsr solid
    beq here
    jsr flip
    jsr doorPoint
here:
    stx seatSide
    rts
flip:
    txa
    eor #3
    tax
    lda sideX
    eor #$ffff
    inc
    sta sideX
    lda sideY
    eor #$ffff
    inc
    sta sideY
    rts
offsetsY: .word 0,5,10,13
offsetsX: .word 14,13,10,5,0,$fffb,$fff6,$fff3,$fff2,$fff3,$fff6,$fffb,0,5,10,13
.endproc

doorPoint:
    lda px
    clc
    adc sideX
    sta walkX
    lda py
    clc
    adc sideY
    sta walkY
    rts

; Clamp each axis to the destination. The target crossing is clear of
; buildings. Chase legs run down connected roads from junction to junction.
.macro approachAxis pos, dest
    .local negative, reached, done
    lda dest
    sec
    sbc pos
    beq done
    bmi negative
    cmp actorStep
    bcc reached
    lda pos
    clc
    adc actorStep
    sta pos
    bra done
negative:
    eor #$ffff
    inc
    cmp actorStep
    bcc reached
    lda pos
    sec
    sbc actorStep
    sta pos
    bra done
reached:
    lda dest
    sta pos
done:
.endmacro

actorWalk:
    lda #1
    sta actorStep
moveActor:
    lda walkX
    cmp actorX
    beq :+
    lda #0
    bcs @face
    lda #$4000
@face:
    sta actorFlip
:
    approachAxis actorX,walkX
    approachAxis actorY,walkY
    lda actorX
    cmp walkX
    bne :+
    lda actorY
    cmp walkY
:
    rts

walkToCurb:
    lda spotX
    sta walkX
    lda spotY
    sta walkY
    jmp actorWalk

.proc rideTick
    lda actorPhase
    cmp #WALK_OFF
    jeq leave
    cmp #EXITING
    jeq unload
    cmp #RIDING
    jeq onboard
    cmp #RETURNING
    jeq back
    cmp #ENTERING
    jeq climb
    cmp #APPROACH
    jeq coming
    lda job
    cmp #JOB_DROP
    bne near
    lda #CUE_BACK
    sta sceneCue
near:
    lda #100
    jsr inReach
    bcc reset
    lda #CUE_FOOT
    ldx walking
    bne prompt
    lda stepCount
    beq carOK
    cmp vehicle
    beq carOK
    lda #CUE_TAXI
    bra prompt
carOK:
    lda #60
    jsr inReach
    bcs :+
    lda #CUE_CLOSE
    bra prompt
:
    lda #CUE_STOP
    sta sceneCue
    jsr parked
    bcc done
    jsr chooseDoor
    inc actorPhase
    lda #FX_CHIME
    sta sound
done:
    rts
prompt:
    sta sceneCue
reset:
    stz stopped
    rts

; Pulling away before the rider gets to the car aborts boarding.
coming:
    lda speed
    ora walking
    bne cancel
    lda #CUE_WAIT
    sta sceneCue
    jsr doorPoint
    jsr actorWalk
    bne done
    lda seatSide
    sta doorSide
    lda #FX_LATCH
    sta sound
    lda #24
    sta actorTimer
    lda #ENTERING
    sta actorPhase
    rts
cancel:
    stz stopped
    stz doorSide
    lda #RETURNING
    sta actorPhase
    rts
back:
    jsr walkToCurb
    bne done
    stz actorPhase
    rts
climb:
    lda walking
    bne cancel
    lda #CUE_IN
    sta sceneCue
    lda px
    sta walkX
    lda py
    sta walkY
    jsr actorWalk
    dec actorTimer
    bne done
    stz doorSide
    lda job
    cmp #JOB_PICKUP
    jeq sceneClear
    ; Reunited after changing cars. Restore the destination without
    ; restarting the clock or handing out another checkpoint.
    ldx sceneTask
    lda taskGoals,x
    sta goal
    jsr setCurb
    lda #RIDING
    sta actorPhase
    stz stopped
    lda #FX_CHIME
    sta sound
    rts
onboard:
    lda walking
    jne stranded
    lda #CUE_BOARD
    ldx chapter
    beq :+
    lda #CUE_LIN_IN
    cpx #4
    beq :+
    lda #CUE_CAL_IN
:
    sta sceneCue
    lda actorTimer
    cmp #230
    bcs look
    inc actorTimer
    cmp #64
    bcc look
    lda challenge
    beq storyLine
    lda #CUE_CAFE
    ldx chapter
    beq say
    lda #CUE_NEWS
    bra say
storyLine:
    lda #CUE_KIT
    ldx chapter
    beq say
    lda #CUE_LIN
    cpx #4
    beq say
    lda #CUE_CAL
say:
    sta sceneCue
look:
    lda #100
    jsr inReach
    bcc resetStop
    lda #60
    jsr inReach
    bcs :+
    lda #CUE_NEAR
    sta sceneCue
    bra resetStop
:
    lda #CUE_ARRIVE
    sta sceneCue
    jsr parked
    bcc wait
    jsr chooseDoor
    lda seatSide
    sta doorSide
    lda px
    sta actorX
    lda py
    sta actorY
    lda #EXITING
    sta actorPhase
    lda #24
    sta actorTimer
    lda #FX_LATCH
    sta sound
wait:
    rts
resetStop:
    stz stopped
    rts
unload:
    lda #CUE_OUT
    sta sceneCue
    jsr actorWalk
    dec actorTimer
    bne wait
    stz doorSide
    lda #WALK_OFF
    sta actorPhase
    lda #FX_LATCH
    sta sound
    rts
leave:
    lda #CUE_OUT
    sta sceneCue
    jsr walkToCurb
    bne wait
    lda #CUE_HOME
    sta sceneCue
    inc actorTimer
    lda actorTimer
    cmp #22
    jcs sceneClear
    rts

; An abandoned passenger waits beside the last car. Only that person
; can board the next ride, whether Rook stepped out or got pulled out.
stranded:
    stz actorPhase
    stz actorTimer
    stz stopped
    lda nearNode
    sta goal
    ; Reflect the driver's exit in the center of the car. If the other
    ; door is against a wall, wait beside Rook instead.
    lda actorX
    asl
    sec
    sbc px
    sta walkX
    lda actorY
    asl
    sec
    sbc py
    sta walkY
    tay
    lda walkX
    jsr solid
    beq clear
    lda actorX
    clc
    adc px
    lsr
    sta walkX
    lda actorY
    clc
    adc py
    lsr
    sta walkY
clear:
    lda walkX
    sta focusX
    sta spotX
    sta actorX
    lda walkY
    sta focusY
    sta spotY
    sta actorY
    rts

; Briefly require a full stop. Coasting to rest works as well as braking.
parked:
    lda #60
    jsr inReach
    bcc roll
    lda speed
    bne roll
    inc stopped
    lda stopped
    cmp #10
    rts
roll:
    stz stopped
    clc
    rts
.endproc

; A fleeing character and a getaway van both travel the actual street
; graph. The chase starts within sight, never while crossing the city.
.proc chaseStep
    lda actorPhase
    bne moving
    lda #110
    jsr inReach
    bcc done
    inc actorPhase
    lda #FX_CHIME
    sta sound
    jsr nextLeg
moving:
    lda actorFlash
    beq run
    dec actorFlash
    rts
run:
    lda #1
    sta actorStep
    lda job
    cmp #JOB_HIT
    bne van
    lda dayClock
    and #3
    beq done
    bra walk
van:
    lda dayClock
    and #3
    beq walk
    inc actorStep
walk:
    jsr moveActor
    bne done
    lda runNode
    cmp escapeNode
    bne nextLeg
    lda #3
    sta sceneResult
done:
    rts
nextLeg:
    lda runNode
    ldy escapeNode
    jsr route
    cmp #4
    bcs done
    ldx job
    cpx #JOB_CHASE
    bne :+
    sta carDir+COP_END
:
    asl
    tay
    lda runNode
    clc
    adc nodeStep,y
    sta runNode
    jsr unpackNode
    lda nodeX
    sta walkX
    lda nodeY
    sta walkY
    rts
.endproc

; Update both the world-space arrow and the nearest node on the atlas.
.proc trackActor
    lda actorX
    sta focusX
    clc
    adc #128
    xba
    and #31
    sta goal
    lda actorY
    sta focusY
    clc
    adc #128
    lsr
    lsr
    lsr
    and #$03e0
    ora goal
    sta goal
    rts
.endproc

.proc runnerTick
    lda actorPhase
    cmp #2
    jeq down
    lda liveShots
    ora blastTime
    beq bumper
    lda #8
    sta t4
    lda #9
    sta t5
    lda actorX
    ldy actorY
    jsr shotContact
    bne damage
bumper:
    lda pulse
    cmp #16
    bne car
    lda distX
    clc
    adc distY
    cmp #56
    bcc hit
car:
    lda walking
    bne miss
    lda speed
    cmp #$0100
    bcc miss
    lda px
    cmp lastX
    bne test
    lda py
    cmp lastY
    beq miss
test:
    lda bodyX
    clc
    adc #5
    cmp distX
    bcc miss
    lda bodyY
    clc
    adc #6
    cmp distY
    bcc miss
    lsr speed
    bra hit
miss:
    jsr chaseStep
    lda actorPhase
    beq wait
    lda #CUE_RUN
    sta sceneCue
    jmp trackActor
wait:
    rts
damage:
    cmp actorHP
    bcs hit
    sta t0
    lda actorHP
    sec
    sbc t0
    sta actorHP
    lda #16
    sta actorFlash
    bra miss
hit:
    stz actorHP
    stz actorFlash
    lda actorX
    sta localX
    lda actorY
    sta localY
    lda #COLOR {0}
    sta t1
    jsr startFall
    lda #2
    sta actorPhase
    lda #FX_CRASH
    sta sound
    lda #95
    jsr offence
    lda #28
    sta actorTimer
down:
    lda #CUE_DOWN
    sta sceneCue
    lda actorTimer
    beq dropped
    dec actorTimer
    rts
dropped:
    ; Pike drops a physical tape. It stays there if the driver passes it.
    lda stepCount
    jeq sceneClear
    lda #CUE_TAPE
    sta sceneCue
    lda walking
    beq wait
    lda #CUE_GET
    sta sceneCue
    lda #18
    jsr inReach
    jcs sceneClear
    rts
.endproc

.proc vanTick
    lda actorPhase
    cmp #2
    beq stoppedVan
    lda carMode+COP_END
    beq success
    cmp #BURN
    bne chase
    lda stepCount
    beq success
    lda #4
    sta sceneResult
    rts
chase:
    lda #12
    sec
    sbc carDamage+COP_END
    sta actorHP
    lda carX+COP_END
    sta actorX
    lda carY+COP_END
    sta actorY
    lda carStun+COP_END
    bne mark
    jsr chaseStep
    lda actorX
    sta carX+COP_END
    lda actorY
    sta carY+COP_END
mark:
    lda actorPhase
    beq done
    lda #CUE_VAN
    ldx stepCount
    beq announce
    lda #CUE_LIFT
    ldx walking
    beq announce
    lda #CUE_CATCH
announce:
    sta sceneCue
    jmp trackActor
success:
    stz actorHP
    stz missionCar
    lda #2
    sta actorPhase
    lda #36
    sta actorTimer
stoppedVan:
    lda #CUE_BROKE
    sta sceneCue
    dec actorTimer
    jeq sceneClear
done:
    rts
.endproc

; A story label and two 16x16 poses occupy the same OBJ area used by
; the Free Ride route ring. The left and right halves meet at sx.
.proc displayedStage
    ; Use the pickup sign and instructions again for a stranded passenger.
    ldx sceneTask
    lda job
    cmp #JOB_DROP
    bne done
    lda actorPhase
    cmp #RIDING
    bcc waiting
    cmp #RETURNING
    bne done
waiting:
    dex
    dex
done:
    rts
.endproc

.proc drawMission
    lda job
    jeq done
    lda goal
    jeq done
    lda focusX
    sec
    sbc camX
    sta sx
    lda focusY
    sec
    sbc camY
    sta sy
    jsr displayedStage
    txa
    xba
    ; Below the actor near the top of the screen, above everywhere else.
    ldy sy
    cpy #49
    bcs :+
    ora #$8000
:
    cmp scenePage
    beq current
    sta scenePage
    inc sceneUpload
current:
    lda job
    cmp #JOB_DROP
    beq drop
    cmp #JOB_PICKUP
    jeq rider
    cmp #JOB_STEAL
    beq targetCar
    cmp #JOB_CHASE
    bne runner
    lda actorPhase
    cmp #2
    jeq done
targetCar:
    lda sy
    ldx scenePage
    bmi lower
    sec
    sbc #6
    bra mark
lower:
    clc
    adc #6
mark:
    sta sy
    jmp label
runner:
    cmp #JOB_HIT
    bne device
    lda actorPhase
    cmp #2
    jne rider
    lda stepCount
    jeq done
    lda actorTimer
    jne done
    lda #SMALL {16} | COLOR {7}
    jsr frontSmall
    lda sy
    sec
    sbc #14
    sta sy
    lda #SMALL {32} | COLOR {1} | $8000
    jmp frontSmall
device:
    jsr label
    lda dayClock
    .repeat 4
        lsr
    .endrepeat
    and #2
    ora #(LARGE {16}+32) | COLOR {7}
    jmp frontSmall

drop:
    lda actorPhase
    cmp #RIDING
    bcc rider
    cmp #RETURNING
    beq rider
    cmp #RIDING
    bne arriving
    ; The little portrait above the weapon shows who's actually inside.
    lda sx
    pha
    lda sy
    pha
    lda #72
    sta sx
    lda #16
    sta sy
    lda #(LARGE {16}+32) | COLOR {6}
    jsr frontSmall
    pla
    sta sy
    pla
    sta sx
    jsr label
    jmp door
arriving:
    lda actorPhase
    cmp #WALK_OFF
    bne outside
    lda actorTimer
    bne door
outside:
    jsr rider
    lda spotX
    sec
    sbc camX
    sta sx
    lda spotY
    sec
    sbc camY
    sta sy
door:
    lda #LARGE {17} | COLOR {7}
    ldx actorPhase
    cpx #RIDING
    beq shut
    ora #2
shut:
    pha
    lda sy
    sec
    sbc #12
    sta sy
    pla
    pha
    jsr frontSmall
    lda sy
    clc
    adc #16
    sta sy
    pla
    clc
    adc #32
    jmp frontSmall

rider:
    lda actorX
    sec
    sbc camX
    sta sx
    lda actorY
    sec
    sbc camY
    sta sy
    lda job
    cmp #JOB_HIT
    beq show
    lda actorPhase
    cmp #ENTERING
    bcc show
    cmp #RETURNING
    bne body
show:
    jsr label
body:
    lda actorFlash
    and #2
    bne done
    lda dayClock
    ldx actorPhase
    bne stride
    lsr
    lsr
stride:
    lsr
    lsr
    and #2
    ora actorFlip
    ora #(LARGE {16}+32) | COLOR {6}
    jmp frontSmall

label:
    lda sx
    clc
    adc #16
    cmp #288
    bcs done
    lda sy
    cmp #254
    bcs done
    pha
    ldx scenePage
    bmi under
    sec
    sbc #17
    bra place
under:
    clc
    adc #17
    cmp #32
    bcs place
    lda #32
place:
    sta sy
    lda sx
    pha
    sec
    sbc #8
    sta sx
    lda #LARGE {16} | COLOR {7}
    jsr frontSmall
    lda sx
    clc
    adc #16
    sta sx
    lda #(LARGE {16}+2) | COLOR {7}
    jsr frontSmall
    pla
    sta sx
    pla
    sta sy
done:
    rts
.endproc
