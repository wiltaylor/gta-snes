; BG3 uses eight 2bpp subpalettes. Bit 13 keeps its high-priority
; text legible over the world and passing objects.
CREAM = $2000
MINT  = $2400
GOLD  = $2800
RED   = $2c00
DIM   = $3000
SKY   = $3400
PINK  = $3800
LIME  = $3c00

.a16
; Fixed-width unsigned decimal. A = value, X = colour, Y = last glyph.
.macro decimal value, digits, xx, yy, palette
    lda #digits
    sta t6
    lda value
    ldx #palette
    ldy #((yy)*64+((xx)+digits-1)*2)
    jsr number
.endmacro

number:
    stx ink
@digit:
    sta $4204
    a8
    lda #10
    sta $4206
    a16
    ; Respect the hardware divider's 16-cycle latency.
    .repeat 7
        nop
    .endrepeat
    lda $4216
    ora #'0'
    ora ink
    sta HUD,y
    dey
    dey
    lda $4214
    dec t6
    bne @digit
    rts

; A = contents of five 20-unit segments, X = colour, Y = first glyph.
meter:
    sta t5
    stx ink
    ldx #5
@draw:
    lda t5
    beq @empty
    sec
    sbc #20
    bcs :+
    lda #0
:
    sta t5
    lda #1
    ora ink
    bra @write
@empty:
    lda #DIM | 2
@write:
    sta HUD,y
    iny
    iny
    dex
    bne @draw
    rts

; Keep the atlas, pause screen and dashboard in sync through the second
; half of a pursuit or a return trip for a passenger.
.proc currentTask
    lda job
    cmp #JOB_HIT
    bne normal
    lda actorPhase
    cmp #2
    bne normal
    lda stepCount
    beq normal
    lda #tape
    rts
normal:
    jsr displayedStage
    chooseText taskLabels,keyTasks
    rts
.pushseg
.segment "RODATA"
tape: .asciiz "GET CAL'S TAPE ON FOOT"
.popseg
.endproc

.proc currentHint
    lda job
    cmp #JOB_PARK
    bne checkVan
    ldx challenge
    beq usual
    ldx #CUE_UNLOAD
    bra hint
checkVan:
    cmp #JOB_CHASE
    bne usual
    lda stepCount
    beq usual
    ldx #CUE_LIFT
hint:
    chooseText cues,keyCues
    rts
usual:
    jsr displayedStage
    lda taskTypes,x
    tax
    cpx #JOB_HIT
    bne normal
    lda actorPhase
    cmp #2
    bne normal
    ldx #CUE_GET
    lda walking
    bne :+
    ldx #CUE_TAPE
:
    chooseText cues,keyCues
    rts
normal:
    chooseText hints,keyHelp
    rts
.endproc

.proc dashboard
    ; Clear only transient lines. The top instruments are overwritten below.
    ldx #58
erase:
    lda #CREAM|32
    sta HUD+64*24+2,x
    sta HUD+64*25+2,x
    sta HUD+64*26+2,x
    dex
    dex
    bpl erase
    lda #MINT|5
    sta HUD+64+2
    lda #GOLD|6
    sta HUD+128+2
    ldy #64+4
    lda health
    ldx #MINT
    cmp #32
    bcs hp
    ldx #RED
hp:
    jsr meter
    lda nitro
    ldx #GOLD
    ldy #128+4
    jsr meter
    lda #MINT|13
    ldy reload
    beq ready
    lda #DIM|4
ready:
    sta HUD+64+14
    lda #DIM|32
    sta HUD+128+14
    lda #CREAM|32
    sta HUD+64+48
    sta HUD+64+60
    lda #GOLD|'$'
    sta HUD+128+48
    lda #CREAM|32
    sta HUD+128+60
    decimal cash,5,25,2,CREAM
    ldx #0
    ldy #0
stars:
    lda #DIM|4
    cpy wanted
    bcs star
    lda #RED|3
star:
    sta HUD+64+50,x
    iny
    inx
    inx
    cpy #5
    bcc stars
    lda seconds
    bne timed
    stz HUD+64+24
    stz HUD+64+26
    stz HUD+64+28
    stz HUD+64+30
    stz HUD+64+32
    stz HUD+64+34
    stz HUD+64+36
    stz HUD+64+38
    bra bottom
