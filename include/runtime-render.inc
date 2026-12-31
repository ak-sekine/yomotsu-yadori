; Map-driven rendering: visit grid cells through visible angular intervals.
; The three forward/side edges split each interval using preprojected cuts.
; Visible wall spans select reusable tile strips, including corner joins.
; No per-pixel ray or full pose is stored. Rooms use four closed sight edges.
; All helpers execute in ROM0 so switching projection banks is safe.

BeginRuntimeScene:
    xor a
    ld [wRuntimeCount],a
    ld [wRuntimeError],a
    ld [wRuntimeGroup],a
    ld [wCellJobCount],a
    ld [wCellSpanCount],a
    ld [wDecodedTiles],a
    ld [wUploadedTiles],a
    ld hl,wRuntimeTileHash
    ld b,0 ; 256 entries
.clearHash:
    ld [hli],a
    dec b
    jr nz,.clearHash
    ld a,1
    ld [wDecodeDone],a
    ld a,128
    ld [wUploadLeft],a
    ld hl,wDecodedArt
    ld a,l
    ld [wUploadSource],a
    ld a,h
    ld [wUploadSource+1],a
    ld a,[wLocation]
    ld [wRuntimeOrigin],a
    ld a,[wFacing]
    ld [wRuntimeFacing],a
    ld a,[wMapRegion]
    ld [wRuntimeRegion],a
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    call RuntimeFloorAxis
    ld a,[wRuntimeOrigin]
    ld [wCellJobLocal],a
    xor a
    ld [wCellJobGeo],a
    ld b,a
    ld c,160
    ld a,$ff
    call RuntimePushJob
    ld a,1
    ld [wRuntimePending],a
    ret

RuntimeTick:
    ld a,[wRuntimePending]
    and a
    ret z
    ld b,a
    ld a,[wRuntimeRegion]
    ld c,a
    ld a,[wMapRegion]
    cp c
    jp nz,.abort
    ld a,[wRuntimeOrigin]
    ld c,a
    ld a,[wLocation]
    cp c
    jp nz,.abort
    ld a,[wRuntimeFacing]
    ld c,a
    ld a,[wFacing]
    cp c
    jp nz,.abort
    ld a,[wFloorOpen]
    and a
    jp nz,.abort
    ld a,[wState]
    and a
    jr z,.live
    cp ST_CHASE
    jr z,.live
    cp ST_INTRO
    jp nz,.abort
.live:
    ldh a,[rLY]
    ld [wRuntimeLastLY],a
    ld a,b
    cp 3
    jp z,.finish
    ; Render only during a bounded visible-period slice. The line budget
    ; leaves time for the next input/AI tick even for complex strips.
    call RuntimeTimeLeft
    ret nc
    ld a,b
    cp 1
    jr nz,.columns
    ld a,24
.cells:
    push af
    call RuntimeCellStep
    ld a,[wCellJobCount]
    and a
    jr z,.cellsDone
    pop af
    dec a
    jr z,.yield
    ld b,a
    call RuntimeTimeLeft
    ld a,b
    jr c,.cells
.yield:
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret
.cellsDone:
    pop af
    ld a,2
    ld [wRuntimePending],a
    call RuntimeTimeLeft
    jr nc,.yield
.columns:
    ld a,4
.group:
    push af
    call RuntimeWallGroup
    call RuntimeGroupTiles
    ld a,[wRuntimeCount]
    ld [wDecodedTiles],a
    ld hl,wRuntimeGroup
    inc [hl]
    ld a,[hl]
    cp 20
    jr z,.complete
    pop af
    dec a
    jr z,.yield
    ld b,a
    call RuntimeTimeLeft
    ld a,b
    jr c,.group
    jr .yield
.complete:
    pop af
    ; Compose the text and HUD at the beginning of the next game tick.
    ; This keeps the final group from straddling another VBlank.
    ld a,3
    ld [wRuntimePending],a
    jr .yield
.finish:
    xor a
    ld [wRuntimePending],a
    jp BuildImage.finishRuntime
