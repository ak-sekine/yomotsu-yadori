INCLUDE "hardware.inc"
INCLUDE "input.inc"

DEF ST_EXPLORE EQU 0
DEF ST_BOOK EQU 1
DEF ST_CHASE EQU 2
DEF ST_HIDE EQU 3
DEF ST_CLEAR EQU 4
DEF ST_CAUGHT EQU 5
DEF DEMO_ROW_WIDTH EQU 20
DEF DEMO_VIEW_ROWS EQU 10
DEF DEMO_TEXT_ROWS EQU 8
DEF DEMO_CELL_COUNT EQU 5
DEF DEMO_DMG_LCD EQU LCDCF_ON | LCDCF_BGON

SECTION "Prototype WRAM", WRAM0
wLocation:: ds 1
wFacing:: ds 1
wState:: ds 1
wEnemy:: ds 1
wTimer:: ds 1
wPaused:: ds 1
wHint:: ds 1
wDirty:: ds 1
wBgSelect:: ds 1
wImageTileMode:: ds 1
wDrawRow:: ds 1
wImage:: ds DEMO_ROW_WIDTH * (DEMO_VIEW_ROWS + DEMO_TEXT_ROWS)

SECTION "ROM Header", ROM0[$0100]
    nop
    jp Main
    ds $0150 - @, 0

SECTION "Prototype", ROM0[$0150]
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
    ld [wBgSelect], a
    call Input_Init
    call ResetDemo
    call SoundInit
    ld hl, DemoTiles
    ld de, $8000
    ld bc, DemoTilesEnd-DemoTiles
.tiles:
    ld a, [hli]
    ld [de], a
    inc de
    dec bc
    ld a, b
    or c
    jr nz, .tiles
    call BuildImage
    ld a, DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ld b, a
    ld de, $9800
    ld hl, wImage
    call CopyRows
    ld a, DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ld [wDrawRow], a
    ld a, %11100100
    ldh [rBGP], a
    ld a, [wImageTileMode]
    or DEMO_DMG_LCD
    ldh [rLCDC], a