timed:
    put 12,1,"TIME    ",RED
    decimal seconds,2,17,1,GOLD
bottom:
    jsr loadout
    lda doorMeter
    beq free
    put 1,24,"DOOR! DRIVE!",RED
    lda doorMeter
    asl
    clc
    adc #4
    ldx #RED
    ldy #64*24+32
    jsr meter
    jmp info
free:
    lda forcedExit
    beq normal
    put 1,24,"PULLED OUT! MOVE!",RED
    jmp info
normal:
    lda job
    beq ordinary
    ldx sceneCue
    beq ordinary
    ; Keep the boarding prompt beside a car, unless the player is
    ; already close enough to work on an object or collect evidence.
    lda walking
    beq say
    cpx #CUE_USE
    beq say
    cpx #CUE_FIX
    beq say
    cpx #CUE_GET
    beq say
    cpx #CUE_ANSWER
    beq say
    lda chosen
    cmp #CAR_END
    bcc ordinary
say:
    chooseText cues,keyCues
    ldx #GOLD
    ldy #64*24+2
    jsr print
    lda workMeter
    bne progress
    lda actorHP
    jeq info
    ; Runners have six hit points and getaway vans have twelve.
    asl
    asl
    asl
    ldx job
    cpx #JOB_CHASE
    beq :+
    asl
:
    ldx #RED
    bra gauge
progress:
    ldx #MINT
gauge:
    ldy #64*24+50
    jsr meter
    jmp mission
ordinary:
    lda walking
    jeq driving
    ldx chosen
    cpx #CAR_END
    jcs feedback
    jsr ownCar
    bcc steal
    controlTip 1,24,"X ENTER ","S ENTER ",CREAM
    bra name
steal:
    controlTip 1,24,"X STEAL ","S STEAL ",GOLD
name:
    ldx chosen
    lda carKind,x
    asl
    tax
    lda modelNames,x
    ldx #MINT
    jsr print
    jmp info
driving:
    lda nearShop
    beq feedback
    lda msgTime
    beq hold
    lda message
    cmp #MSG_PAINT
    beq feedback
hold:
    controlTip 1,24,"+ HOLD B FOR GARAGE","+ HOLD Z FOR GARAGE",GOLD
    bra info
feedback:
    lda msgTime
    beq district
    lda message
    asl
    tax
    lda messages,x
    ldy keyHints
    beq show
    cpx #MSG_RIDE*2
    bne :+
    lda #rideKeys
:
    cpx #MSG_ON_FOOT*2
    bne show
    lda #footKeys
show:
    ldx #GOLD
    ldy #64*24+2
    jsr print
    bra info
district:
    lda borough
    asl
    asl
    asl
    asl
    clc
    adc #districtNames
    ldx #CREAM
    ldy #64*24+2
    jsr print
info:
    lda walking
    beq speedo
    put 23,24," ON FOOT",SKY
    bra mission
speedo:
    lda speed
    lsr
    lsr
    sta t5
    decimal t5,3,23,24,CREAM
    put 26,24," KM/H",DIM
mission:
    lda job
    jeq sandbox
    lda hideGuide
    jne freeDrive
    jsr currentTask
    ldx #MINT
    ldy actorHP
    beq :+
    ldx #RED
:
    ldy #64*26+2
    jsr print
    lda job
    cmp #JOB_EVADE
    bne smashing
    lda flight
    lsr
    lsr
    sta t5
    decimal t5,2,28,26,GOLD
    put 30,26,"%",DIM
    rts
smashing:
    cmp #JOB_SMASH
    bne range
    put 24,26,"LEFT",DIM
    decimal stepCount,2,29,26,GOLD
    rts
sandbox:
    lda challenge
    jne challengeHUD
    lda pin
    beq explore
    put 1,26,"WAYPOINT",MINT
    bra range
explore:
    put 1,26,"FREE RIDE",MINT
    bra collection
freeDrive:
    put 1,26,"FREE DRIVE",MINT
