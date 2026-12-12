INCLUDE "hardware.inc"
INCLUDE "input.inc"

SECTION "ROM Header", ROM0[$0100]
    nop
    jp Main
    ds $0150 - @, 0

SECTION "Main", ROM0[$0150]
Main:
    di
    ld sp, $DFFF
    ldh a, [rLCDC]
    bit 7, a
    jr z, .lcdOff
    call WaitVBlank
.lcdOff:
    xor a
    ldh [rLCDC], a
    ldh [rSCX], a
    ldh [rSCY], a

    ; Make one tile with four two-pixel-wide shades.
    ld hl, $8000
    ld b, 8
.tile:
    ld a, %00110011
    ld [hli], a
    ld a, %00001111
    ld [hli], a
    dec b
    jr nz, .tile

    ; Fill the background map with tile zero while the LCD is off.
    ld hl, $9800
    ld bc, 32 * 32
.clear:
    xor a
    ld [hli], a
    dec bc
    ld a, b
    or c
    jr nz, .clear

    call Input_Init
    ld a, %11100100
    ldh [rBGP], a
    ld a, LCDCF_ON | LCDCF_BG8000 | LCDCF_BGON
    ldh [rLCDC], a

.loop:
    call WaitVBlank
    call Input_Update
    ; A reverses the palette once per press to expose input behavior.
    ld a, [wJoyPressed]
    and PAD_A
    jr z, .loop
    ldh a, [rBGP]
    cpl
    ldh [rBGP], a
    jr .loop

; Wait for a new VBlank edge so the game loop runs exactly once per frame.
WaitVBlank:
.waitVisible:
    ldh a, [rLY]
    cp 144
    jr nc, .waitVisible
.waitVBlank:
    ldh a, [rLY]
    cp 144
    jr c, .waitVBlank
    ret
