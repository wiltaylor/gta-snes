; The SPC700 runs a small mailbox driver. Instrument and sound effect
; samples reside in audio RAM, and the sequencer sends only changed DSP
; registers. The score is three 256-row tracker patterns in ROM.
.segment "BSS"
; These persist across trips to the title screen.
apuToken:    .res 2
songID:      .res 2
songClock:   .res 2
songRow:     .res 2
keysOn:      .res 2
holdMask:    .res 2
lastMask:    .res 2
revPitch:    .res 2
sirenPitch:  .res 2

.segment "CODE"
.a8
.proc soundInit
    ; SPC IPL upload. AUDIO_BIN holds code followed by its directory and BRR.
    a16
hello:
    lda $2140
    cmp #$bbaa
    bne hello
    lda #$0200
    sta $2142
    a8
    lda #1
    sta $2141
    lda #$cc
    sta $2140
ack:
    cmp $2140
    bne ack
    ldx #0
copy:
    lda f:AUDIO_BIN,x
    sta $2141
    txa
    sta $2140
wait:
    cmp $2140
    bne wait
    inx
    cpx #AUDIO_BIN_SIZE
    bcc copy
    ldx #$0200
    stx $2142
    stz $2141
    lda #2
    sta $2140
    sta apuToken
    lda #$55
start:
    cmp $2140
    bne start
    a16
    ldx #0
configure:
    lda f:DSP_BIN,x
    jsr dspWrite
    inx
    inx
    cpx #DSP_BIN_SIZE
    bcc configure
    a8
    rts
.endproc

; A = value:register. The SPC acknowledges only after writing the value.
.a16
dspWrite:
    sta $2141
    a8
    inc apuToken
    lda apuToken
    sta $2140
@wait:
    cmp $2140
    bne @wait
    a16
    rts

.macro pitchReg word, reg
    lda word
    xba
    and #$ff00
    ora #reg
    jsr dspWrite
    lda word
    and #$ff00
    ora #(reg+1)
    jsr dspWrite
.endmacro

.proc soundFrame
    stz keysOn
    stz holdMask
    lda state
    beq title
    lda radio
    bra music
title:
    lda #3
music:
    cmp songID
    beq same
    sta songID
    stz songClock
    stz songRow
    lda #$1f5c
    jsr dspWrite
    lda #$005c
    jsr dspWrite
same:
    lda songID
    beq sounds
    lda songClock
    beq update
    dec songClock
    bra sounds
update:
    jsr musicRow
sounds:
    lda sound
    beq ambient
    clc
    adc #7
    xba
    ora #$74
    jsr dspWrite
    lda keysOn
    ora #$80
    sta keysOn
    stz sound
ambient:
    lda state
    cmp #PLAY
    jne gates
    lda walking
    bne patrol
    lda speed
    cmp #$0020
    bcc patrol
    asl
    asl
    clc
    adc #1200
    cmp revPitch
    beq motor
    sta revPitch
    pitchReg revPitch,$52
motor:
    lda #$20
    sta holdMask
patrol:
    lda wanted
    beq gates
    lda frame
    and #63
    bit #32
    beq up
    eor #63
up:
    .repeat 6
        asl
    .endrepeat
    clc
    adc #4160
    sta sirenPitch
    pitchReg sirenPitch,$62
    lda holdMask
    ora #$40
    sta holdMask
gates:
    lda lastMask
    cmp holdMask
    beq fire
    eor #$60
    and holdMask
    ora keysOn
    sta keysOn
    lda holdMask
    sta lastMask
    eor #$60
    xba
    ora #$5c
    jsr dspWrite
fire:
    lda keysOn
    beq done
    xba
    ora #$4c
    jsr dspWrite
done:
    rts
.endproc

.proc musicRow
    ldx songID
    cpx #2
    beq fast
    lda #7
    bra rate
fast:
    lda #6
rate:
    sta songClock
    lda songID
    dec
    xba
    asl
    asl
    asl
    ora songRow
    tax
    lda f:SONGS_BIN,x
    and #255
    sta keysOn
    bit #1
    beq bass
    lda f:SONGS_BIN,x
    and #$ff00
    ora #$04
    jsr dspWrite
bass:
    lda keysOn
    bit #4
    beq keys
    lda f:SONGS_BIN+2,x
    sta t0
    pitchReg t0,$22
keys:
    lda keysOn
    bit #8
    beq lead
    lda f:SONGS_BIN+4,x
    sta t0
    pitchReg t0,$32
lead:
    lda keysOn
    bit #16
    beq advance
    lda f:SONGS_BIN+6,x
    sta t0
    pitchReg t0,$42
advance:
    lda songRow
    clc
    adc #8
    and #$07ff
    sta songRow
    rts
.endproc
