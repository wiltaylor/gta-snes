; Mode 1, BG1 64x32 tile ring, BG3 high-priority text, 16/32 pixel OBJ.
; VRAM words 0000-3fff scenery, 4000-47ff city map, 4800-4bff overlay,
; 5000-57ff type, 6000-7fff sprites. $6000-$603f and the corresponding
; rows below it include a dynamic 32x32 tile for the player's heading.

.a16
loadWorld:
    jsr blank
    .a8
    lda #$63
    sta $2101
    lda #9
    sta $2105
    lda #$41
    sta $2107
    lda #$48
    sta $2109
    stz $210b
    lda #5
    sta $210c
    stz $2121
    dma CITY_PAL, 512, $2200
    ldx #$ffff
    stx tone
    vram CITY_CHR, $0000, CITY_CHR_SIZE
    vram HUD_CHR, $5000, HUD_CHR_SIZE
    vram PORTRAITS_CHR, $5800, PORTRAITS_CHR_SIZE
    vram OBJECTS_CHR, $6000, OBJECTS_CHR_SIZE
    ldx #$ffff
    stx scenePage
    stz sceneUpload
    a16
    jsr centerCamera
    lda leftTile
    sta oldLeft
    lda topTile
    sta oldTop
    ldy #0
@fill:
    tya
    clc
    adc topTile
    jsr prepareRow
    a8
    jsr uploadRow
    a16
    iny
    cpy #32
    bcc @fill
    stz dirtyCol
    stz dirtyRow
    jsr hudClear
    jsr clearObjects
    a8
    lda #$15
    sta $212c
    a16
    rts

; A driver can step out or jump into a passing car up to 47 pixels away.
; Pan by at most one tile per axis so the ring needs only one row/column.
.macro trackAxis dest, old
    .local less, keep, apply
    lda dest
    sec
    sbc old
    bmi less
    cmp #9
    bcc keep
    lda #8
    bra apply
less:
    cmp #$fff8
    bcs keep
    lda #$fff8
apply:
    clc
    adc old
    sta dest
keep:
.endmacro

centerCamera:
    lda px
    sec
    sbc #128
    sta camX
    lda py
    sec
    sbc #112
    sta camY
camera:
    ldx camX
    stx t3
    ldx camY
    stx t4
    lda px
    sec
    sbc #128
    sta camX
    lda py
    sec
    sbc #112
    sta camY
    lda shake
    beq @still
    dec shake
    and #2
    beq @minus
    inc camX
    dec camY
    bra @still
@minus:
    dec camX
    inc camY
@still:
    trackAxis camX, t3
    trackAxis camY, t4
    lda camX
    lsr
    lsr
    lsr
    sta leftTile
    and #$03e0
    asl
    sta page
    lda camY
    lsr
    lsr
    lsr
    sta topTile
    rts

; Two whole pages for a row are contiguous, but may map to opposite halves
; of the SNES screen. The page bit swaps their destination addresses.
prepareRow:
    sta t0
    lsr
    lsr
    lsr
    lsr
    lsr
    clc
    adc #.bankbyte(WORLD_MAP)
    sta rowAddr+2
    lda t0
    and #31
    xba
    asl
    asl
    asl
    ora page
    sta rowAddr
    lda page
    and #64
    asl
    asl
    asl
    asl
    ora #$4000
    sta rowVRAM
    lda t0
    and #31
    asl
    asl
    asl
    asl
    asl
    ora rowVRAM
    sta rowVRAM
    rts

stream:
    jsr camera
    stz dirtyCol
    stz dirtyRow
    lda topTile
    cmp oldTop
    beq @horizontal
    sta oldTop
    bcc @up
    clc
    adc #28
@up:
    jsr prepareRow
    inc dirtyRow
@horizontal:
    lda leftTile
    cmp oldLeft
    beq @done
    sta oldLeft
    bcc @left
    clc
    adc #32
