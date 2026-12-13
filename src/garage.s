; Driving over a service point still repairs for free. Holding the brake
; when stopped opens a workshop without consuming the brake's initial tap.
.segment "RODATA"
modelNames: .word coupeName,cabName,vanName,copName,wagonName
coupeName: .asciiz "COUPE    "
cabName:   .asciiz "TAXI     "
vanName:   .asciiz "PANEL VAN"
copName:   .asciiz "PATROL   "
wagonName: .asciiz "WAGON    "
prices: .word 1500,750,1250,2500,500
paintNames: .word redName,yellowName,mintName,violetName,whiteName
redName:    .asciiz "RED    "
yellowName: .asciiz "GOLD   "
mintName:   .asciiz "TEAL   "
violetName: .asciiz "VIOLET "
whiteName:  .asciiz "SILVER "
inks: .word RED,GOLD,MINT,PINK,CREAM

.segment "CODE"
.a16
.proc checkWorkshop
    lda nearShop
    beq clear
    lda pad
    bit #B_BUTTON
    beq clear
    lda speed
    cmp #$40
    bcs clear
    lda brakeTime
    cmp #24
    bcs done
    inc brakeTime
    lda brakeTime
    cmp #24
    beq enter
done:
    rts
clear:
    stz brakeTime
    rts
enter:
    lda #WORKSHOP
    sta state
    lda vehicle
    asl
    sta model
    lda paint
    inc
    cmp #5
    bcc :+
    lda #0
:
    asl
    sta swatch
    jsr panel
    put 3,3,"BAY GARAGE",MINT
    put 21,3,"$",GOLD
    decimal cash,5,22,3,CREAM
    put 3,11,"LEFT / RIGHT",DIM
    put 19,11,"CAR",CREAM
    put 3,13,"UP / DOWN",DIM
    put 3,17,"COST",DIM
    put 21,17,"$",GOLD
    controlTip 3,23,"A BUY            B BACK","X BUY            Z BACK",MINT
    jmp workshopDraw
.endproc

.proc workshopDraw
    ldy swatch
    lda paintNames,y
    ldx inks,y
    ldy #64*13+38
    jsr print
    ldx model
    lda modelNames,x
    ldy #64*6+30
    ldx #CREAM
    jsr print
    ldx model
    lda topSpeeds,x
    lsr
    lsr
    sta t5
    decimal t5,3,15,8,GOLD
    put 19,8,"KM/H",DIM
    ldx model
    lda profiles,x
    ldx swatch
    ora inks,x
    ldy #64*5+6
row:
    ldx #7
col:
    sta HUD,y
    inc
    iny
    iny
    dex
    bne col
    pha
    tya
    clc
    adc #50
    tay
    pla
    cpy #64*9
    bcc row
    ldx model
    lda vehicle
    asl
    cmp model
    beq repaint
    lda prices,x
    sta price
    put 9,17,"TRADE IN",CREAM
    bra bill
repaint:
    lda #250
    sta price
    put 9,17,"RESPRAY ",CREAM
bill:
    decimal price,4,22,17,GOLD
    lda cash
    cmp price
    bcs canBuy
    put 3,20,"NEED MORE CASH          ",RED
    rts
canBuy:
    put 3,20,"NEW LOOK. LOSE THE HEAT.",SKY|$80
    rts
.endproc

.proc workshopTick
    lda tap
    bit #B_BUTTON|START
    jne resumePlay
    bit #LEFT
    bne prev
    bit #RIGHT
    bne next
    bit #UP
    bne lighter
    bit #DOWN
    bne darker
    bit #A_BUTTON
    bne buy
    rts
prev:
    ldx #0
    bra back
lighter:
    ldx #2
back:
    lda model,x
    bne :+
    lda #10
:
    dec
    dec
    bra change
next:
    ldx #0
    bra ahead
darker:
    ldx #2
ahead:
    lda model,x
    inc
    inc
    cmp #10
    bcc change
    lda #0
change:
    sta model,x
    lda #FX_CLICK
    sta sound
    jmp workshopDraw
buy:
    lda cash
    sec
    sbc price
    bcs paid
    lda #FX_HURT
    sta sound
    rts
paid:
    sta cash
    lda model
    lsr
    sta vehicle
    lda swatch
    lsr
    sta paint
    stz heat
    stz cool
    stz wanted
    lda #100
    sta health
    sta nitro
    lda #FX_COIN
    sta sound
    lda #MSG_PAINT
    jsr notify
    jmp resumePlay
.endproc
