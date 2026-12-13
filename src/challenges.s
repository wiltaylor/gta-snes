; Free Ride side jobs have their own score records. A 16-bit result and its
; complement form one independently valid entry after the story save.
RECORDS = SAVE+80
RALLY   = 2
PILEUP  = 4
HOTSEAT = 6

.segment "RODATA"
gates: .word 9*32+16, 7*32+9, 12*32+8, 18*32+11, 21*32+14, 22*32+21
gateEnd:
challengeNames: .word rallyName, pileName, seatName
rallyName: .asciiz "BRIDGE RUN"
pileName:  .asciiz "PILEUP"
seatName:  .asciiz "HOT SEAT"

.segment "CODE"
.a16
.proc readBest
    lda challenge
    dec
    dec
    asl
    tax
    lda f:RECORDS,x
    eor f:RECORDS+2,x
    cmp #$ffff
    bne empty
    lda f:RECORDS,x
    cmp #1000
    bcc valid
empty:
    lda #0
valid:
    sta best
    rts
.endproc

.proc jobsOpen
    lda #JOBS
    sta state
    lda #RALLY
    sta challenge
    jsr panel
    put 3,3,"SIDE JOBS",MINT
    put 20,3,"LOW TIDE",DIM
    put 6,6,"BRIDGE RUN",CREAM
    put 6,8,"PILEUP",CREAM
    put 6,10,"HOT SEAT",CREAM
    put 3,19,"PERSONAL BEST",DIM
    controlTip 3,23,"A START JOB    B CANCEL","X START JOB    Z CANCEL",MINT
    jmp jobsDraw
.endproc

.proc jobsDraw
    lda #CREAM|32
    sta HUD+64*6+6
    sta HUD+64*8+6
    sta HUD+64*10+6
    lda challenge
    xba
    lsr
    lsr
    tax
    lda #MINT|'>'
    sta HUD+64*4+6,x
    ldx #50
    lda #CREAM|32
erase:
    sta HUD+64*14+6,x
    sta HUD+64*15+6,x
    sta HUD+64*16+6,x
    dex
    dex
    bpl erase
    jsr readBest
    lda best
    beq none
    decimal best,3,20,19,GOLD
    bra units
none:
    put 20,19,"---",GOLD
units:
    lda challenge
    cmp #PILEUP
    beq crashes
    put 24,19,"SEC  ",DIM
    lda challenge
    cmp #RALLY
    bne sirens
    put 3,14,"CROSS SIX BRIDGES IN 99",SKY|$80
    put 3,15,"SECONDS. HIT EVERY GATE",SKY|$80
    put 3,16,"TO SET A TIME.",SKY|$80
    rts
crashes:
    put 24,19,"HITS ",DIM
    put 3,14,"45 SECONDS TO RAM CARS",SKY|$80
    put 3,15,"AND STREET PROPS. BOOST",SKY|$80
    put 3,16,"AND PULSE FOR BIG HITS.",SKY|$80
    rts
sirens:
    put 3,14,"START AT FIVE STARS.",SKY|$80
    put 3,15,"SURVIVE AS LONG AS YOU",SKY|$80
    put 3,16,"CAN WITHOUT A REPAIR.",SKY|$80
    rts
.endproc

.proc jobsTick
    lda tap
    bit #B_BUTTON
    beq move
    stz challenge
    jmp openPause
move:
    bit #UP|LEFT
    beq down
    dec challenge
    dec challenge
    bne click
    lda #HOTSEAT
    sta challenge
    bra click
down:
    bit #DOWN|RIGHT
    beq launch
    inc challenge
    inc challenge
    lda challenge
    cmp #HOTSEAT+2
    bcc click
    lda #RALLY
    sta challenge
click:
    lda #FX_CLICK
    sta sound
    jmp jobsDraw
launch:
    bit #START|A_BUTTON
    beq wait
    ; Free Ride never writes this departure position to the story record.
    jsr checkpoint
    lda dayClock
    sta returnClock
    jmp retry
wait:
    rts
.endproc

; All attempts start in the same coupe, on the same crossing. Keep the
; driver's Free Ride car and departure point for the trip back.
.proc jobStart
    lda #15*256+14
    sta px
    lda #16*256+14
    sta py
    stz vehicle
    stz paint
    lda #$bc39
    sta random
    lda challenge
    cmp #RALLY
    bne headingNorth
    lda #4
    sta heading
    stz dayClock
    rts
headingNorth:
    stz heading
    lda #5120
    ldx challenge
    cpx #PILEUP
    beq :+
    lda #8192
:
    sta dayClock
    rts
.endproc

