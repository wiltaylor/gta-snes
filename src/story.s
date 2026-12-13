.segment "RODATA"
.include "story.inc"
.include "places.inc"

.segment "CODE"
.a16

; The save is a small, versioned record in HiROM battery RAM. Write the
; magic last so an interrupted first save never looks valid.
SAVE_MAGIC = $4842
VERSION = 1
SAVE_SIZE = 74

.proc checkSave
    stz saved
    lda f:SAVE
    cmp #SAVE_MAGIC
    bne invalid
    lda f:SAVE+2
    cmp #VERSION
    bne invalid
    ldx #SAVE_SIZE-2
    lda #$16c5
checksum:
    asl
    adc #0
    eor f:SAVE+4,x
    dex
    dex
    bpl checksum
    cmp f:SAVE+4+SAVE_SIZE
    bne invalid
    lda f:SAVE+4
    bit #1
    bne invalid
    cmp #FINISH+1
    bcs invalid
    ; Validate all values used as indices or addresses before restoring.
    lda f:SAVE+6
    cmp #192
    bcc invalid
    cmp #8000
    bcs invalid
    lda f:SAVE+8
    cmp #192
    bcc invalid
    cmp #8000
    bcs invalid
    lda f:SAVE+10
    cmp #5
    bcs invalid
    lda f:SAVE+12
    and #$feff
    cmp #5
    bcs invalid
    lda f:SAVE+18
    cmp #28
    bcs invalid
    lda f:SAVE+22
    cmp #3
    bcs invalid
    inc saved
invalid:
    rts
.endproc

.proc persist
    lda freeRide
    bne done
    lda stage
    sta saveBuffer
    lda checkpointX
    sta saveBuffer+2
    lda checkpointY
    sta saveBuffer+4
    lda checkpointCar
    sta saveBuffer+6
    lda checkpointInk
    sta saveBuffer+8
    lda cash
    sta saveBuffer+10
    lda smashes
    sta saveBuffer+12
    lda tapes
    sta saveBuffer+14
    lda busts
    sta saveBuffer+16
    lda radio
    sta saveBuffer+18
    ldx #52
copy:
    lda tapeFlags,x
    sta saveBuffer+20,x
    dex
    dex
    bpl copy
    lda #0
    sta f:SAVE
    lda #VERSION
    sta f:SAVE+2
    ldx #SAVE_SIZE-2
    lda #$16c5
checksum:
    asl
    adc #0
    eor saveBuffer,x
    pha
    lda saveBuffer,x
    sta f:SAVE+4,x
    pla
    dex
    dex
    bpl checksum
    sta f:SAVE+4+SAVE_SIZE
    lda #SAVE_MAGIC
    sta f:SAVE
    lda #1
    sta saved
done:
    rts
.endproc

restore:
    lda f:SAVE+4
    sta stage
    lda f:SAVE+6
    sta checkpointX
    lda f:SAVE+8
    sta checkpointY
    lda f:SAVE+10
    sta checkpointCar
    lda f:SAVE+12
    sta checkpointInk
    lda f:SAVE+14
    sta cash
    lda f:SAVE+16
    sta smashes
    lda f:SAVE+18
    sta tapes
    lda f:SAVE+20
    sta busts
    lda f:SAVE+22
    sta radio
    ldx #52
@flags:
    lda f:SAVE+24,x
    sta tapeFlags,x
    dex
    dex
    bpl @flags
    rts

checkpoint:
    lda px
    sta checkpointX
    lda py
    sta checkpointY
    lda vehicle
    sta checkpointCar
    ; The previous unused high byte of the paint word records travel mode.
    lda walking
    xba
    ora paint
    sta checkpointInk
    rts

.proc startGame
    ldx #dpEnd-px-2
clearDP:
    stz px,x
    dex
    dex
    bpl clearDP
    ldx #bssEnd-carMode-2
clearBSS:
    stz carMode,x
    dex
    dex
    bpl clearBSS
    stz freeRide
    lda #15*256+14
    sta checkpointX
    lda #16*256+70
    sta checkpointY
    lda #1
    sta radio
    lda menu
    cmp saved
    beq chosenMode
    bcc resume
    inc freeRide
    bra chosenMode
resume:
    jsr restore
    lda stage
    cmp #FINISH
    bne chosenMode
    inc freeRide
chosenMode:
    lda #$bc39
    sta random
    jsr resetDrive
    lda freeRide
    bne play
    jmp openBrief
play:
    jmp render
.endproc

; Re-enter at the last objective. Never take an active chase or a running
; clock into a briefing. Retrying a stolen-vehicle job restores its vehicle.
resetDrive:
    lda checkpointX
    sta px
    lda checkpointY
    sta py
    lda checkpointCar
    sta vehicle
    lda checkpointInk
    and #255
    sta paint
    stz walking
    stz seeking
    stz speed
    stz invulnerable
    stz fracX
    stz fracY
    stz velX
    stz velY
    stz heading
    stz heat
    stz wanted
    stz policeNear
    stz cool
    stz shake
    stz msgTime
    stz garageWait
    stz brakeTime
    stz debrisTime
    stz boosting
    stz pulse
    stz reload
    stz tap
    stz menu
    stz sceneTime
    stz failCause
    stz pin
    lda #PLAY
    sta state
    lda #100
    sta health
    sta nitro
    lda challenge
    beq :+
    jsr jobStart
:
    jsr location
    jsr clearStreets
    jsr seedTraffic
    lda challenge
    bne :+
    lda checkpointInk
    bit #$0100
    beq :+
    jsr restoreWalk
