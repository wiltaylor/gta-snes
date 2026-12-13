; Active streets are populated just beyond the screen. Civilian cars turn
; at junctions; police look up a route, then close the final gap directly.
.a16
seedTraffic:
    jsr clearCombat
    ldx #CAR_END-2
@reset:
    stz carMode,x
    stz carTimer,x
    stz carStun,x
    stz carPushX,x
    stz carPushY,x
    dex
    dex
    bpl @reset
    inc staging
    ldx #0
@populate:
    stx carIndex
    jsr spawnCar
    inx
    inx
    cpx #CIV_END
    bcc @populate
    stz staging
    rts

carDistance:
    lda carX,x
    ldy carY,x
    jmp distance

; Pick an available exit from nearNode. During scene load, fill a few
; positions that are already visible. During play only spawn off-camera.
.proc spawnCar
    phx
    ldx nearNode
    lda f:GRAPH_BIN,x
    and #15
    sta roadMask
    plx
    lda roadMask
    jeq cancel
    jsr rand
    xba
    and #6
    tay
    ; Patrols give chase from behind. At four stars additional units can
    ; attempt an intercept instead of following the player's heading.
    cpx #CIV_END
    bcc choose
    cpx #CIV_END+6
    bcs choose
    lda speed
    cmp #$0100
    bcc choose
    lda heading
    inc
    inc
    lsr
    and #6
    eor #4
    tay
choose:
    jsr chooseRoad
    tya
    lsr
    eor #2
    sta carDir,x
    lda nearNode
    sta carGoal,x
    clc
    adc nodeStep,y
    jsr unpackNode
    ; Start partway down the incoming link. Keep traffic in its lane.
    jsr rand
    and #127
    clc
    adc #8
    sta t0
    lda staging
    beq moving
    txa
    lsr
    and #3
    asl
    tay
    lda directions,y
    and roadMask
    beq moving
    tya
    lsr
    eor #2
    sta carDir,x
    lda nearNode
    clc
    adc nodeStep,y
    jsr unpackNode
    ldy carIndex
    lda offsets,y
    sta t0
moving:
    lda carDir,x
    asl
    tay
    lda nodeX
    clc
    adc laneX,y
    sta carX,x
    lda nodeY
    clc
    adc laneY,y
    sta carY,x
    cpy #0
    bne south
    lda carY,x
    sec
    sbc t0
    sta carY,x
    bra check
south:
    cpy #4
    bne east
    lda carY,x
    clc
    adc t0
    sta carY,x
    bra check
east:
    cpy #2
    bne west
    lda carX,x
    clc
    adc t0
    sta carX,x
    bra check
west:
    lda carX,x
    sec
    sbc t0
    sta carX,x
check:
    jsr carDistance
    lda staging
    beq offscreen
    lda distX
    clc
    adc distY
    cmp #44
    bcc cancel
    bra active
offscreen:
    lda distX
    cmp #156
    bcs active
    lda distY
    cmp #144
    bcc cancel
active:
    ; Do not spawn on an occupied car or an existing wreck.
    ldy #0
avoid:
    lda carMode,y
    beq next
    lda carX,y
    sec
    sbc carX,x
    clc
    adc #24
    cmp #48
    bcs next
    lda carY,y
    sec
    sbc carY,x
    clc
    adc #32
    cmp #64
    bcc cancel
next:
    iny
    iny
    cpy #CAR_END
    bcc avoid
    bra finish
cancel:
    rts
finish:
    stz carDamage,x
    stz carFrac,x
    stz carTimer,x
    stz carStun,x
    stz carPushX,x
    stz carPushY,x
    lda #LANE
    sta carMode,x
    cpx #CIV_END
    bcs patrol
    jsr rand
    and #14
    tay
    lda models,y
    sta carKind,x
    lda colors,y
    sta carColor,x
    lda rates,y
    sta carSpeed,x
    rts
patrol:
    lda #3
    sta carKind,x
    lda #4
    sta carColor,x
    rts
