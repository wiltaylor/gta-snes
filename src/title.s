.a16
pictureLoad:
    jsr blank
    .a8
    lda #3                  ; Mode 3, 8bpp title, 4bpp menu
    sta $2105
    ; Leave a little bottom overscan clearance for the start prompt.
    lda #1
    sta $2110
    stz $2110
    lda #$78
    sta $2107
    lda #$7c
    sta $2108
    lda #$70
    sta $210b
    vram TITLE_MAP, $7800, TITLE_MAP_SIZE
    vram MENU_CHR, $7000, MENU_CHR_SIZE
    lda state
    bne @ferry
    vram TITLE_CHR, $0000, TITLE_CHR_SIZE
    stz $2121
    dma TITLE_PAL, TITLE_PAL_SIZE, $2200
    bra @show
@ferry:
    vram ENDING_CHR, $0000, ENDING_CHR_SIZE
    stz $2121
    dma ENDING_PAL, ENDING_PAL_SIZE, $2200
@show:
    lda #3
    sta $212c
    a16
    rts

titleLoad:
    stz state
    jsr pictureLoad
    stz menu
    stz sceneTime
    stz replacePrompt
    stz tap
    jsr checkSave
    jsr hudClear
    jmp titleDraw

titleFrame:
    lda replacePrompt
    jne replaceTick
    lda tap
    bit #LEFT | UP
    beq @right
    dec menu
    bpl titleDraw
    lda saved
    inc
    sta menu
    bra titleDraw
@right:
    bit #RIGHT | DOWN | SELECT
    beq @confirm
    inc menu
    lda menu
    dec
    cmp saved
    bcc titleDraw
    beq titleDraw
    stz menu
    bra titleDraw
@confirm:
    bit #CONFIRM
    beq titleDraw
    lda saved
    jeq startGame
    lda menu
    cmp #1
    jne startGame
    jmp confirmNew

.proc titleDraw
    lda saved
    bne resume
    put 4,25,"  STORY     FREE RIDE  ",$0000
    lda menu
    bne ride
    put 4,25,"> STORY",$0400
    bra hint
ride:
    put 14,25,"> FREE RIDE",$0400
    bra hint
resume:
    put 1,25,"  RESUME    NEW    FREE RIDE ",$0000
    lda menu
    beq continue
    dec
    beq new
    put 18,25,"> FREE RIDE",$0400
    bra hint
new:
    put 11,25,"> NEW",$0400
    bra hint
continue:
    put 1,25,"> RESUME",$0400
hint:
    controlTip 10,27,"PRESS START","PRESS ENTER",$0000
    rts

.endproc

.proc confirmNew
    inc replacePrompt
    jsr hudClear
    put 3,25,"REPLACE STORY CHECKPOINT?",$0400
    controlTip 6,27,"START YES    B CANCEL","ENTER YES    Z CANCEL",$0000
    rts
.endproc

replaceTick:
    lda tap
    bit #B_BUTTON
    beq @confirm
    stz replacePrompt
    stz menu
    jsr hudClear
    jmp titleDraw
@confirm:
    bit #START|A_BUTTON
    jne startGame
    rts

.a8
titleUpload:
    vram HUD, $7c00, $0800
    lda #32
    sta $2121
    lda state
    bne @water
    lda frame
    and #8
    beq @blue
    ldx #$243f
    ldy #$7e83
    bra @set
@blue:
    ldx #$7e83
    ldy #$243f
    bra @set
@water:
    lda frame
    and #16
    bne @crest
    ldx #$433f
    ldy #$39b7
    bra @set
@crest:
    ldx #$39b7
    ldy #$433f
@set:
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
    rts
