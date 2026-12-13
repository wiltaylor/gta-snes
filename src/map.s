; Static five-pixel street grid with live route, position and destination
; sprites. Both simulation and mission clocks stop while the map is up.
.a16
.proc mapOpen
    lda #ATLAS
    sta state
    stz chartRepeat
    lda nearNode
    sta hover
    lda goal
    bne ready
    lda pin
    beq ready
    sta hover
ready:
    sta routeGoal
    jsr blank
    .a8
    ; At most 31 dots fit across a row. One tile per dot keeps even a
    ; long east-west route inside the SNES scanline budget.
    lda #$03
    sta $2101
    lda #$40
    sta $2107
    stz $2121
    dma CITY_PAL, 256, $2200
    vram CHART_CHR, $0000, CHART_CHR_SIZE
    vram CHART_MAP, $4000, CHART_MAP_SIZE
    vram MAPDOTS_CHR, $6000, MAPDOTS_CHR_SIZE
    lda #$15
    sta $212c
    a16
    jsr hudClear
    put 1,1,"HOTWIRE BAY",MINT
    put 22,4,"KEY",DIM
    put 22,6,"YOU",MINT
    lda job
    cmp #JOB_CALL
    bne :+
    put 22,8,"PHONE",GOLD
    bra key
:
    put 22,8,"TARGET",GOLD
key:
    put 22,10,"+ REPAIR",CREAM
    put 22,12,"- BRIDGE",GOLD
    controlTip 22,22,"B BACK","Z BACK",DIM
    lda job
    bne task
    ldx challenge
    jeq sandbox
    lda challengeNames-2,x
    ldx #MINT
    ldy #64*25+2
    jsr print
    put 22,16,"SIDE JOB",DIM
    jmp mapDraw
task:
    cmp #JOB_CALL
    bne standard
    controlTip 22,15,"A TOGGLE","X TOGGLE",MINT
    put 22,16,"ARROW",MINT
    jsr arrowLabel
    bra label
standard:
    put 22,16,"FOLLOW",DIM
    put 22,17,"THE",DIM
    put 22,18,"ROUTE",DIM
label:
    jsr currentTask
    ldx #MINT
    ldy #64*25+2
    jsr print
    jmp mapDraw
sandbox:
    controlTip 22,15,"D-PAD","ARROWS",DIM
    put 22,16,"MOVE",DIM
    controlTip 22,18,"A PIN","X PIN",MINT
    controlTip 22,20,"X CLEAR","S CLEAR",GOLD
    put 1,25,"PIN ANY CONNECTED CROSSING",MINT
    jmp mapDraw
.endproc

.proc arrowLabel
    lda hideGuide
    beq show
    put 22,18,"OFF",DIM
    rts
show:
    put 22,18,"ON ",GOLD
    rts
.endproc

.proc mapTick
    lda tap
    bit #B_BUTTON|START|SELECT
    jne leave
    lda job
    cmp #JOB_CALL
    bne regular
    lda tap
    bit #A_BUTTON
    jeq mapDraw
    lda hideGuide
    eor #1
    sta hideGuide
    lda message
    cmp #MSG_PHONE
    bne :+
    stz msgTime
:
    lda #FX_CLICK
    sta sound
    jsr arrowLabel
    jmp mapDraw
regular:
    lda challenge
    jne mapDraw
    lda freeRide
    jeq mapDraw
    lda tap
    bit #X_BUTTON
    beq place
    stz pin
    bra leave
place:
    bit #A_BUTTON
    beq move
    lda hover
    sta pin
    bra leave
move:
    lda pad
    and #$0f00
    bne held
    stz chartRepeat
    jmp mapDraw
held:
    lda chartRepeat
    beq again
    dec chartRepeat
    jmp mapDraw
again:
    lda #6
    sta chartRepeat
    lda pad
    ldy #0
    bit #UP
    bne scan
    ldy #2
    bit #RIGHT
    bne scan
    ldy #4
    bit #DOWN
    bne scan
    ldy #6
scan:
    lda hover
next:
    clc
    adc nodeStep,y
    cmp #1024
    bcs stop
    tax
    and #31
    beq stop
    lda f:GRAPH_BIN,x
    and #15
    bne found
    txa
    bra next
found:
    stx hover
    stx routeGoal
    lda #FX_CLICK
    sta sound
stop:
    jmp mapDraw
leave:
    jsr loadWorld
    jmp resumePlay
.endproc

; Map coordinate transform for a node ID in A. One map pixel spans 51.2
; street pixels. The map origin is (8,32).
mapPoint:
    pha
    and #31
    sta t2
    asl
    asl
    clc
    adc t2
    adc #9
    sta sx
    pla
    lsr
    lsr
    lsr
    lsr
    lsr
    sta t2
    asl
    asl
    clc
    adc t2
    adc #33
    sta sy
    rts

.proc mapDraw
    jsr clearObjects
    ldx hover
    lda f:DISTRICT_BIN,x
    and #255
    asl
    asl
    asl
    asl
    clc
    adc #districtNames
    ldx #CREAM
    ldy #64+32
    jsr print
    lda nearNode
    jsr mapPoint
    ; Account for the player's offset within the nearest block.
    lda px
    jsr subBlock
    clc
    adc sx
    sta sx
    lda py
    jsr subBlock
    clc
    adc sy
    sta sy
    lda #0 | COLOR {7}
    jsr mapDot
    lda routeGoal
    beq done
    jsr mapPoint
    lda frame
    and #16
    beq flash
    lda #1 | COLOR {7}
    bra targetDot
flash:
    lda #2 | COLOR {7}
targetDot:
    jsr mapDot
    stz routeDots
    lda nearNode
    sta routeFrom
path:
    lda routeFrom
    cmp routeGoal
    beq done
    ldy routeGoal
    jsr route
    cmp #4
    bcs done
    asl
    tay
    lda routeFrom
    clc
    adc nodeStep,y
    sta routeFrom
    cmp routeGoal
    beq done
    jsr mapPoint
    lda #3 | COLOR {7}
    jsr mapDot
    inc routeDots
    lda routeDots
    cmp #60
    bcc path
done:
    rts
subBlock:
    clc
    adc #128
    and #255
    lsr
    lsr
    lsr
    lsr
    lsr
    asl
    tax
    lda delta,x
    rts
delta: .word $fffe,$ffff,$ffff,0,0,1,1,2
.endproc


mapDot:
    sta objAttr
    lda #4
    sta objRadius
    ldy smallNext
    jmp drawObject