offsets: .word 177,168,95,151,62,70,196
models:  .word 1,0,2,4,1,2,0,4
colors:  .word 1,2,4,3,1,2,3,4
rates:   .word 288,320,208,216,280,192,336,264
.endproc

chooseRoad:
    ; Y is direction*2. Caller supplies a nonempty mask.
    lda directions,y
    and roadMask
    bne @found
    iny
    iny
    tya
    and #6
    tay
    bra chooseRoad
@found:
    rts

.proc traffic
    stz policeNear
    ldx #0
loop:
    stx carIndex
    stz isCop
    cpx #CIV_END
    bcc tick
    cpx #COP_END
    bcs tick
    inc isCop
    lda officerHP,x
    bne tick
    lda carMode,x
    cmp #BURN
    bcs tick
    txa
    sec
    sbc #CIV_END
    lsr
    cmp wanted
    bcc tick
    stz carMode,x
    stz carTimer,x
    jmp next
tick:
    lda carMode,x
    bne existing
    cpx #COP_END
    jcs next
    cpx #CIV_END
    bcc vacantSlot
    lda officerHP,x
    jne next
vacantSlot:
    lda carTimer,x
    beq spawn
    dec carTimer,x
    jmp next
spawn:
    txa
    lsr
    eor frame
    and #15
    jne next
    jsr spawnCar
    jmp next
existing:
    cmp #BURN
    beq burning
    cmp #WRECKED
    bne live
    dec carTimer,x
    jne next
    bra remove
burning:
    dec carTimer,x
    jne next
    lda #WRECKED
    sta carMode,x
    lda #140
    sta carTimer,x
    jmp next
live:
    jsr carDistance
    lda carMode,x
    cmp #VACANT
    bne parked
    ; Keep the cruiser where its driver stopped. An officer on foot and
    ; an empty car can coexist even after the player takes the cruiser.
    lda officerHP,x
    bne coast
    lda carTimer,x
    beq remove
    dec carTimer,x
    bra coast
parked:
    cmp #PARKED
    bne active
coast:
    lda carStun,x
    beq contact
    jsr coastCar
    bra moved
active:
    lda distX
    cmp #388
    bcs remove
    lda distY
    cmp #366
    bcs remove
    cmp #80
    bcs far
    lda distX
    cmp #80
    bcs far
    lda isCop
    beq far
    inc policeNear
    jsr deployOfficer
    bcs contact
far:
    jsr trafficStep
moved:
    jsr carDistance
contact:
    jsr carContact
    bra next
remove:
    lda #65
    sta carTimer,x
    stz carMode,x
next:
    inx
    inx
    cpx #CAR_END
    jcc loop
    rts
.endproc

.proc trafficStep
    lda carStun,x
    beq moving
    jmp coastCar
moving:
    ; A civilian yields to a driver approaching a door on foot. Check the
    ; previous frame's target so an adjacent car stays in reach.
    lda isCop
    bne pursuitSpeed
    lda walking
    beq pace
    cpx chosen
    bne pace
    rts
pursuitSpeed:
    lda wanted
    asl
    asl
    asl
    asl
    asl
    clc
    adc #348
    sta carSpeed,x
    ; Cruisers can close the gap on a straight road. They slow down near
    ; the target to line up a hit. A burst of boost outruns every patrol.
    lda speed
    cmp #$0190
    bcc pursuit
    lda distX
    cmp gap-CIV_END,x
    bcs catchUp
    lda distY
    cmp gap-CIV_END,x
    bcs catchUp
    lda wanted
    cmp #4
    bcc pursuit
    cpx #CIV_END+4
    bcs pursuit
    lda #666
    sta carSpeed,x
    bra pursuit
catchUp:
    lda carSpeed,x
    clc
    adc #264
    sta carSpeed,x