.abort:
    xor a
    ld [wRuntimePending],a
    ld [wUploadLeft],a
    ; The scratch map may contain part of the interrupted pose.  Force a
    ; fresh render even if the player immediately turns back to the last
    ; visible pose.
    dec a
    ld [wViewActive],a
    ld [wViewActive+1],a
    ; Pending art used the inactive addressing block; no map was swapped.
    ld a,[wImageTileMode]
    xor LCDCF_BG8000
    ld [wImageTileMode],a
    ld a,DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ld [wDrawRow],a
    ld a,1
    ld [wDirty],a
    ld [MBC5_ROM_BANK_LO],a
    ret

RuntimeTimeLeft:
    ldh a,[rLY]
    ld c,a
    ld a,[wRuntimeLastLY]
    ld d,a
    ld a,c
    ld [wRuntimeLastLY],a
    ld a,d
    cp 144
    jr nc,.window
    ld a,c
    cp 144
    jr nc,.stop
    cp d
    jr c,.stop
.window:
    ld a,c
    cp 48
    ret c
    cp 144
    ccf
    ret
.stop:
    and a
    ret

; A=index, HL=three-byte pointer table. Return selected bank C and address HL.
RuntimeBankPtr:
    push hl
    ld l,a
    ld h,0
    ld d,h
    ld e,l
    add hl,hl
    add hl,de
    pop de
    add hl,de
    ld a,[hli]
    ld c,a
    ld [MBC5_ROM_BANK_LO],a
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ret

RuntimeFloorAxis:
    ld a,[wRuntimeOrigin]
    ld hl,MapViewStyle
    call OffsetHL
    ld a,[hl]
    and a
    jr z,.corridor
    ld [wRuntimeAxis],a
    ret
.corridor:
    call FrontCreakTile
    jr nz,.normalCorridor
    ld a,5 ; only the four central strip columns use this variant
    ld [wRuntimeAxis],a
    ret
.normalCorridor:
    ld a,[wRuntimeOrigin]
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld de,MapSightNeighbors
    add hl,de
    ld b,0
    ld a,[hli]
    cp $ff
    jr z,.east
    set 0,b
.east:
    ld a,[hli]
    cp $ff
    jr z,.south
    set 1,b
.south:
    ld a,[hli]
    cp $ff
    jr z,.west
    set 0,b
.west:
    ld a,[hl]
    cp $ff
    jr z,.axis
    set 1,b
.axis:
    xor a
    ld [wRuntimeAxis],a
    ld a,b
    cp 1
    jr z,.vertical
    cp 2
    ret nz
    ld a,[wRuntimeFacing]
    and 1
    xor 1
    ld [wRuntimeAxis],a
    ret
.vertical:
    ld a,[wRuntimeFacing]
    and 1
    ld [wRuntimeAxis],a
    ret

 ; Geometry table: left/right cuts, left/front/right neighbor geometry, far flag.
RuntimeCellGeometry:
    ld l,a
    ld h,0
    ld e,a
    ld d,0
    add hl,hl
    add hl,de
    add hl,hl
    ld de,DemoCellGeometry
    add hl,de
    ret

; A = job index, returns HL. 5 bytes per job.
RuntimeJobPointer:
    ld l,a
    ld h,0
    ld e,a
    ld d,0
    add hl,hl
    add hl,hl
    add hl,de
    ld de,wCellJobs
    add hl,de
    ret

; Push non-empty interval [B,C), relative edge A (FF = split cell).
RuntimePushJob:
    ld [wCellPushEdge],a
    ld a,b
    cp c
    ret nc
    ld a,[wCellJobCount]
    cp 32
    jr nc,RuntimeCellOverflow
    push af
    inc a
    ld [wCellJobCount],a
    pop af
    call RuntimeJobPointer
    ld a,[wCellJobLocal]
    ld [hli],a
    ld a,[wCellJobGeo]
    ld [hli],a
    ld [hl],b
    inc hl
    ld [hl],c
    inc hl
    ld a,[wCellPushEdge]
    ld [hl],a
    ret

