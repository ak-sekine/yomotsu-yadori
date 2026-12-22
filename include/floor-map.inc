; Included in the same ROM bank as the maps and their label rows.
FloorInit:
    ld a,[wMapRegion]
    ld b,a
    add a
    add a
    add b
    ld hl,DemoFloorDescriptions
    call OffsetHL
    ld de,wFloorWidth
    ld bc,5
    call CopyRAM
    ld a,[wMapRegion]
    ld hl,DemoFloorPositions
    call FloorTableEntry
    ld a,[wLocation]
    add a
    call OffsetHL
    ld a,[hli]
    ld [wFloorPlayerX],a
    ld [wFloorX],a
    ld a,[hl]
    ld [wFloorPlayerY],a
    ld [wFloorY],a
    ; Center the current location on open; cursor movement thereafter
    ; only pans when it would leave the visible window.
    ld hl,wFloorPlayerX
    ld a,[wFloorWidth]
    ld b,DEMO_FLOOR_COLS
    call FloorCenteredScroll
    ld [wFloorScrollX],a
    inc hl
    ld a,[wFloorHeight]
    ld b,DEMO_FLOOR_ROWS
    call FloorCenteredScroll
    ld [wFloorScrollY],a
    ret

; A = map length, B = visible length, [HL] = player coordinate.
; Return clamp(player - floor(visible/2), 0, map length - visible).
FloorCenteredScroll:
    sub b
    jr c,.zero
    ld c,a
    srl b
    ld a,[hl]
    sub b
    jr c,.zero
    cp c
    ret c
    ld a,c
    ret
.zero:
    xor a
    ret

; Table of 16-bit pointers, indexed by A.
FloorTableEntry:
    add a
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ret

; Keep the selected grid square visible before picking its
; pre-rendered background. Each possible edge scroll is one 8px cell.
FloorView:
    ld hl,wFloorScrollX
    ld a,[wFloorX]
    ld b,DEMO_FLOOR_COLS
    call .follow
    inc hl
    ld a,[wFloorY]
    ld b,DEMO_FLOOR_ROWS
    call .follow
    ld a,[wMapRegion]
    ld hl,DemoFloorViewBases
    call FloorTableEntry
    ld a,[wFloorScrollY]
    ld b,a
    ld a,[wFloorSpanX]
    ld c,a
    ld a,[wFloorScrollX]
    inc b
    jr .nextRow
.row:
    add c
.nextRow:
    dec b
    jr nz,.row
    jp OffsetHL
.follow:
    ld c,a
    cp [hl]
    jr c,.set
    sub [hl]
    cp b
    ret c
    dec b
    ld a,c
    sub b
.set:
    ld [hl],a
    ret

FloorCompose:
    ld a,[wMapRegion]
    ld hl,DemoFloorTitles
    call FloorTableEntry
    ; Keep the background's fixed north mark in column 18.
    ld de,wImage
    ld b,18
    call BlankTextTiles
    ld de,wImage+DEMO_ROW_WIDTH
    ld b,18
    call BlankTextTiles
    ld de,wImage+DEMO_ROW_WIDTH+1
    call ComposeTextRow
    ld a,[wMapRegion]
    ld hl,DemoFloorCells
    call FloorTableEntry
    ld a,[wFloorWidth]
    ld e,a
    ld d,0
    ld a,[wFloorY]
    and a
    jr z,.column
.row:
    add hl,de
    dec a
    jr nz,.row
.column:
    ld a,[wFloorX]
    call OffsetHL
    ld a,[hl]
    ld [wFloorName],a
    ld hl,DemoFloorNames
    call FloorTableEntry
    ld de,wImage+DEMO_ROW_WIDTH*16
    ld b,DEMO_ROW_WIDTH*2
    call BlankTextTiles
    ld de,wImage+DEMO_ROW_WIDTH*17+1
    call ComposeTextRow
    ld hl,wFloorPlayerX
    ld de,wFloorOAM
    call .coords
    jr nc,.playerVisible
    ld a,0
    ld [de],a
.playerVisible:
    ld de,wFloorOAM+2
    ld a,[wMapRegion]
    ld hl,DemoRegionTurns
    call OffsetHL
    ld a,[wFacing]
    add [hl]
    and 3
    ld hl,DemoFloorArrows
    call OffsetHL
    ld a,[hl]
    ld [de],a
    inc de
    xor a
    ld [de],a
    inc de
    ld hl,wFloorX
    call .coords
    ; Offset right/bottom corners by 9px to keep the same clearance
    ; outside the grid lines, including the shared right/bottom edges.
    ld a,[wFloorOAM+4]
    sub 4
    ld b,a
    ld a,[wFloorOAM+5]
    sub 4
    ld c,a
    ld de,wFloorOAM+4
    ld h,0
    call .corner
    ld a,c
    add 9
    ld c,a
    ld h,$20 ; horizontal flip
    call .corner
    ld a,b
    add 9
    ld b,a
    ; Store bottom-left before bottom-right, matching cursor test order.
    ld a,c
    sub 9
    ld c,a
    ld h,$40
    call .corner
    ld a,c
    add 9
    ld c,a
    ld h,$60
.corner:
    ld a,b
    ld [de],a
    inc de
    ld a,c
    ld [de],a
    inc de
    ld a,DEMO_FLOOR_CURSOR
    ld [de],a
    inc de
    ld a,h
    ld [de],a
    inc de
    ret
.coords:
    ld a,[wFloorScrollX]
    ld c,a
    ld a,[hli]
    sub c
    ret c
    cp DEMO_FLOOR_COLS
    jr nc,.out
    add a
    add a
    add a
    ld c,a
    ld a,[wFloorLeft]
    add c
    add 8
    ld b,a
    ld a,[wFloorScrollY]
    ld c,a
    ld a,[hl]
    sub c
    ret c
    cp DEMO_FLOOR_ROWS
    jr nc,.out
    add a
    add a
    add a
    ld c,a
    ld a,[wFloorTop]
    add c
    add 16
    ld [de],a
    inc de
    ld a,b
    ld [de],a
    and a
    ret
.out:
    scf
    ret
