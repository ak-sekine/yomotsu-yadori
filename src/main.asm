INCLUDE "hardware.inc"
INCLUDE "input.inc"

; MBC5 write registers. The prototype keeps ROM bank 1 mapped and SRAM
; disabled; future save/load code must enable it only around an access.
DEF MBC5_RAM_ENABLE EQU $0000
DEF MBC5_ROM_BANK_LO EQU $2000
DEF MBC5_ROM_BANK_HI EQU $3000
DEF MBC5_RAM_BANK EQU $4000

DEF ST_EXPLORE EQU 0
DEF ST_BOOK EQU 1
DEF ST_CHASE EQU 2
DEF ST_HIDE EQU 3
DEF ST_INTRO EQU 4
DEF ST_CAUGHT EQU 5
DEF MENU_COMMAND EQU 1
DEF MENU_EMPTY EQU 2
DEF MENU_DESK EQU 3
DEF MENU_INSPECT_CLOSET EQU 4
DEF MENU_DOOR EQU 5
DEF MENU_HIDE_CLOSET EQU 6
DEF MENU_ITEMS EQU 7

DEF HINT_NO_HIDE EQU 1
DEF HINT_BELL EQU 2
DEF HINT_CLOSET EQU 3
DEF HINT_DOOR EQU 4
DEF HINT_KEY EQU 5
DEF HINT_NO_CHASE EQU 6
DEF HINT_NO_BOOK EQU 7
DEF HINT_CHASE_START EQU 8
DEF HINT_RECOVERED EQU 9
DEF INTRO_KEY EQU $ff
DEF INTRO_BEDDING EQU $fe
DEF INTRO_LATCH_SOUND EQU $80
DEF CHASE_GRACE_FRAMES EQU 240
DEF CHASE_STEP_FRAMES EQU 115

DEF DEMO_ROW_WIDTH EQU 20
DEF DEMO_VIEW_ROWS EQU 8
DEF DEMO_TEXT_ROWS EQU 10
DEF DEMO_VIEW_SIZE EQU DEMO_ROW_WIDTH * DEMO_VIEW_ROWS
DEF DEMO_TEXT_SIZE EQU DEMO_ROW_WIDTH * DEMO_TEXT_ROWS
DEF DEMO_CELL_COUNT EQU 5
DEF DEMO_DMG_LCD EQU LCDCF_ON | LCDCF_BGON

SECTION "Prototype WRAM", WRAM0
wLocation:: ds 1
wFacing:: ds 1
wState:: ds 1
wIntroPage:: ds 1
wEnemy:: ds 1
wTimer:: ds 1
wPaused:: ds 1
wHint:: ds 1
wShowArrival:: ds 1
wMenu:: ds 1
wCursor:: ds 1
wCommand:: ds 1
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
    xor a
    ld [MBC5_RAM_ENABLE], a
    ld [MBC5_ROM_BANK_HI], a
    ld [MBC5_RAM_BANK], a
    inc a
    ld [MBC5_ROM_BANK_LO], a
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
    call ResetPrologue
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

ResetPrologue:
    xor a
    ld [wLocation], a
    ld [wFacing], a
    ld [wIntroPage], a
    ld [wPaused], a
    ld [wTimer], a
    ld [wHint], a
    ld [wShowArrival], a
    ld [wMenu], a
    ld a, ST_INTRO
    ld [wState], a
    jp ApplyIntroPage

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
    cp ST_INTRO
    jp z, AdvanceIntro
    cp ST_BOOK
    jp z, CloseBook
    cp ST_HIDE
    jp z, HideTick
    cp ST_CAUGHT
    jr z, .retry
    ld a, [wMenu]
    and a
    jr z, .navigate
    call MenuInput
    jr .tick
.navigate:
    call Navigation
.tick:
    ld a, [wState]
    cp ST_CHASE
    jp z, ChaseTick
    ret
.retry:
    ld a, [wJoyPressed]
    and PAD_A
    jp nz, StartChaseCheckpoint
    ret