collection:
    put 19,26,"TAPES",DIM
    decimal tapes,2,25,26,GOLD
    put 27,26,"/27",DIM
    rts
range:
    lda routeGoal
    beq done
    decimal navRange,4,26,26,GOLD
    put 30,26,"M",DIM
done:
    rts
.endproc

.proc loadout
    lda #CREAM|32
    sta HUD+128+20
    sta HUD+128+42
    lda #MINT|'R'
    ldy keyHints
    beq :+
    lda #MINT|'W'
:
    sta HUD+128+22
    lda #DIM|'>'
    sta HUD+128+24
    ldx weapon
    lda names,x
    ldy #128+26
    cpx #0
    beq pulse
    ldx fireWait
    bra ready
pulse:
    ldx reload
ready:
    beq bright
    ldx #DIM
    jmp print
bright:
    ldx #GOLD
    jmp print
names: .word wave,handgun,machine,rifle,rocket
wave:    .asciiz " PULSE  "
handgun: .asciiz " HANDGUN"
machine: .asciiz " SMG    "
rifle:   .asciiz " RIFLE  "
rocket:  .asciiz " ROCKET "
.endproc

messages:
    .word msg0,msg1,msg2,msg3,msg4,msg5,msg6,msg7,msg8,msg9,msg10
    .word msg11,msg12,msg13,msg14,msg15,msg16,msg17,msg18,msg19,msg20,msg21,msg22,msg23,msg24
    .word msg25,msg26
rideKeys: .asciiz "S EXIT   SHIFT MAP"
footKeys: .asciiz "HOLD S NEAR A CAR"
msg0: .asciiz " "
msg1: .asciiz "RACE TO SIX GATES"
msg2: .asciiz "HOTWIRED!"
msg3: .asciiz "BACK IN THE SEAT"
msg4: .asciiz "HOLD X NEAR A CAR"
msg5: .asciiz "WRECK  +$100"
msg6: .asciiz "PATROL DOWN  +$250"
msg7: .asciiz "LOST THE PATROLS"
msg8: .asciiz "GARAGE  FULL REPAIR"
msg9: .asciiz "MIXTAPE  +$500"
msg10: .asciiz "PULSE!"
msg11: .asciiz "SAVED  +$500"
msg12: .asciiz "GATE CLEARED"
msg13: .asciiz "RADIO  LOW TIDE FM"
msg14: .asciiz "RADIO  NIGHT SHIFT"
msg15: .asciiz "RADIO  OFF"
msg16: .asciiz "RAM CARS, BREAK PROPS"
msg17: .asciiz "WAYPOINT REACHED"
msg18: .asciiz "GET CLOSER TO A CAR"
msg19: .asciiz "FIVE STARS! RUN!"
msg20: .asciiz "X EXIT   SELECT MAP"
msg21: .asciiz "NEW PAINT  HEAT CLEAR"
msg22: .asciiz "PEDESTRIAN HIT"
msg23: .asciiz "PULLED OUT!"
msg24: .asciiz "OFFICER DOWN"
msg25: .asciiz "FOLLOW ARROW FOR WORK"
msg26: .asciiz "JOB DONE! NEW CALL"

; A dark dispatch card. Leave three sides of the city exposed.
panel:
    jsr hudClear
    ldy #64*2+2
    lda #CREAM|32
@row:
    ldx #30
@column:
    sta HUD,y
    iny
    iny
    dex
    bne @column
    iny
    iny
    iny
    iny
    cpy #64*26
    bcc @row
    ldx #58
@line:
    lda #MINT|9
    sta HUD+64*2+2,x
    lda #MINT|10
    sta HUD+64*25+2,x
    dex
    dex
    bpl @line
    rts

openBrief:
    lda #BRIEF
    sta state

.proc dispatchCard
    stz sceneTime
    jsr panel
    put 3,3,"LOW TIDE FM",MINT
    put 19,3,"CALL  0 /8",DIM
    lda chapter
    lsr
    clc
    adc #'1'
    ora #CREAM
    sta HUD+64*3+52
    ldx chapter
    lda faces,x
    ora #MINT
    ldy #64*5+6
faceRow:
    ldx #6