.proc setupChallenge
    stz score
    stz gate
    stz recordSet
    stz failed
    lda #60
    sta ticks
    lda #FX_CLICK
    sta sound
    lda challenge
    cmp #RALLY
    bne crash
    lda gates
    sta goal
    lda #99
    sta seconds
    lda #MSG_RACE
    jmp notify
crash:
    cmp #PILEUP
    bne chase
    lda #45
    sta seconds
    lda #MSG_PILEUP
    jmp notify
chase:
    lda #500
    jsr offence
    lda #MSG_HOTSEAT
    jmp notify
.endproc

.proc challengeTick
    lda challenge
    cmp #PILEUP
    bne damage
    lda score
    clc
    adc smashed
    sta score
damage:
    lda health
    bne clock
    lda challenge
    cmp #RALLY
    jeq jobFailed
    jmp jobResult
clock:
    dec ticks
    bne check
    lda #60
    sta ticks
    lda challenge
    cmp #HOTSEAT
    bne countdown
    inc score
    lda score
    cmp #999
    jcs jobResult
    lda #500
    jmp offence
countdown:
    dec seconds
    bne check
    lda challenge
    cmp #RALLY
    jeq jobFailed
    jmp jobResult
check:
    lda challenge
    cmp #RALLY
    bne done
    lda walking
    bne done
    lda goal
    jsr unpackNode
    lda nodeX
    ldy nodeY
    jsr distance
    lda distX
    cmp #34
    bcs done
    lda distY
    cmp #34
    bcs done
    inc gate
    inc gate
    ldx gate
    cpx #(gateEnd-gates)
    bcs finish
    lda gates,x
    sta goal
    lda #FX_COIN
    sta sound
    lda #MSG_GATE
    jmp notify
finish:
    ; Round up to the nearest second, so 0 remains an unset time.
    lda #100
    sec
    sbc seconds
    sta score
    jmp jobResult
done:
    rts
.endproc

.proc challengeHUD
    ldx challenge
    lda challengeNames-2,x
    ldx #MINT
    ldy #64*26+2
    jsr print
    lda challenge
    cmp #RALLY
    bne total
    put 13,26,"GATE  /6",DIM
    lda gate
    lsr
    clc
    adc #'1'
    ora #GOLD
    sta HUD+64*26+36
    decimal navRange,4,26,26,GOLD
    put 30,26,"M",DIM
    rts
total:
    decimal score,3,22,26,GOLD
    lda challenge
    cmp #PILEUP
    bne time
    put 26,26,"HITS",DIM
    rts
time:
    put 26,26,"SEC",DIM
    rts
.endproc

jobFailed:
    inc failed

.proc jobResult
    lda #RESULT
    sta state
    stz sceneTime
    jsr readBest
    lda failed
    bne miss
    lda score
    beq success
    ldy best
    beq newBest
    cmp best
    beq success
    bcc faster
    lda challenge
    cmp #RALLY
    beq success
    bra newBest
faster:
    lda challenge
    cmp #RALLY
    bne success
newBest:
    lda score
    sta best
    sta f:RECORDS,x
    eor #$ffff
    sta f:RECORDS+2,x
    inc recordSet
    lda #2500
    jsr award
success:
    lda #FX_CLEAR
    bra cue
miss:
    lda #FX_BLAST
cue:
    sta sound
    jsr panel
    ldx challenge
    lda challengeNames-2,x
    ldy #64*4+6
    ldx #MINT
    jsr print
    lda failed
    beq completed
    put 3,8,"DID NOT FINISH",RED
    bra tally
completed:
    lda recordSet
    beq normal
    put 3,8,"NEW BEST!  +$2500",GOLD
    bra tally
normal:
    put 3,8,"RUN COMPLETE",GOLD
tally:
    put 3,12,"RESULT",DIM
    decimal score,3,19,12,CREAM
    put 3,14,"BEST",DIM
    decimal best,3,19,14,GOLD
    lda challenge
    cmp #PILEUP
    beq hits
    put 23,12,"SEC",DIM
    put 23,14,"SEC",DIM
    bra keys
hits:
    put 23,12,"HITS",DIM
    put 23,14,"HITS",DIM
keys:
    controlTip 3,20,"A  TRY AGAIN","X  TRY AGAIN",MINT
    controlTip 3,22,"B  BACK TO FREE RIDE","Z  BACK TO FREE RIDE",DIM
    rts
.endproc

.proc resultsTick
    ; Ignore the brake or boost held as the job ended.
    lda sceneTime
    cmp #12
    bcc wait
    lda tap
    bit #START|A_BUTTON
    jne retry
    bit #B_BUTTON
    jne leaveChallenge
wait:
    rts
.endproc

leaveChallenge:
    stz challenge
    lda returnClock
    sta dayClock
    jmp retry