RuntimeCellOverflow:
    ld a,1
    ld [wRuntimeError],a
    xor a
    ld [wCellJobCount],a
    ret

RuntimeCellStep:
    ld hl,wCellJobCount
    ld a,[hl]
    and a
    ret z
    dec a
    ld [hl],a
    call RuntimeJobPointer
    ld de,wCellJob
    ld bc,5
    call CopyRAM
    ld a,[wCellJobEdge]
    cp $ff
    jp z,.split
    ; Resolve the actual map boundary once for the entire interval.
    ld b,a
    ld a,[wRuntimeFacing]
    add b
    and 3
    ld b,a
    ld a,[wCellJobLocal]
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld a,b
    call OffsetHL
    push hl
    ld de,MapSightNeighbors
    add hl,de
    ld a,[hl]
    cp $ff
    jr z,.hit
    ld [wCellJobLocal],a
    pop hl
    ld a,[wCellJobGeo]
    call RuntimeCellGeometry
    inc hl
    inc hl
    ld a,[wCellJobEdge]
    cp 3
    jr z,.nextGeo
    inc hl
    and a
    jr z,.nextGeo
    inc hl
.nextGeo:
    ld a,[hl]
    cp $ff
    jp z,RuntimeCellOverflow
    ld [wCellJobGeo],a
    ld a,[wCellJobLo]
    ld b,a
    ld a,[wCellJobHi]
    ld c,a
    ld a,$ff
    jp RuntimePushJob
.hit:
    pop hl
    ld a,l
    and 1
    ld c,a
    srl h
    rr l
    ld de,MapWallKinds
    add hl,de
    ld a,[hl]
    bit 0,c
    jr z,.kind
    swap a
.kind:
    and $0f
    ld b,a
    ld a,[wCellJobGeo]
    call RuntimeCellGeometry
    ld de,5
    add hl,de
    ld a,[hl]
    and a
    jr z,.nearKind
    ld hl,DemoFarDoorKinds
    ld a,b
    call OffsetHL
    ld b,[hl]
.nearKind:
    ld a,[wCellSpanCount]
    cp 32
    jp nc,RuntimeCellOverflow
    ld l,a
    ld h,0
    ld e,a
    ld d,0
    add hl,hl
    add hl,de
    ld de,wCellSpans
    add hl,de
    ld a,[wCellJobHi]
    ld [hli],a
    ; Pack the three actually visible faces: front=0,right=1,left=2.
    ; This supports up to 85 geometry nodes in a one-byte span key.
    ld a,[wCellJobGeo]
    ld c,a
    add a
    add c
    ld c,a
    ld a,[wCellJobEdge]
    cp 3
    jr nz,.face
    dec a
.face:
    add c
    ld [hli],a
    ld [hl],b
    ld hl,wCellSpanCount
    inc [hl]
    ret
.split:
    ld a,[wCellJobGeo]
    call RuntimeCellGeometry
    ld a,[hli]
    ld [wCellCutLeft],a
    ld a,[hl]
    ld [wCellCutRight],a
    ; LIFO: push right, front, left, so wall spans are emitted left to right.
    ld a,[wCellJobLo]
    ld b,a
    ld a,[wCellCutRight]
    cp b
    jr c,.rightLo
    ld b,a
.rightLo:
    ld a,[wCellJobHi]
    ld c,a
    ld a,1
    call RuntimePushJob
    ld a,[wCellJobLo]
    ld b,a
    ld a,[wCellCutLeft]
    cp b
    jr c,.frontLo
    ld b,a
.frontLo:
    ld a,[wCellJobHi]
    ld c,a
    ld a,[wCellCutRight]
    cp c
    jr nc,.frontHi
    ld c,a
.frontHi:
    xor a
    call RuntimePushJob
    ld a,[wCellJobHi]
    ld c,a
    ld a,[wCellCutLeft]
    cp c
    jr nc,.leftHi
    ld c,a
.leftHi:
    ld a,[wCellJobLo]
    ld b,a
    ld a,3
    jp RuntimePushJob

 ; Hash one byte of a clipped wall run. B,C,D are the hash state.
