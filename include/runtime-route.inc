; Runtime shortest paths on the chapter's undirected, unit-cost graph.
; Distances are explored backwards from the destination with a FIFO.
; Selecting the first N/E/S/W neighbor one step nearer reproduces the
; original forward BFS tie-break precisely. Two goal caches each have a
; bounded queue. No ROM route matrix.
SECTION "Runtime pursuit scratch", WRAM0
wRouteRegion0:: ds 1
wRouteGoal0:: ds 1
wRouteRegion1:: ds 1
wRouteGoal1:: ds 1
wRouteReplace:: ds 1
wRoutePage:: ds 1
wRouteFrom:: ds 1
wRouteTarget:: ds 1
wRouteLimit:: ds 1
wRouteHead:: ds 1
wRouteTail:: ds 1
wRouteBudget:: ds 1

; Shrinking chapter arrays to their actual 104 local IDs frees these
; pages without encroaching on the downward-growing hardware stack.
SECTION "Runtime pursuit cache 0", WRAMX[$dd00], BANK[1]
wRouteDistances0:: ds DEMO_CELL_COUNT
wRouteQueue0:: ds 96
wRouteSavedHead0:: ds 1
wRouteSavedTail0:: ds 1
ASSERT HIGH(wRouteQueue0) == HIGH(wRouteSavedTail0)

SECTION "Runtime pursuit cache 1", WRAMX[$de00], BANK[1]
wRouteDistances1:: ds DEMO_CELL_COUNT
wRouteQueue1:: ds 96
wRouteSavedHead1:: ds 1
wRouteSavedTail1:: ds 1
ASSERT LOW(wRouteQueue0) == LOW(wRouteQueue1) && LOW(wRouteSavedHead0) == LOW(wRouteSavedHead1)
ASSERT MapOverlayEnd <= wRouteDistances0

SECTION "Runtime pursuit BFS", ROMX
RouteNext:
    ld c,$ff
    call RouteFind
    cp $ff
    ret z
    and a
    jr nz,.neighbor
    ld a,[wRouteFrom]
    ret
.neighbor:
    dec a
    ld b,a
    ld a,[wRouteFrom]
    call RouteNeighborPtr
    ld a,[wRoutePage]
    ld d,a
    ld c,4
.scan:
    ld a,[hli]
    cp $ff
    jr z,.skip
    ld e,a
    ld a,[de]
    cp b
    jr nz,.skip
    ld a,e
    ret
.skip:
    dec c
    jr nz,.scan
    ld a,$ff
    ret

; A = local cell, HL = 4 movement neighbors (N,E,S,W).
RouteNeighborPtr:
    ASSERT LOW(MapNeighbors) == 0
    add a
    add a
    ld l,a
    ld h,HIGH(MapNeighbors)
    ret nc
    inc h
    ret

; B = next distance, C = tail index, D = cache page, HL = map edges.
; The queue lives in the same page as its cache.
MACRO ROUTE_EDGE
    ld a,[hli]
    cp $ff
    jr z,.skip\@
    ld e,a
    ld a,[de]
    inc a
    jr nz,.skip\@
    ld a,b
    ld [de],a
    push hl
    ld h,d
    ld l,c
    ld a,e
    ld [hl],a
    inc c
    pop hl
.skip\@:
ENDM

; A = origin, B = destination, C = inclusive distance limit (FF for full).
; Return shortest distance, or FF for unreachable/beyond the limit.
RouteFind:
    ld d,$ff
RouteFindBudget:
    ld [wRouteFrom],a
    ld a,d
    ld [wRouteBudget],a
    ld a,[wRouteFrom]
    cp DEMO_CELL_COUNT
    jr nc,.invalid
    ld a,b
    ld [wRouteTarget],a
    cp DEMO_CELL_COUNT
    jr nc,.invalid
    ld a,c
    ld [wRouteLimit],a

    ; The two small caches are associated with region + destination.
    ; The loaded chapter is immutable, including the movement graph.
    ld a,[wMapRegion]
    ld hl,wRouteRegion0
    cp [hl]
    jr nz,.slot1
    inc hl
    ld a,b
    cp [hl]
    jr z,.cached0
.slot1:
    ld a,[wMapRegion]
    ld hl,wRouteRegion1
    cp [hl]
    jr nz,.replace
    inc hl
    ld a,b
    cp [hl]
    jr z,.cached1
.replace:
    ld a,[wRouteReplace]
    xor 1
    ld [wRouteReplace],a
    and a
    jr z,.new0
.new1:
    ld hl,wRouteRegion1
    ld a,HIGH(wRouteDistances1)
    jr .tag
.new0:
    ld hl,wRouteRegion0
    ld a,HIGH(wRouteDistances0)
.tag:
    ld [wRoutePage],a
    ld a,[wMapRegion]
    ld [hli],a
    ld a,[wRouteTarget]
    ld [hl],a
    jr .seed
.cached0:
    ld a,HIGH(wRouteDistances0)
    jr .cached
.cached1:
    ld a,HIGH(wRouteDistances1)
.cached:
    ld [wRoutePage],a
    ld h,a
    ld a,[wRouteFrom]
    ld l,a
    ld a,[hl]
    cp $ff
    jr nz,.hitCache
    ld l,LOW(wRouteSavedHead0)
    ld a,[hli]
    ld [wRouteHead],a
    ld a,[hl]
    ld [wRouteTail],a
    jp .next
.hitCache:
    jp .limitResult
.invalid:
    ld a,$ff
    ret

.seed:
    ; Initialize the distance page, then seed the queue with the goal.
    ld a,[wRoutePage]
    ld h,a
    ld l,0
    ld b,DEMO_CELL_COUNT
    ld a,$ff
.clear:
    ld [hli],a
    dec b
    jr nz,.clear
    ld a,[wRouteTarget]
    ld l,a
    ld [hl],0
    ld l,LOW(wRouteQueue0)
    ld [hl],a
    ld a,LOW(wRouteQueue0)+1
    ld [wRouteTail],a
    ld a,LOW(wRouteQueue0)
    ld [wRouteHead],a
    ld a,[wRouteTarget]
    ld b,a
    ld a,[wRouteFrom]
    cp b
    jr nz,.next
    xor a
    jp .saveResult
.next:
    ld a,[wRouteHead]
    ld l,a
    ld a,[wRouteTail]
    cp l
    jp z,.notFound
    ld a,[wRoutePage]
    ld h,a
    ld a,[hl]  ; head cell
    ld e,a
    ld l,a
    ld a,[hl]  ; current distance
    ld b,a
    ld a,[wRouteLimit]
    cp b
    jp z,.notFound ; do not consume this frontier; a later search can resume
    ld hl,wRouteHead
    inc [hl]
    inc b
    ld a,e
    call RouteNeighborPtr
    ld a,[wRoutePage]
    ld d,a
    ld a,[wRouteTail]
    ld c,a
    REPT 4
      ROUTE_EDGE
    ENDR
    ld a,c
    ld [wRouteTail],a
    ld a,[wRouteFrom]
    ld e,a
    ld a,[de]
    cp $ff
    jr nz,.saveResult
    ld hl,wRouteBudget
    dec [hl]
    jp nz,.next
.notFound:
    ld a,$ff
.saveResult:
    push af
    ld a,[wRoutePage]
    ld h,a
    ld l,LOW(wRouteSavedHead0)
    ld a,[wRouteHead]
    ld [hli],a
    ld a,[wRouteTail]
    ld [hl],a
    pop af
.limitResult:
    ld b,a
    ld a,[wRouteLimit]
    cp b
    ld a,b
    ret nc
    ld a,$ff
    ret