:
    jsr loadWorld
    lda freeRide
    bne @free
    jmp setupTask
@free:
    stz goal
    stz job
    stz seconds
    lda challenge
    jne setupChallenge
    lda #MSG_RIDE
    jmp notify

; A checkpoint reached on foot must remain on foot, including the objective
; to return to a vehicle. Park the last car on the crossing beside Rook.
.proc restoreWalk
    inc walking
    jsr swapGear
    lda vehicle
    sta carKind+COP_END+2
    lda paint
    sta carColor+COP_END+2
    stz carDir+COP_END+2
    lda #PARKED
    sta carMode+COP_END+2
    lda nearNode
    jsr unpackNode
    ldy py
    sty carY+COP_END+2
    lda px
    cmp nodeX
    bcs left
    clc
    adc #20
    bra probeSide
left:
    sec
    sbc #20
probeSide:
    sta carX+COP_END+2
    jsr solid
    beq done
    lda nodeX
    sta carX+COP_END+2
    lda nodeY
    sta carY+COP_END+2
done:
    rts
.endproc

.proc setupTask
    ldx stage
    lda chapterTable,x
    sta chapter
    lda taskTypes,x
    sta job
    lda taskGoals,x
    sta goal
    lda taskParams,x
    sta stepCount
    lda taskSeconds,x
    sta seconds
    lda #60
    sta ticks
    stz stopped
    stz flight
    stz pin
    lda taskHeat,x
    beq noAlarm
    jsr offence
noAlarm:
    lda job
    cmp #JOB_DISABLE
    bne :+
    ; Scripted jammer and lock objectives use the pulse.
    stz weapon
:
    lda job
    cmp #JOB_BOARD
    bne targetCar
    lda walking
    bne done
    jmp restoreWalk
targetCar:
    cmp #JOB_STEAL
    bne done
    lda goal
    jsr unpackNode
    lda nodeX
    sta carX+COP_END
    lda nodeY
    sta carY+COP_END
    lda stepCount
    sta carKind+COP_END
    cmp #3
    bne yellow
    lda #4
yellow:
    sta carColor+COP_END
    lda #PARKED
    sta carMode+COP_END
    stz carDamage+COP_END
    stz carStun+COP_END
    stz carDir+COP_END
done:
    rts
.endproc

; Advance exactly one task per tick, even where two objectives coincide.
.proc storyTick
    lda challenge
    jne challengeTick
    lda health
    jne alive
    lda #1
    sta failCause
    jmp fail
alive:
    jsr checkWorkshop
    lda state
    cmp #PLAY
    jne done
    lda freeRide
    jne done
    lda seconds
    beq dispatch
    dec ticks
    bne dispatch
    lda #60
    sta ticks
    dec seconds
    bne dispatch
    lda job
    cmp #JOB_SURVIVE
    jeq complete
    lda #2
    sta failCause
    jmp fail
dispatch:
    lda job
    cmp #JOB_SURVIVE
    jeq done
    cmp #JOB_EVADE
    bne smash
    lda heat
    jeq complete
    ; Pulling away accumulates separation even when another offence
    ; would otherwise keep a story pursuit going forever.
    lda speed
    cmp #$0180
    bcc slowdown
    lda policeNear
    beq gain
    lda boosting
    beq wait
gain:
    inc flight
    lda flight
    cmp #400
    bcc wait
    stz heat
    stz wanted
    stz cool
    jmp complete
slowdown:
    lda policeNear
    beq wait
    lda flight
    beq wait
    dec flight
wait:
    rts
smash:
    cmp #JOB_SMASH
    bne steal
    lda stepCount
    sec
    sbc smashed
    jcc complete
    jeq complete
    sta stepCount
    rts
steal:
    cmp #JOB_STEAL
    bne board
    lda walking
    bne done
    lda vehicle
    cmp stepCount
    beq complete
    rts
board:
    cmp #JOB_BOARD
    bne place
    lda walking
    beq complete
    rts
place:
    lda goal
    jsr unpackNode
    lda nodeX
    ldy nodeY
    jsr distance
    lda distX
    cmp #33
    bcs resetStop
    lda distY
    cmp #33
    bcs resetStop
    lda job
    cmp #JOB_FOOT
    bne disable
    lda walking
    bne complete
    rts
disable:
    cmp #JOB_DISABLE
    bne park
    lda pulse
    cmp #8
    bcs complete
    rts
park:
    cmp #JOB_PARK
    bne complete
    lda walking
    bne resetStop
    lda vehicle
    cmp stepCount
    bne resetStop
    lda speed
    cmp #$40
    bcs resetStop
    inc stopped
    lda stopped
    cmp #30
    bcs complete
    rts
resetStop:
    stz stopped
done:
    rts
complete:
    lda #FX_CLEAR
    sta sound
    lda #500
    jsr award
    lda chapter
    sta prevChapter
    inc stage
    inc stage
    jsr checkpoint
    lda stage
    cmp #FINISH
    bcc next
    jsr persist
    lda #16
    sta chapter
    jmp openEnding
next:
    jsr setupTask
    jsr persist
    lda chapter
    cmp prevChapter
    bne newCall
    lda #MSG_SAVED
    jmp notify
newCall:
    lda #100
    sta health
    sta nitro
    stz speed
    jmp openBrief
fail:
    lda #FX_BLAST
    sta sound
    inc busts
    jmp gameOver
.endproc