pursuit:
    lda distX
    cmp #145
    bcs pace
    lda distY
    cmp #145
    bcs pace
    ; In line of sight a patrol can leave its lane. Otherwise it must
    ; reach the next junction before turning toward the player.
    lda distX
    cmp #48
    bcc direct
    lda distY
    cmp #48
    bcc direct
    lda nearNode
    cmp carGoal,x
    bne pace
direct:
    lda #HUNT
    sta carMode,x
pace:
    lda carSpeed,x
    clc
    adc carFrac,x
    sta carStep
    and #255
    sta carFrac,x
    lda carStep
    xba
    and #255
    sta carStep
    beq done
    lda carMode,x
    cmp #HUNT
    beq chase
    lda carGoal,x
    jsr unpackNode
    lda carDir,x
    asl
    tay
    lda nodeX
    clc
    adc laneX,y
    sta nodeX
    lda nodeY
    clc
    adc laneY,y
    sta nodeY
    jsr towardGoal
    lda carX,x
    cmp nodeX
    bne done
    lda carY,x
    cmp nodeY
    bne done
    jmp nextJunction
done:
    rts
chase:
    lda distX
    cmp #176
    jcs resume
    lda distY
    cmp #176
    jcs resume
    lda px
    sta nodeX
    lda py
    sta nodeY
    ; The trailing units fan out while closing, then converge at contact.
    cpx #CIV_END+2
    bcc bearing
    lda speed
    cmp #$0180
    bcc bearing
    lda distY
    cmp #42
    bcc alongside
    lda px
    jsr flank
    sta nodeX
    bra bearing
alongside:
    lda distX
    cmp #42
    bcc bearing
    lda py
    jsr flank
    sta nodeY
bearing:
    lda distX
    cmp distY
    bcc vertical
    lda dx
    bmi right
    lda #3
    bra turn
right:
    lda #1
    bra turn
vertical:
    lda dy
    bmi down
    lda #0
    bra turn
down:
    lda #2
turn:
    sta carDir,x
    ; Only slow a turning car. Once a patrol is lined up in a flank
    ; position its lateral offset from the player no longer costs speed.
    lda nodeX
    sec
    sbc carX,x
    absolute
    cmp #8
    bcc approach
    lda nodeY
    sec
    sbc carY,x
    absolute
    cmp #8
    bcc approach
    lda frame
    and #1
    beq approach
    lda carStep
    cmp #2
    bcc approach
    dec carStep
approach:
    jmp towardGoal
resume:
    ; A player can lose a pursuing car by changing streets quickly.
    lda #94
    sta carTimer,x
    stz carMode,x
    rts
flank:
    ; Fan out towards the middle of the street, whichever lane the
    ; player uses. The rear units also keep another car length back.
    bit #128
    bne positive
    sec
    sbc formation-CIV_END,x
    rts
positive:
    clc
    adc formation-CIV_END,x
    rts
formation: .word 0,18,34,17,0
gap:       .word 48,52,54,80,74
.endproc

; Queue behind traffic and parked cars. Only cancel movement that brings
; bumpers closer, so turns and vehicles moving apart remain possible.
.proc trafficGap
    lda distX
    cmp #184
    jcs done
    lda distY
    cmp #168
    jcs done
    stx t6
    lda carDir,x
    and #1
    asl
    tax
    lda width,x
    sta t2
    lda height,x
    sta t3
    ldx t6
    ldy #0
compare:
    cpy t6
    jeq next
    lda carMode,y
    beq next
    cmp #BURN
    beq next
    lda carX,x
    sec
    sbc carX,y
    absolute
    cmp #28
    bcs next
    sta t0
    lda carY,x
    sec
    sbc carY,y
    absolute
    cmp #28
    bcs next
    sta t1
    lda carDir,x
    eor carDir,y
    and #1
    bne crossing
    lda t0
    cmp t2
    bcs next
    lda t1
    cmp t3
    bcs next
    bra avoid
crossing:
    lda t0
    cmp #22
    bcs next
    lda t1
    cmp #22
    bcs next
