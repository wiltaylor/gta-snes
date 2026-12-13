; Short feedback cues. A single most-recent message appears above the GPS.
MSG_RACE      = 1
MSG_THEFT     = 2
MSG_CAR       = 3
MSG_ON_FOOT   = 4
MSG_WRECK     = 5
MSG_POLICE    = 6
MSG_ESCAPED   = 7
MSG_REPAIR    = 8
MSG_CASSETTE  = 9
MSG_PULSE     = 10
MSG_SAVED     = 11
MSG_GATE      = 12
MSG_MUSIC1    = 13
MSG_MUSIC2    = 14
MSG_MUSIC0    = 15
MSG_PILEUP    = 16
MSG_CLEARED   = 17
MSG_WALK      = 18
MSG_HOTSEAT   = 19
MSG_RIDE      = 20
MSG_PAINT     = 21
MSG_PERSON    = 22
MSG_EJECT     = 23
MSG_OFFICER   = 24
MSG_PHONE     = 25
MSG_BREAK     = 26

FX_CLICK      = 1
FX_CRASH      = 2
FX_BLAST      = 3
FX_PULSE      = 4
FX_COIN       = 5
FX_CLEAR      = 6
FX_BOOST      = 7
FX_HURT       = 8
FX_PISTOL     = 9
FX_SMG        = 10
FX_RIFLE      = 11
FX_ROCKET     = 12
FX_RETURN     = 13
FX_LATCH      = 14
FX_CHIME      = 15
FX_PHONE      = 16

.a16
notify:
    sta message
    lda #100
    sta msgTime
    rts

rand:
    lda random
    asl
    bcc :+
    eor #$002d
:
    sta random
    rts

; Heat ranges from zero to five hundred. The first offence calls a patrol,
; then one more for each hundred. Only quiet driving cools it back down.
offence:
    clc
    adc heat
    cmp #501
    bcc :+
    lda #500
:
    sta heat
    lda #136
    sta cool
    rts

updateHeat:
    lda pulse
    beq :+
    dec pulse
:
    lda reload
    beq :+
    dec reload
:
    lda msgTime
    beq :+
    dec msgTime
:
    lda heat
    bne @active
    stz wanted
    rts
@active:
    lda cool
    beq @fade
    dec cool
    beq @level
    lda speed
    cmp #$0240
    bcc @level
    dec cool
    bra @level
@fade:
    lda policeNear
    bne @pursued
    lda speed
    cmp #$0200
    bcc @decay
    lda heat
    cmp #2
    bcc @decay
    dec heat
    bra @decay
@pursued:
    lda frame
    and #7
    bne @level
@decay:
    dec heat
    bne @level
    lda #MSG_ESCAPED
    jsr notify
    lda #FX_CLEAR
    sta sound
    stz wanted
    rts
@level:
    lda heat
    ldy #0
@loop:
    iny
    sec
    sbc #101
    bcc @result
    inc
    bra @loop
@result:
    sty wanted
    rts

; A = damage. The van absorbs half; the player's jacket offers no armor.
hurt:
    ldy invulnerable
    bne @done
    ldy walking
    bne @apply
    ldy vehicle
    cpy #2
    bne @apply
    lsr
@apply:
    sta t7
    lda health
    sec
    sbc t7
    bcs :+
    lda #0
:
    sta health
    lda #52
    sta invulnerable
    lda #9
    sta shake
    lda #FX_HURT
    sta sound
@done:
    rts

; A is the award in dollars. Saturate before unsigned overflow.
award:
    clc
    adc cash
    bcs @max
    cmp #60001
    bcc @ok
@max:
    lda #60000
@ok:
    sta cash
    rts

; Convert an intersection ID to pixel coordinates, preserving X.
unpackNode:
    pha
    and #31
    xba
    sta nodeX
    pla
    and #$03e0
    asl
    asl
    asl
    sta nodeY
    rts

.macro absolute
    bpl :+
    eor #$ffff
    inc
:
.endmacro

; A=source, Y=destination. $ff means at target or no connected street.
route:
    pha
    lsr
    lsr
    lsr
    lsr
    lsr
    lsr
    ora #.bankbyte(ROUTES_BIN)
    sta routePtr+2
    pla
    and #63
    xba
    asl
    asl
    sta routePtr
    lda [routePtr],y
    and #$ff
    rts

; Set dx/dy, distance from the player, for any world position in A,Y.
distance:
    sec
    sbc px
    sta dx
    absolute
    sta distX
    tya
    sec
    sbc py
    sta dy
    absolute
    sta distY
    rts

; Edges are stored clockwise N, E, S, W. Tables indexed by direction*2.
directions: .word 1,2,4,8
nodeStep:   .word $ffe0,1,32,$ffff
laneX:      .word 14,0,$fff2,0
laneY:      .word 0,14,0,$fff2
