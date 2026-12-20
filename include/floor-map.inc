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
    ret

; Table of 16-bit pointers, indexed by A.
FloorTableEntry:
    add a
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ret

FloorCompose:
    ld a,[wMapRegion]
    ld hl,DemoFloorTitles
    call FloorTableEntry
    ld de,wImage
    ld bc,DEMO_ROW_WIDTH*2
    call CopyRAM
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
    ld bc,DEMO_ROW_WIDTH*2
    call CopyRAM
    ld hl,wFloorPlayerX
    ld de,wFloorOAM
    call .coords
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
    ld a,DEMO_FLOOR_CURSOR
    ld [de],a
    inc de
    xor a
    ld [de],a
    ret
.coords:
    ; Hardware OAM origin is 8/16 pixels offscreen. The frame starts
    ; one pixel before the cell on both axes.
    ld a,[hli]
    call .scale
    ld c,a
    ld a,[wFloorLeft]
    add c
    add 7
    ld b,a
    ld a,[hl]
    call .scale
    ld c,a
    ld a,[wFloorTop]
    add c
    add 15
    ld [de],a
    inc de
    ld a,b
    ld [de],a
    inc de
    ret
.scale:
    and a
    ret z
    push bc
    ld c,a
    ld a,[wFloorStep]
    ld b,a
    xor a
.times:
    add b
    dec c
    jr nz,.times
    pop bc
    ret
