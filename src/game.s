.setcpu "65816"
.smart
.include "longbranch.mac"
.include "data.inc"
.include "ram.inc"
.include "macros.inc"

.segment "CODE"
.a8
.i16
reset:
    sei
    clc
    xce
    rep #$38
    ldx #$1fff
    txs
    lda #0
    tcd
    a8
    lda #$80
    sta $2100
    stz $4200
    stz $420b
    stz $420c
    lda #1
    sta $420d
    ; Clear all variables, shadow OAM and screen buffers before enabling NMI.
    a16
    ldx #$1dfe
@clear:
    stz $0000,x
    dex
    dex
    bpl @clear
    a8
    ldx #$33
@ppu:
    stz $2100,x
    dex
    bne @ppu
    lda #$80
    sta $2115
    lda #$e0
    sta $2132
    lda #$63            ; 16/32 sprites at VRAM word $6000
    sta $2101
    jsr soundInit
    lda $4210
    lda #$81            ; NMI and auto-read controller
    sta $4200
    a16
    jsr titleLoad
    ; Fetch code and lookup tables from the FastROM mirror. Work RAM and
    ; hardware registers keep their low addresses in bank $80.
    jml $800000 + fastBank
fastBank:
    phk
    plb
main:
    a16
    inc frame
    inc sceneTime
    lda state
    beq @title
    jsr gameFrame
    bra @display
@title:
    jsr titleFrame
@display:
    jsr soundFrame
    a8
    wai
    lda state
    beq @picture
    cmp #ENDING
    bne @game
@picture:
    jsr titleUpload
    bra @on
@game:
    jsr gameUpload
@on:
    lda #$0f
    sta $2100
@read:
    lda $4212
    lsr
    bcs @read
    a16
    lda $4218
    eor pad
    and $4218
    sta tap
    lda $4218
    sta pad
    bra main

; The NMI only wakes WAI. Each buffer is uploaded once, and a slow logic
; frame can never trigger a DMA in the middle of drawing the next one.
nmi:
    bit $4210
    rti

irq:
    rti

; Called with A16. Returns A8 during forced blank.
blank:
    a8
    wai
    lda #$80
    sta $2100
    sta $2115
    stz $212c
    stz $210d
    stz $210d
    stz $210f
    stz $210f
    stz $2111
    stz $2111
    lda #$ff
    sta $210e
    sta $210e
    sta $2110
    sta $2110
    sta $2112
    sta $2112
    rts

.a16
hudClear:
    ldx #$07fe
@loop:
    stz HUD,x
    dex
    dex
    bpl @loop
    rts

; Write an ASCIIZ string in the reset bank to a BG tilemap. A = pointer,
; X = attributes, Y = byte offset. Returns Y just after the last glyph.
print:
    sta strPtr
    stx ink
@next:
    lda (strPtr)
    and #$ff
    beq @done
    ora ink
    sta HUD,y
    iny
    iny
    inc strPtr
    bra @next
@done:
    rts

.include "title.s"
.include "audio.s"
.include "world.s"

.segment "HEADER"
.byte "HOTWIRE BAY          "  ; 21-byte internal title
.byte $31,$02,$0c,$03           ; Fast HiROM, ROM+RAM+battery, 4 MiB, 8 KiB
.byte $01,$33,$00               ; NTSC
.word $ffff,$0000               ; complement + checksum fixed by the packer
.word 0,0,irq,irq,irq,nmi,0,irq
.word 0,0,irq,0,irq,nmi,reset,irq