AdvanceIntro:
    ld a, [wJoyPressed]
    and PAD_A
    ret z
    ld hl, wIntroPage
    inc [hl]
    ld a, [hl]
    cp INTRO_PAGE_COUNT
    jr nc, StartChaseCheckpoint
ApplyIntroPage:
    call IntroRecord
    ld a, [hli]
    ld [wLocation], a
    ld a, [hl]
    ld b, a
    and 3
    ld [wFacing], a
    bit 7, b
    call nz, KeysSound
    jp Refresh

IntroRecord:
    ld a, [wIntroPage]
    add a
    add a
    ld hl, IntroPages
    jp OffsetHL

; Shared checkpoint for the intro exit and a retry after being caught.
; No intro pages are replayed and no data is written to cartridge SRAM.
StartChaseCheckpoint:
    xor a
    ld [wLocation], a
    ld [wMenu], a
    ld [wShowArrival], a
    ld a, 2
    ld [wFacing], a
    ld a, ST_CHASE
    ld [wState], a
    ld a, 4
    ld [wEnemy], a
    ld a, CHASE_GRACE_FRAMES
    ld [wTimer], a
    call KeysSound
    ld a, HINT_CHASE_START
    jp ShowHint

CloseBook:
    ld a, [wJoyPressed]
    and PAD_A
    ret z
    ld a, ST_EXPLORE
    ld [wState], a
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
    jr .turn
.forward:
    ld a, [wFacing]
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
    ld a, 1
    ld [wShowArrival], a
.changed:
    xor a
    ld [wHint], a
    jp Refresh
.action:
    bit 4, b ; A opens the menu; never execute a command directly.
    ret z
    xor a
    ld [wCursor], a
    ld [wHint], a
    ld a, MENU_COMMAND
    ld [wMenu], a
    jp Refresh

MenuInput:
    ld a, [wJoyPressed]
    ld b, a
    and PAD_B
    jr z, .direction
    ld a, [wMenu]
    cp MENU_COMMAND
    jr z, .close
    ld a, [wCommand]
    ld [wCursor], a
    ld a, MENU_COMMAND
    ld [wMenu], a
    jp Refresh
.close:
    xor a
    ld [wMenu], a
    jp Refresh
.direction:
    call MenuDefinition
    inc hl
    inc hl
    ld a, [hli] ; number of choices
    and a
    ret z
    ld c, a
    ld a, [wCursor]
    bit 2, b ; up
    jr z, .down
    and a
    jr nz, .previous
    ld a, c
.previous:
    dec a
    jr .cursor
.down:
    bit 3, b ; down
    jr z, .confirm
    inc a
    cp c
    jr c, .cursor
    xor a
.cursor:
    ld [wCursor], a
    jp Refresh
.confirm:
    bit 4, b ; A
    ret z
    ld a, [wMenu]
    cp MENU_COMMAND
    jr z, OpenTargets
    ld a, [wCursor]
    add a
    call OffsetHL
    ld a, [hli]
    ld h, [hl]
    ld l, a
    xor a
    ld [wMenu], a
    jp hl

OpenTargets:
    ld a, [wCursor]
    ld [wCommand], a
    cp 2 ; inventory is independent of position
    ld a, MENU_ITEMS
    jr z, .open
    ld a, [wLocation]
    add a
    add a
    ld b, a
    ld a, [wFacing]
    add b
    add a
    ld b, a
    ld a, [wCommand]
    add b
    ld hl, LocationTargets
    call OffsetHL
    ld a, [hl]
.open:
    ld [wMenu], a
    xor a
    ld [wCursor], a
    jp Refresh

MenuDefinition:
    ; Each record is 8 bytes: text pointer, count, two action pointers, padding.
    ld a, [wMenu]
    dec a
    add a
    add a
    add a
    ld hl, MenuDefinitions
    jp OffsetHL

InspectBook:
    ld a, [wState]
    cp ST_EXPLORE
    jr nz, .alreadyOpen
    ld a, ST_BOOK
    ld [wState], a
    jp Refresh
.alreadyOpen:
    ld a, HINT_NO_BOOK
    jr ShowHint