faceCol:
    sta HUD,y
    inc
    iny
    iny
    dex
    bne faceCol
    pha
    tya
    clc
    adc #52
    tay
    pla
    cpy #64*11
    bcc faceRow
    ldx chapter
    lda titles,x
    ldx #GOLD
    ldy #64*6+22
    jsr print
    put 11,9,"ON AIR",DIM
    ldx chapter
    lda callers,x
    ldx #MINT
    ldy #64*9+36
    jsr print
    ldx stage
    lda recaps,x
    bne call
    ldx chapter
    lda dialogs,x
call:
    sta strPtr
    lda #64*12+6
    sta target
lines:
    ldy target
    ldx #CREAM | $80
    lda strPtr
    jsr print
    lda target
    clc
    adc #64
    sta target
    inc strPtr
    lda (strPtr)
    and #255
    bne lines
    ldx stage
    lda recaps,x
    beq briefing
    put 3,16,"CURRENT JOB",DIM
    jsr currentTask
    ldx #MINT
    ldy #64*18+6
    jsr print
    jsr currentHint
    bra tip
briefing:
    ldx chapter
    chooseText tips,keyTips
tip:
    ldx #SKY
    ldy #64*20+6
    jsr print
    lda job
    cmp #JOB_CALL
    bne :+
    controlTip 3,23,"START ACCEPT    B NOT NOW","ENTER ACCEPT    Z NOT NOW",MINT
    rts
:
    controlTip 3,23,"START DRIVE    SELECT MAP","ENTER DRIVE     SHIFT MAP",MINT
    rts
.endproc

.proc openEnding
    ; The last call is printed over a separate Mode 3 harbor scene.
    lda #ENDING
    sta state
    stz tap
    stz sceneTime
    jsr pictureLoad
    jsr hudClear
    put 1,24,"$",$0400
    decimal cash,5,2,24,$0000
    put 8,24,"TAPES",$0400
    decimal tapes,2,14,24,$0000
    put 16,24,"/27",$0000
    put 21,24,"BUSTS",$0400
    decimal busts,3,27,24,$0000
    controlTip 7,26,"START   FREE RIDE","ENTER   FREE RIDE",$0400
    rts
.endproc

.proc openPause
    lda #PAUSE
    sta state
    stz menu
    jsr panel
    put 3,3,"PAUSED",MINT
    lda freeRide
    beq story
    ldx challenge
    beq explore
    lda challengeNames-2,x
    ldx #GOLD
    ldy #64*3+26
    jsr print
    lda job
    bne task
    jsr readBest
    put 3,6,"PERSONAL BEST",DIM
    decimal best,3,20,6,GOLD
    put 3,8,"END JOB TO LEAVE THE RUN",SKY
    jmp stats
explore:
    put 13,3,"FREE RIDE",GOLD
    put 3,6,"EXPLORE HOTWIRE BAY",CREAM
    put 3,8,"TRY A JOB FOR A CASH BONUS",SKY
    bra stats
story:
    ldx chapter
    lda titles,x
    ldy #64*3+22
    ldx #GOLD
    jsr print
task:
    jsr currentTask
    ldy #64*6+6
    ldx #CREAM
    jsr print
    jsr currentHint
    ldy #64*8+6
    ldx #SKY
    jsr print
stats:
    put 3,11,"TAPES   /27    WRECKS",DIM
    decimal tapes,2,9,11,GOLD
    decimal smashes,4,25,11,GOLD
    controlTip 3,13,"A BOOST   B BRAKE / AIM","X BOOST   Z BRAKE / AIM",CREAM|$80
    controlTip 3,14,"X EXIT / TAKE CAR  L RADIO","S EXIT / TAKE CAR  Q RADIO",CREAM|$80
    controlTip 3,15,"Y FIRE    R CHANGE WEAPON","A FIRE    W CHANGE WEAPON",GOLD|$80
    put 6,18,"RESUME",CREAM
    put 6,20,"CITY MAP",CREAM
    lda freeRide
    beq again
    lda challenge
    beq jobs
    put 6,22,"END JOB",CREAM
    bra leave
jobs:
    put 6,22,"SIDE JOBS",CREAM
    bra leave
