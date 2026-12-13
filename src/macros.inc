.macro a8
    sep #$20
    .a8
.endmacro

.macro a16
    rep #$20
    .a16
.endmacro

; DMA macros take A8, XY16. The high byte of $4300 selects the B-bus port.
.macro dma src, count, mode
    ldx #mode
    stx $4300
    ldx #.loword(src)
    stx $4302
    lda #.bankbyte(src)
    sta $4304
    ldx #count
    stx $4305
    lda #1
    sta $420b
.endmacro

.macro vram src, dest, count
    ldx #dest
    stx $2116
    dma src, count, $1801
.endmacro

.macro put xx, yy, message, attr
    .local string
    .pushseg
    .segment "RODATA"
string = *
    .asciiz message
    .popseg
    lda #string
    ldy #((yy)*64+(xx)*2)
    ldx #attr
    jsr print
.endmacro
.define LARGE(id) ((((id) / 4) * 64) + (((id) .mod 4) * 4))
.define SMALL(id) (320 + (((id) / 8) * 32) + (((id) .mod 8) * 2))
.define COLOR(id) ($3000 | ((id) << 9))

; Keyboard and SNES legends use the same cartridge artwork and text layer.
.macro controlTip xx, yy, padText, keyText, attr
    .local padMsg, keyMsg, selected
    .pushseg
    .segment "RODATA"
padMsg: .asciiz padText
keyMsg: .asciiz keyText
    .popseg
    lda #padMsg
    ldy keyHints
    beq selected
    lda #keyMsg
selected:
    ldy #((yy)*64+(xx)*2)
    ldx #attr
    jsr print
.endmacro

.macro chooseText padTable, keyTable
    .local selected
    lda padTable,x
    ldy keyHints
    beq selected
    lda keyTable,x
selected:
.endmacro