InspectBell:
    ld a, HINT_BELL
    jr ShowHint
InspectCloset:
    ld a, HINT_CLOSET
    jr ShowHint
InspectDoor:
    ld a, HINT_DOOR
    jr ShowHint
InspectKey:
    ld a, HINT_KEY
    jr ShowHint
HideInCloset:
    ld a, [wState]
    cp ST_CHASE
    jr nz, .noChase
    ld a, [wEnemy]
    ld b, a
    ld a, [wLocation]
    cp b
    jr z, .refused
    call EnemyAdjacent
    jr z, .refused
    ld a, ST_HIDE
    ld [wState], a
    ld a, 120
    ld [wTimer], a
    jp Refresh
.refused:
    ld a, HINT_NO_HIDE
    jr ShowHint
.noChase:
    ld a, HINT_NO_CHASE
ShowHint:
    ld [wHint], a
    jp Refresh

; Two target menu IDs (inspect, hide) per facing: north, east, south, west.
LocationTargets:
    db MENU_DESK, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY
    db MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY
    db MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY
    db MENU_INSPECT_CLOSET, MENU_HIDE_CLOSET, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY
    db MENU_EMPTY, MENU_EMPTY, MENU_DOOR, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY, MENU_EMPTY
ASSERT @ - LocationTargets == DEMO_CELL_COUNT * 4 * 2

MACRO menu_record
    dw \1
    db \2
    dw \3, \4
    db 0
ENDM
MenuDefinitions:
    menu_record DemoTextCommands, 3, 0, 0
    menu_record DemoTextNoTargets, 0, 0, 0
    menu_record DemoTextInspectDesk, 2, InspectBook, InspectBell
    menu_record DemoTextInspectCloset, 1, InspectCloset, 0
    menu_record DemoTextInspectDoor, 1, InspectDoor, 0
    menu_record DemoTextHideCloset, 1, HideInCloset, 0
    menu_record DemoTextItems, 1, InspectKey, 0

ChaseTick:
    ld a, [wLocation]
    ld b, a
    ld a, [wEnemy]
    cp b
    jr z, Caught
    ld hl, wTimer
    dec [hl]
    ret nz
    ld [hl], CHASE_STEP_FRAMES
    call PursuitStep
    ld [wEnemy], a
    cp b
    jr z, Caught
    xor a
    ld [wHint], a
    call KeysSound
    jp Refresh

; Z if the enemy could reach the player in its very next step.
EnemyAdjacent:
    call PursuitStep
    cp b
    ret

PursuitStep:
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
    ret

Caught:
    xor a
    ld [wMenu], a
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
    ld a, ST_EXPLORE
    ld [wState], a
    ld a, 1
    ld [wShowArrival], a
    ld a, HINT_RECOVERED
    jp ShowHint

; No continuous BGM; the key cue uses the hardware's finite length counter.
SoundInit:
    ld a, $80
    ldh [rAUDENA], a
    ld a, $77
    ldh [rAUDVOL], a
    ld a, $88 ; noise to both speakers
    ldh [rAUDTERM], a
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
    ld a, [wLocation]
    cp INTRO_KEY
    jr z, .key
    cp INTRO_BEDDING
    jr z, .bedding
    add a
    add a
    ld b, a
    ld a, [wFacing]
    add b
    jr .selectView
.dark:
    ld a, DEMO_CELL_COUNT*4
    jr .selectView
.key:
    ld a, DEMO_CELL_COUNT*4+1
    jr .selectView
.bedding:
    ld a, DEMO_CELL_COUNT*4+2
.selectView:
    ld b, a
    ld hl, DemoTileModes
    call OffsetHL
    ld a, [hl]
    ld [wImageTileMode], a
    ld a, b
    ld hl, DemoViews
    ld de, DEMO_VIEW_SIZE
    and a
    jr z, .copyView
.viewLoop:
    add hl, de
    dec a
    jr nz, .viewLoop