.loop:
    call WaitVBlank
    call DrawStep
    call Input_Update
    call UpdateDemo
    ; Do not replace a back buffer currently being streamed to VRAM.
    ld a, [wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    jr nz, .loop
    ld a, [wDirty]
    and a
    call nz, BuildImage
    jr .loop

ResetDemo:
    xor a
    ld [wLocation], a
    ld [wFacing], a
    ld [wState], a
    ld [wPaused], a
    ld [wTimer], a
    ld [wHint], a
    ld a, 4
    ld [wEnemy], a
Refresh:
    ld a, 1
    ld [wDirty], a
    ret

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

UpdateDemo:
    ld a, [wJoyPressed]
    and PAD_START
    jr z, .noPause
    ld a, [wPaused]
    xor 1
    ld [wPaused], a
    jp Refresh
.noPause:
    ld a, [wPaused]
    and a
    ret nz
    ld a, [wState]
    cp ST_BOOK
    jp z, BeginChase
    cp ST_HIDE
    jp z, HideTick
    cp ST_CLEAR
    jr z, .retry
    cp ST_CAUGHT
    jr z, .retry
    call Navigation
    ld a, [wState]
    cp ST_CHASE
    jp z, ChaseTick
    ret
.retry:
    ld a, [wJoyPressed]
    and PAD_A
    jp nz, ResetDemo
    ret

BeginChase:
    ld a, [wJoyPressed]
    and PAD_A
    ret z
    ld a, ST_CHASE
    ld [wState], a
    ld a, 160
    ld [wTimer], a
    call Bell
    jp Refresh

Navigation:
    ld a, [wJoyPressed]
    ld b, a
    bit 1, b ; left
    jr z, .notLeft
    ld a, [wFacing]
    dec a
    jr .turn
.notLeft:
    bit 0, b ; right
    jr z, .notRight
    ld a, [wFacing]
    inc a
.turn:
    and 3
    ld [wFacing], a
    jr .changed
.notRight:
    bit 2, b ; up
    jr nz, .forward
    bit 3, b ; down
    jr z, .action
    ld a, [wFacing]
    xor 2
    jr .move
.forward:
    ld a, [wFacing]
.move:
    ld b, a
    ld a, [wLocation]
    add a
    add a
    add b
    ld hl, DemoNeighbors
    call OffsetHL
    ld a, [hl]
    cp $ff
    ret z
    ld [wLocation], a
.changed:
    xor a
    ld [wHint], a
    jp Refresh
.action:
    bit 4, b ; A
    ret z
    ld a, [wFacing]
    and a
    ret nz
    ld a, [wLocation]
    and a
    jr z, .desk
    cp 3
    ret nz
    ld a, [wState]
    cp ST_CHASE
    ret nz
    ld a, [wEnemy]
    cp 2 ; already visible down the side hall: too late to hide
    jr z, .refused
    cp 3
    jr z, .refused
    ld a, ST_HIDE
    ld [wState], a
    ld a, 120
    ld [wTimer], a
    jp Refresh
.refused:
    ld a, 1
    ld [wHint], a
    jp Refresh
.desk:
    ld a, [wState]
    cp ST_EXPLORE
    ret nz
    ld a, ST_BOOK
    ld [wState], a
    jp Refresh

ChaseTick:
    ld a, [wLocation]
    ld b, a
    ld a, [wEnemy]
    cp b
    jr z, Caught
    ld hl, wTimer
    dec [hl]
    ret nz
    ld [hl], 115
    ld a, [wLocation]
    ld b, a
    ld a, [wEnemy]
    ld c, a
    add a
    add a
    add c
    add b
    ld hl, DemoPursuit
    call OffsetHL
    ld a, [hl]
    ld [wEnemy], a
    cp b
    jr z, Caught
    call KeysSound
    jp Refresh
Caught:
    ld a, ST_CAUGHT
    ld [wState], a
    call KeysSound
    jp Refresh

HideTick:
    ld hl, wTimer
    dec [hl]
    jr z, .pass
    ld a, [hl]
    cp 75
    jp z, KeysSound
    ret
.pass:
    ld a, ST_CLEAR
    ld [wState], a
    jp Refresh

; No continuous BGM; both cues use the hardware's finite length counter.
SoundInit:
    ld a, $80
    ldh [rAUDENA], a
    ld a, $77
    ldh [rAUDVOL], a
    ld a, $aa ; pulse 2 and noise to both speakers
    ldh [rAUDTERM], a
    ret
Bell:
    ld a, $96
    ldh [rAUD2LEN], a
    ld a, $83
    ldh [rAUD2ENV], a
    ld a, $06
    ldh [rAUD2LOW], a
    ld a, $c7
    ldh [rAUD2HIGH], a
    ret
KeysSound:
    ld a, $35
    ldh [rAUD4LEN], a
    ld a, $73
    ldh [rAUD4ENV], a
    ld a, $35
    ldh [rAUD4POLY], a
    ld a, $c0
    ldh [rAUD4GO], a
    ret

OffsetHL:
    add l
    ld l, a
    ret nc
    inc h
    ret

BuildImage:
    xor a
    ld [wDirty], a
    ld [wDrawRow], a
    ld a, [wState]
    cp ST_HIDE
    jr z, .dark
    cp ST_CLEAR
    jr z, .dark
    ld a, [wLocation]
    add a
    add a
    ld b, a
    ld a, [wFacing]
    add b
    jr .selectView
.dark:
    ld a, 20
.selectView:
    ld b, a
    ld hl, DemoTileModes
    call OffsetHL
    ld a, [hl]
    ld [wImageTileMode], a
    ld a, b
    ld hl, DemoViews
    ld de, 200
    and a
    jr z, .copyView
.viewLoop:
    add hl, de
    dec a
    jr nz, .viewLoop
.copyView:
    ld de, wImage
    ld bc, 200
    call CopyRAM
    call TextPointer
    ld de, wImage+200
    ld bc, 160
    jp CopyRAM

TextPointer:
    ld a, [wPaused]
    and a
    ld hl, DemoTextPaused
    ret nz
    ld a, [wState]
    cp ST_BOOK
    ld hl, DemoTextBook
    ret z
    cp ST_HIDE
    ld hl, DemoTextHidden
    ret z
    cp ST_CLEAR
    ld hl, DemoTextClear
    ret z
    cp ST_CAUGHT
    ld hl, DemoTextCaught
    ret z
    cp ST_CHASE
    jr z, .chase
    ld a, [wLocation]
    and a
    ld hl, DemoTextDesk
    ret z
    cp 3
    ld hl, DemoTextRoom
    ret z
    cp 4
    ld hl, DemoTextEntry
    ret z
    ld hl, DemoTextHall
    ret
.chase:
    ld a, [wHint]
    and a
    ld hl, DemoTextNoHide
    ret nz
    ld a, [wLocation]
    cp 3
    jr nz, .checkStart
    ld a, [wFacing]
    and a
    ld hl, DemoTextChaseCloset
    ret z
.checkStart:
    ld a, [wLocation]
    and a
    jr nz, .checkEnemy
    ld a, [wEnemy]
    cp 4
    ld hl, DemoTextChaseStart
    ret z
.checkEnemy:
    ld a, [wEnemy]
    cp 2
    ld hl, DemoTextChaseNear
    ret z
    ld hl, DemoTextChaseFar
    ret

CopyRAM:
    ld a, [hli]
    ld [de], a
    inc de
    dec bc
    ld a, b
    or c
    jr nz, CopyRAM
    ret

; Copy only 3 tile-map rows at each VBlank, then swap to the finished map.
; 60 byte stores using unrolled code stay comfortably inside VBlank.
DrawStep:
    ld a, [wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret z
    ld b, a
    ld de, 20
    ld hl, wImage
    and a
    jr z, .sourceReady
.sourceLoop:
    add hl, de
    dec a
    jr nz, .sourceLoop
.sourceReady:
    push hl
    ld h, 0
    ld l, b
    REPT 5
        add hl, hl
    ENDR
    ld a, [wBgSelect]
    xor LCDCF_BG9C00
    srl a ; LCDC bit 3 corresponds to a $0400 map offset
    add $98
    add h
    ld d, a
    ld e, l
    pop hl
    ld b, 3
    call CopyRows
    ld hl, wDrawRow
    ld a, [hl]
    add 3
    ld [hl], a
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    ld hl, wBgSelect
    ld a, [hl]
    xor LCDCF_BG9C00
    ld [hl], a
    ld a, [wImageTileMode]
    or [hl]
    or DEMO_DMG_LCD
    ldh [rLCDC], a
    ret

CopyRows:
    REPT 20
        ld a, [hli]
        ld [de], a
        inc de
    ENDR
    ld a, e
    add 12
    ld e, a
    jr nc, .nextRow
    inc d
.nextRow:
    dec b
    jp nz, CopyRows
    ret

SECTION "Prototype data", ROM0
INCLUDE "prototype.inc"