avoid:
    lda t4
    sec
    sbc carX,y
    absolute
    cmp t0
    bcc vertical
    lda t4
    sta carX,x
vertical:
    lda t5
    sec
    sbc carY,y
    absolute
    cmp t1
    bcc next
    lda t5
    sta carY,x
next:
    iny
    iny
    cpy #CAR_END
    jcc compare
done:
    rts
width:  .word 16,28
height: .word 28,16
.endproc

; Move at most carStep pixels, clamping each axis, and respect shoreline
; and structure collision whenever a car has left the road grid.
.macro moveTraffic coord, other, goal, horizontal
    .local reached,behind,check,done
    lda goal
    sec
    sbc coord,x
    beq done
    bmi behind
    cmp carStep
    bcc reached
    lda coord,x
    clc
    adc carStep
    bra check
behind:
    eor #$ffff
    inc
    cmp carStep
    bcc reached
    lda coord,x
    sec
    sbc carStep
    bra check
reached:
    lda goal
check:
    ldy carMode,x
    cpy #HUNT
    bne :+
    sta t0
    .if horizontal
        ldy other,x
    .else
        tay
        lda other,x
    .endif
    jsr solid
    bne done
    lda t0
:
    sta coord,x
done:
.endmacro

towardGoal:
    lda carX,x
    sta t4
    lda carY,x
    sta t5
    moveTraffic carX,carY,nodeX,1
    moveTraffic carY,carX,nodeY,0
    jmp trafficGap

.proc nextJunction
    lda isCop
    beq civilian
    lda carGoal,x
    ldy nearNode
    jsr route
    cmp #4
    bcc depart
    lda #HUNT
    sta carMode,x
    rts
civilian:
    phx
    lda carGoal,x
    tax
    lda f:GRAPH_BIN,x
    and #15
    sta roadMask
    plx
    lda carDir,x
    asl
    tay
    eor #4
    phy
    tay
    lda directions,y
    eor #15
    and roadMask
    sta roadMask
    ply
    lda roadMask
    bne choose
    lda carDir,x
    eor #2
    bra depart
choose:
    jsr rand
    bit #$0800
    beq turn
    and #6
    tay
turn:
    jsr chooseRoad
    tya
    lsr
depart:
    sta carDir,x
    asl
    tay
    lda carGoal,x
    clc
    adc nodeStep,y
    sta carGoal,x
    rts
.endproc

.include "collisions.s"

.proc drawTraffic
    ldx #0
loop:
    lda carMode,x
    jeq next
    lda carX,x
    sec
    sbc camX
    sta sx
    lda carY,x
    sec
    sbc camY
    sta sy
    lda carMode,x
    cmp #WRECKED
    beq wreck
    cmp #BURN
    beq burn
    lda carDir,x
    asl
    tay
    lda flip,y
    sta t0
    lda carKind,x
    asl
    asl
    sta t1
    tya
    and #2
    ora t1
    tay
    lda carColor,x
    xba
    asl
    ora t0
    ora modelTiles,y
    jsr large
    lda carDamage,x
    cmp #6
    bcc next
    lda sy
    sec
    sbc #12
    sta sy
    lda dayClock
    lsr
    lsr
    and #6
    ora #SMALL {24} | COLOR {5}
    jsr small
    bra next
wreck:
    lda #(LARGE {11}) | (COLOR {5})
    jsr large
    bra next
burn:
    lda carTimer,x
    lsr
    lsr
    lsr
    asl
    tay
    lda blasts,y
    jsr large
next:
    inx
    inx
    cpx #CAR_END
    jcc loop
    rts
flip: .word $3000,$3000,$b000,$7000
modelTiles:
    .repeat 10,I
        .word LARGE {I+1}
    .endrepeat
blasts: .word (LARGE {15})|(COLOR {5}), (LARGE {14})|(COLOR {5}), (LARGE {13})|(COLOR {5}), (LARGE {12})|(COLOR {5})
.endproc