RuntimeHashByte:
    ld e,a
    ld a,b
    rlca
    xor e
    ld b,a
    add c
    ld c,a
    ld a,d
    REPT 3
      rlca
    ENDR
    xor c
    xor e
    ld d,a
    ret

RuntimeWallGroup:
    ld a,[wRuntimeGroup]
    add a
    add a
    add a
    ld b,a
    and a
    jr z,.lo
    dec a
.lo:
    ld [wCellHashLo],a
    ld a,b
    add 9
    cp 161
    jr c,.hi
    ld a,160
.hi:
    ld [wCellHashHi],a
    ld b,0
    ld c,0
    ld d,0
    ld a,[wRuntimeAxis]
    cp 5
    jr nz,.style
    ld a,[wRuntimeGroup]
    sub 8
    cp 4
    ld a,5
    jr c,.style
    xor a ; all other floor/wall strips remain the regular style
.style:
    call RuntimeHashByte
    ld hl,wCellSpans
    ld a,[wCellSpanCount]
    and a
    jp z,RuntimeMissing
    ld [wCellHashRemaining],a
.hash:
    ld a,[hli]
    ld e,a
    ld [wCellHashEnd],a
    ld a,[wCellHashLo]
    cp e
    jr nc,.skipSpan
    ld a,[wCellHashHi]
    cp e
    jr c,.end
    ld a,e
.end:
    call RuntimeHashByte
    ld a,[hli]
    call RuntimeHashByte
    ld a,[hli]
    call RuntimeHashByte
    ld a,[wCellHashEnd]
    ld e,a
    ld a,[wCellHashHi]
    cp e
    jr z,.hashDone
    jr c,.hashDone
    jr .more
.skipSpan:
    inc hl
    inc hl
.more:
    ld a,[wCellHashRemaining]
    dec a
    ld [wCellHashRemaining],a
    jr nz,.hash
.hashDone:
    ld a,b
    ld [wRuntimeHash],a
    ld a,c
    ld [wRuntimeHash+1],a
    ld a,d
    ld [wRuntimeHash+2],a
    ld a,[wRuntimeGroup]
    ld hl,DemoGroupPtrs
    call RuntimeBankPtr
    ld a,c
    ld [wRuntimeGroupBank],a
    ; Bucket start/end positions indexed by the high nibble of hash A.
    push hl
    ld a,[wRuntimeHash]
    swap a
    and $0f
    call OffsetHL
    ld a,[hli]
    ld b,a
    ld a,[hl]
    sub b
    ld c,a
    and a
    jr nz,.bucket
    pop hl
    jp RuntimeMissing
.bucket:
    pop hl
    ld de,17
    add hl,de
    push hl
    ld l,b
    ld h,0
    ld d,h
    ld e,l
    add hl,hl
    add hl,hl
    add hl,de
    pop de
    add hl,de
    ld e,c
    ld a,[wRuntimeHash]
    ld b,a
    ld a,[wRuntimeHash+1]
    ld c,a
    ld a,[wRuntimeHash+2]
    ld d,a
.search:
    ld a,[hli]
    cp b
    jr nz,.skip4
    ld a,[hli]
    cp c
    jr nz,.skip3
    ld a,[hli]
    cp d
    jr z,.column
    ld a,2
    jr .skip
.skip3:
    ld a,3
    jr .skip
.skip4:
    ld a,4
.skip:
    call OffsetHL
    dec e
    jr nz,.search
    jp RuntimeMissing
.column:
    ; Two-byte index into shared 16-byte tile-ID columns.
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,h
    srl a
    ld b,a
    ld a,h
    and 1
    ld h,a
    REPT 4
      add hl,hl
    ENDR
    push hl
    ld a,b
    ld hl,DemoColumnBanks
    call OffsetHL
    ld a,[hl]
    ld [MBC5_ROM_BANK_LO],a
    ld [wRuntimeGroupBank],a
    ld a,b
    add a
    ld hl,DemoColumnBases
    call OffsetHL
    ld a,[hli]
    ld d,[hl]
    ld e,a
    pop hl
    add hl,de
    ret