again:
    lda job
    cmp #JOB_CALL
    bne :+
    put 6,22,"LAST CHECKPOINT",CREAM
    bra leave
:
    put 6,22,"RETRY",CREAM
leave:
    put 6,24,"TITLE SCREEN",CREAM
    jmp pauseCursor
.endproc

pauseCursor:
    lda #CREAM | 32
    sta HUD+64*18+6
    sta HUD+64*20+6
    sta HUD+64*22+6
    sta HUD+64*24+6
    lda menu
    xba
    lsr
    tax
    lda #MINT | '>'
    sta HUD+64*18+6,x
    rts

.proc pauseTick
    lda tap
    bit #B_BUTTON
    jne resumePlay
    bit #SELECT
    jne mapOpen
    bit #UP|LEFT
    beq down
    dec menu
    bra wrap
down:
    bit #DOWN|RIGHT
    beq action
    inc menu
wrap:
    lda #FX_CLICK
    sta sound
    lda menu
    and #3
    sta menu
    jmp pauseCursor
action:
    bit #A_BUTTON|START
    beq done
    lda menu
    jeq resumePlay
    dec
    jeq mapOpen
    dec
    jne titleLoad
    lda freeRide
    jeq retry
    lda challenge
    jne leaveChallenge
    jmp jobsOpen
done:
    rts
.endproc

.proc gameOver
    lda #WRECK
    sta state
    stz sceneTime
    jsr panel
    put 3,4,"LOW TIDE FM",DIM
    lda failCause
    cmp #3
    bne :+
    put 3,8,"TARGET ESCAPED",RED
    put 3,10,"THEY SLIPPED PAST US.",CREAM
    bra fail
:
    cmp #2
    beq late
    lda wanted
    beq broken
    put 3,8,"BUSTED",RED
    put 3,10,"KIT PAID YOUR BAIL.",CREAM
    bra fail
broken:
    put 3,8,"WRECKED",RED
    put 3,10,"THE CREW TOWED YOU OUT.",CREAM
    bra fail
late:
    put 3,8,"OUT OF TIME",RED
    put 3,10,"THE LINE WENT DEAD.",CREAM
fail:
    put 3,14,"CASH",DIM
    decimal cash,5,9,14,GOLD
    put 17,14,"TAPES",DIM
    decimal tapes,2,23,14,GOLD
    controlTip 3,20,"START  TRY AGAIN","ENTER  TRY AGAIN",MINT
    controlTip 3,22,"SELECT TITLE SCREEN","SHIFT  TITLE SCREEN",DIM
    rts
.endproc

resumePlay:
    lda #PLAY
    sta state
    stz tap
    stz menu
    stz sceneTime
    stz dirtyRow
    stz dirtyCol
    jsr hudClear
    jmp render

retry:
    jsr resetDrive
    jmp render

.proc modal
    cmp #WORKSHOP
    jeq workshopTick
    cmp #JOBS
    jeq jobsTick
    cmp #RESULT
    jeq resultsTick
    cmp #ATLAS
    jeq mapTick
    cmp #PAUSE
    jeq pauseTick
    cmp #WRECK
    beq lost
    cmp #ENDING
    beq won
    lda job
    cmp #JOB_CALL
    bne active
    lda tap
    bit #B_BUTTON
    beq :+
    stz sceneResult
    jmp resumePlay
:
    bit #START|A_BUTTON
    jne takeCall
    rts
active:
    lda tap
    bit #SELECT
    jne mapOpen
    bit #CONFIRM
    jne resumePlay
    rts
lost:
    lda tap
    bit #SELECT
    jne titleLoad
    bit #CONFIRM
    jne retry
    rts
won:
    lda tap
    bit #CONFIRM
    beq wait
    inc freeRide
    jsr clearScene
    stz seconds
    stz job
    stz goal
    stz heat
    stz wanted
    stz speed
    stz shake
    stz boosting
    stz pulse
    stz reload
    stz debrisTime
    stz msgTime
    lda #100
    sta health
    sta nitro
    jsr seedTraffic
    jsr loadWorld
    jmp resumePlay
wait:
    rts
.endproc