@left:
    inc dirtyCol
    sta t0
    and #32
    asl
    asl
    asl
    asl
    asl
    ora #$4000
    sta colVRAM
    lda t0
    and #31
    ora colVRAM
    sta colVRAM
    lda topTile
    lsr
    lsr
    lsr
    lsr
    lsr
    clc
    adc #.bankbyte(WORLD_MAP)
    sta p0+2
    lda topTile
    and #31
    asl
    tax
    xba
    asl
    asl
    sta p0
    lda t0
    asl
    ora p0
    sta p0
    ldy #0
@column:
    ; Long indirect indexed adds Y across HiROM bank boundaries.
    lda [p0],y
    sta COLUMN,x
    txa
    inc
    inc
    and #$3f
    tax
    tya
    clc
    adc #$0800
    tay
    bne @column
@done:
    rts

.a8
uploadRow:
    ldx #$1801
    stx $4300
    lda rowAddr+2
    sta $4304
    ldx rowAddr
    stx $4302
    ldx rowVRAM
    stx $2116
    ldx #64
    stx $4305
    lda #1
    sta $420b
    lda rowVRAM+1
    eor #4
    sta rowVRAM+1
    ldx rowVRAM
    stx $2116
    ldx #64
    stx $4305
    lda #1
    sta $420b
    rts

gameUpload:
    stz $2102
    stz $2103
    dma OAM, 544, $0400
    vram HUD, $4800, $0800
    lda state
    cmp #ATLAS
    jeq @end
    lda camX
    sta $210d
    lda camX+1
    sta $210d
    a16
    lda camY
    dec
    a8
    sta $210e
    xba
    sta $210e
    lda dirtyCol
    beq @row
    lda #$81
    sta $2115
    ldx colVRAM
    stx $2116
    dma COLUMN, 64, $1801
    lda #$80
    sta $2115
@row:
    lda dirtyRow
    beq @car
    jsr uploadRow
@car:
    ldx #$1801
    stx $4300
    lda walking
    beq @driving
    lda #.bankbyte(ROOK_CHR)
    bra @sprite
@driving:
    lda #.bankbyte(TURNS_CHR)
    ldx doorSide
    beq @sprite
    lda #.bankbyte(RIGHT_CHR)
    cpx #1
    beq @sprite
    lda #.bankbyte(LEFT_CHR)
@sprite:
    sta $4304
    ldx carAddr
    stx $4302
    lda #1
    .repeat 4,I
        ldx #($6000+I*$100)
        stx $2116
        ldx #128
        stx $4305
        sta $420b
    .endrepeat
    ; The encounter replaces the 32x32 ring. Only transfer when the
    ; objective or sign orientation changes, or after viewing the map.
    lda sceneUpload
    beq @lighting
    stz sceneUpload
    lda #.bankbyte(SCENES_CHR)
    sta $4304
    ldx scenePage
    stx $4302
    lda #1
    .repeat 4,I
        ldx #($7000+I*$100)
        stx $2116
        ldx #128
        stx $4305
        sta $420b
    .endrepeat
@lighting:
    jsr daylight
    jsr blink
    stz dirtyRow
    stz dirtyCol
@end:
    rts

; A full cycle takes 16,384 gameplay frames. Each 256-byte table holds
; all BG palettes, including constant colours for the instruments.
daylight:
    a16
    lda dayClock
    asl
    and #$7f00
    cmp tone
    bne @change
    a8
    rts
@change:
    sta tone
    a8
    stz $2121
    ldx #$2200
    stx $4300
    ldx tone
    stx $4302
    lda #.bankbyte(LIGHT_BIN)
    sta $4304
    ldx #256
    stx $4305
    lda #1
    sta $420b
    rts

; Distant sirens and water highlights animate via CGRAM writes.
blink:
    lda #206
    sta $2121
    lda frame
    and #4
    beq @b
    ldx #$243f
    ldy #$7ee3
    bra @color
@b:
    ldx #$7ee3
    ldy #$243f
@color:
    a16
    txa
    a8
    sta $2122
    xba
    sta $2122
    a16
    tya
    a8
    sta $2122
    xba
    sta $2122
    lda #53
    sta $2121
    lda frame
    and #$10
    beq @dim
    ldx #$5687
    bra @water
@dim:
    ldx #$4e24
@water:
    a16
    txa
    a8
    sta $2122
    xba
    sta $2122
    rts