RuntimeMissing:
    ld a,1
    ld [wRuntimeError],a
    ; Invalid runtime component is never expected for a generated map.
    ld hl,RuntimeBlankColumn
    ret
RuntimeBlankColumn:
    REPT 8
      dw $8000 | DEMO_TRANSPARENT_TILE
    ENDR

; HL: eight atlas references, one per tile row at the selected column.
RuntimeGroupTiles:
    xor a
    ld [wRuntimeRow],a
.row:
    ld a,[hli]
    ld e,a
    ld d,[hl]
    inc hl
    push hl
    ld a,[wPopupFlag]
    and a
    jr z,.tile
    ld a,[wRuntimeGroup]
    cp DEMO_POPUP_X
    jr c,.tile
    cp DEMO_POPUP_X+DEMO_POPUP_W
    jr nc,.tile
    ld a,[wRuntimeRow]
    cp DEMO_POPUP_Y
    jr c,.tile
    cp DEMO_POPUP_Y+DEMO_POPUP_H
    jr nc,.tile
    ld a,DEMO_TRANSPARENT_TILE
    jr .store
.tile:
    call RuntimeTile
.store:
    ld c,a
    ld a,[wRuntimeRow]
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,hl
    add hl,de
    ld de,wRuntimeMap
    add hl,de
    ld a,[wRuntimeGroup]
    call OffsetHL
    ld [hl],c
    pop hl
    ld a,[wRuntimeRow]
    inc a
    ld [wRuntimeRow],a
    cp 8
    jr c,.row
    ret

; DE = universal tile ID; A = local tile slot or shared tile.
RuntimeTile:
    bit 7,d
    jr z,.private
    ld a,e
    ret
.private:
    ; Multiply the low byte by an odd factor, then mix the upper
    ; byte. This spreads adjacent atlas IDs and avoids long clusters
    ; when a view contains more than one distant range of tile IDs.
    ld a,e
    add a
    add a
    add e
    add a
    add e ; 11 * low
    ld c,a
    ld a,d
    swap a
    add d ; 17 * high
    xor c
    ld c,a
.search:
    ld hl,wRuntimeTileHash
    ld a,c
    call OffsetHL
    ld a,[hl]
    and a
    jr z,.new
    dec a
    ld b,a
    add a
    ld hl,wRuntimeSeen
    call OffsetHL
    ld a,[hli]
    cp e
    jr nz,.collision
    ld a,[hl]
    cp d
    jr z,.found
.collision:
    inc c ; modulo 256
    jr .search
.found:
    ld a,b
    ret
.new:
    ld a,[wRuntimeCount]
    cp 128
    jr c,.alloc
    ld a,1
    ld [wRuntimeError],a
    ld a,DEMO_TRANSPARENT_TILE
    ret
.alloc:
    inc a
    ld [hl],a
    dec a
    push af
    add a
    ld hl,wRuntimeSeen
    call OffsetHL
    ld [hl],e
    inc hl
    ld [hl],d
    pop af
    push af ; local slot
    inc a
    ld [wRuntimeCount],a
    ld h,d
    ld l,e
    ld a,h
    srl a
    ld b,a ; 512-tile bank chunk
    ld a,h
    and 1
    ld h,a
    REPT 4
      add hl,hl
    ENDR
    push hl
    ld a,b
    ld hl,DemoRuntimeTileBanks
    call OffsetHL
    ld a,[hl]
    ld [MBC5_ROM_BANK_LO],a
    ld a,b
    add a
    ld hl,DemoRuntimeTileBases
    call OffsetHL
    ld a,[hli]
    ld d,[hl]
    ld e,a
    pop hl
    add hl,de
    pop af
    push af
    swap a
    ld b,a
    and $f0
    ld e,a
    ld a,b
    and $0f
    add HIGH(wDecodedArt)
    ld d,a
    ld bc,16
    call CopyRAM
    ld a,[wRuntimeGroupBank]
    ld [MBC5_ROM_BANK_LO],a
    pop af
    ret
