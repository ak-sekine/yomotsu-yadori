; In bank 1: the frame, single-line text codes and these routines are co-located.
; The normal renderer restores bank 1 before calling either routine.
DrawToolList:
    ld a,[wCursor]
    and $fc
    ld b,a
    ld a,[wToolCount]
    sub b
    cp 5
    jr c,.count
    ; The same down triangle as a continuing message marks more tools.
    ld a,DEMO_TEXT_ARROW_CORNER
    ld [wImage+DEMO_VIEW_SIZE+DEMO_TEXT_SIZE-1],a
    ld a,4
.count:
    push af
    ld a,b
    ld hl,wToolList
    call OffsetHL
    ld de,wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS+2)+1
.row:
    ld a,[hli]
    push hl
    push de
    dec a
    add a
    ld hl,DemoToolRows
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    call ComposeTextRow
    pop hl
    ld de,DEMO_ROW_WIDTH*2
    add hl,de
    ld d,h
    ld e,l
    pop hl
    pop af
    dec a
    ret z
    push af
    jr .row

DrawNoiseNotice:
    ld a,[wNoiseNotice]
    and a
    ret z
    ld a,[wState]
    cp ST_HIDE+1
    ret nc
    ; Use the bottom strip of the illustration, outside the inspection
    ; popup, compass, stamina gauge and crystal. Preserve the whole text panel.
    ld hl,DemoNoiseNotice
    ld de,wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS-1)
    ld bc,DEMO_NOISE_NOTICE_WIDTH
    jp CopyRAM

DrawSpottedWarning:
    ld a,[wState]
    cp ST_CHASE
    ret nz
    ld a,[wGhostWarn]
    and a
    jr nz,.renderWarning
    ld a,[wGhostCount]
    cp 2
    ret nz
    ld a,[wGhostWarn2]
    and a
    ret z
.renderWarning:
    ; Right-align the warning just to the left of the crystal.
    ; If a noise notice is also visible, stack the warning one row
    ; higher so neither message replaces the other or the text panel.
    ld de,wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS-1)+DEMO_ROW_WIDTH-3-DEMO_SPOTTED_NOTICE_WIDTH
    ld a,[wNoiseNotice]
    and a
    jr z,.render
    ld de,wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS-2)+DEMO_ROW_WIDTH-3-DEMO_SPOTTED_NOTICE_WIDTH
.render:
    ld hl,DemoSpottedNotice
    ld bc,DEMO_SPOTTED_NOTICE_WIDTH
    jp CopyRAM

DrawCompass:
    ld a,[wState]
    cp ST_CHASE
    jr z,.draw
    cp ST_HIDE
    jr z,.draw
    cp ST_EXPLORE
    ret nz
.draw:
    ; Navigation/visibility use each building's local drawing grid.
    ; The compass reports that grid's orientation in the whole inn.
    ld a,[wMapRegion]
    ld hl,DemoRegionTurns
    call OffsetHL
    ld a,[wFacing]
    add [hl]
    and 3
    add a
    add a
    ld hl,DemoCompass
    call OffsetHL
    ld de,wImage+DEMO_ROW_WIDTH-3
    ld bc,3
    jp CopyRAM


DrawSpirit:
    ld a,[wGhostMode]
    and a
    ret z
    ld a,[wState]
    cp ST_EXPLORE
    jr z,.visible
    cp ST_CHASE
    ret nz
.visible:
    call RoomExitDirection
    ret nz
    ld a,[wFacing]
    ld e,a
    ld d,1
    ld a,[wLocation]
.ray:
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld bc,MapSightNeighbors
    add hl,bc
    ld a,e
    call OffsetHL
    ld a,[hl]
    cp $ff
    ret z ; walls, closed doors/fusuma and map exits block vision
    ld b,a
    call GhostAtCell
    jr z,.found
    inc d
    ld a,d
    cp DEMO_SPIRIT_RANGE+1
    ret nc
    ld a,b
    jr .ray
.found:
    ; GhostAtCell preserves B (the visible cell) and D/E (depth/heading).
    ; Select the facing of the actual visible ghost, then make it relative
    ; to the camera: 0 back, 1 right, 2 front, 3 left.
    ld a,[wGhostMode]
    and a
    jr z,.secondFacing
    ld a,[wEnemy]
    cp b
    jr nz,.secondFacing
    ld a,[wGhostFacing]
    jr .relative
.secondFacing:
    ld a,[wGhostFacing2]
.relative:
    sub e
    and 3
    ld b,a
    dec d
    ld a,d
    add a
    add a
    add b
    inc a ; zero is the hidden pose
    ld [wSpiritDepth],a
    ret


DrawStamina:
    ld a,[wState]
    cp ST_EXPLORE
    jr z,.visible
    cp ST_CHASE
    jr z,.visible
    cp ST_HIDE
    ret nz
.visible:
    ld hl,DemoStaminaRows
    ld de,STAMINA_HUD_WIDTH
    ld a,[wStamina]
.offset:
    and a
    jr z,.copy
    add hl,de
    dec a
    jr .offset
.copy:
    ld de,wImage
    ld bc,STAMINA_HUD_WIDTH
    jp CopyRAM

; The normal game loop and BuildImage restore bank 1 before these calls.
; Only the immediate visible floor tile is eligible; a door blocks it.
FrontCreakTile:
    call PoseIndex
    ld de,MapSightNeighbors
    add hl,de
    ld a,[hl]
    cp $ff
    jr z,.none
    ld hl,MapRoomDoorSound
    call OffsetHL
    ld a,[hl]
.none:
    cp 5
    ret

InspectCreakFloor:
    xor a
    ld [wMenu],a
    ld [wActionNoise],a
    inc a
    ld [wCreakReady],a
    ld hl,DemoTextCreakFloor
    jp ShowHint

ClearPreparedFloor:
    ld a,[wCreakReady]
    and a
    ret z
    xor a
    ld [wCreakReady],a
    ld [wHint],a
    ld [wHint+1],a
    ret