.copyView:
    ld de, wImage
    ld bc, DEMO_VIEW_SIZE
    call CopyRAM
    call TextPointer
    ld de, wImage+DEMO_VIEW_SIZE
    ld bc, DEMO_TEXT_SIZE
    call CopyRAM
    ld a, [wPaused]
    and a
    ret nz
    ld a, [wMenu]
    and a
    ret z
    cp MENU_EMPTY
    jr z, .menuWarning
    ld a, [wCursor]
    ld hl, wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS+2)+1
    ld de, DEMO_ROW_WIDTH*2
.cursorRow:
    and a
    jr z, .drawCursor
    add hl, de
    dec a
    jr .cursorRow
.drawCursor:
    ld [hl], DEMO_MENU_CURSOR
.menuWarning:
    ld a, [wState]
    cp ST_CHASE
    ret nz
    call EnemyAdjacent
    ret nz
    ; The fourth line is free in every command/target menu.
    ld hl, DemoTextMenuNear+DEMO_ROW_WIDTH*7
    ld de, wImage+DEMO_VIEW_SIZE+DEMO_ROW_WIDTH*7
    ld bc, DEMO_ROW_WIDTH*2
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
    cp ST_INTRO
    jr z, .intro
    cp ST_CAUGHT
    ld hl, DemoTextCaught
    ret z
    ld a, [wMenu]
    and a
    jr z, .hint
    call MenuDefinition
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ret
.hint:
    ld a, [wHint]
    and a
    jr z, .ambient
    dec a
    add a
    ld hl, HintPanels
    call OffsetHL
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ret
.ambient:
    ld a, [wState]
    cp ST_CHASE
    jr nz, .arrival
    call EnemyAdjacent
    ld hl, DemoTextChaseNear
    ret z
    ld hl, DemoTextChaseFar
    ret
.arrival:
    ld a, [wShowArrival]
    and a
    ld hl, DemoTextIdle
    ret z
    ld a, [wLocation]
    add a
    ld hl, ArrivalPanels
    call OffsetHL
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ret

.intro:
    call IntroRecord
    inc hl
    inc hl
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ret

; Each page carries its view (room/facing, or a still) and its caption.
MACRO intro_page
    db \1, \2
    dw \3
ENDM
IntroPages:
    intro_page INTRO_KEY, 0, DemoTextIntroKey
    intro_page INTRO_KEY, 0, DemoTextIntroTag
    intro_page INTRO_KEY, 0, DemoTextIntroJourney
    intro_page 0, 0, DemoTextIntroWelcome
    intro_page 0, 0, DemoTextIntroSister
    intro_page INTRO_BEDDING, 0, DemoTextIntroRoom
    intro_page INTRO_BEDDING, 0, DemoTextIntroNames
    intro_page 3, 0, DemoTextIntroLeave
    intro_page 4, 1, DemoTextIntroDoor
    intro_page 4, 1 | INTRO_LATCH_SOUND, DemoTextIntroLock
    intro_page 0, 2, DemoTextIntroEscape
ASSERT (@ - IntroPages) % 4 == 0
DEF INTRO_PAGE_COUNT EQU (@ - IntroPages) / 4

; Match the location order used by DemoNeighbors.
ArrivalPanels:
    dw DemoTextArrivalDesk, DemoTextArrivalHall, DemoTextArrivalCorner
    dw DemoTextArrivalRoom, DemoTextArrivalEntry
ASSERT @ - ArrivalPanels == DEMO_CELL_COUNT * 2

HintPanels:
    dw DemoTextNoHide, DemoTextLookBell, DemoTextLookCloset, DemoTextLookDoor
    dw DemoTextLookKey, DemoTextNoChase, DemoTextNoBook, DemoTextChaseStart
    dw DemoTextRecovered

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
    ld de, DEMO_ROW_WIDTH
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
    REPT DEMO_ROW_WIDTH
        ld a, [hli]
        ld [de], a
        inc de
    ENDR
    ld a, e
    add 32-DEMO_ROW_WIDTH
    ld e, a
    jr nc, .nextRow
    inc d
.nextRow:
    dec b
    jp nz, CopyRows
    ret

INCLUDE "prototype.inc"
