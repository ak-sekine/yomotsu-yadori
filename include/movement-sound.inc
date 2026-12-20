; CH4 plays only real movement; it never sets wActionNoise. BGM uses
; CH1/2 and heartbeat uses CH3. The capture cue takes over CH4.
SECTION "Movement effects", ROM0
PlayTraversalSound: ; B is the destination, wLocation is the source.
    ld hl,MapRoomDoorSound
    ld a,[wLocation]
    call OffsetHL
    ld a,[hl]
    and a
    jr nz,PlayMoveSound
    ld hl,MapRoomDoorSound
    ld a,b
    call OffsetHL
    ld a,[hl]
    and a
    jr nz,PlayMoveSound
    inc a ; no door: one footfall
PlayMoveSound: ; A is 1=footstep, 2=wood, 3=fusuma, 4=wood slider.
    dec a
    add a
    ld hl,.cues
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    jr ReadMoveSound
.cues:
    dw FootstepSound, WoodDoorSound, FusumaSound, WoodSliderSound

MoveSoundTick:
    ld hl,wMoveSoundFrames
    ld a,[hl]
    and a
    ret z
    dec [hl]
    ret nz
    ld a,[wMoveSoundNext]
    ld l,a
    ld a,[wMoveSoundNext+1]
    ld h,a
ReadMoveSound:
    ld a,[hli]
    and a
    jr z,StopMoveSound
    ld [wMoveSoundFrames],a
    ld a,[hli] ; noise clock / divisor; keep the non-tonal 15-bit LFSR
    ldh [rAUD4POLY],a
    ld a,[hli] ; volume envelope
    ldh [rAUD4ENV],a
    ld a,$80
    ldh [rAUD4GO],a
    ld a,l
    ld [wMoveSoundNext],a
    ld a,h
    ld [wMoveSoundNext+1],a
    ret

StopMoveSound:
    ; On a natural end the counter already hit zero, but CH4 can still
    ; be ringing. Only callers that own CH4 or immediately take it over
    ; use this routine.
    xor a
    ld [wMoveSoundFrames],a
    ldh [rAUD4ENV],a
    ret

; Frames, noise period, volume envelope. Short downward footfall;
; latch and creak for a hinged door; diffuse paper and a soft wooden
; stop for a fusuma; more weight on the wooden slider's track.
FootstepSound:
    db 2,$54,$51, 4,$65,$31, 0
WoodDoorSound:
    db 2,$33,$52, 5,$56,$42, 4,$66,$32, 0
FusumaSound:
    db 3,$43,$22, 5,$44,$32, 3,$55,$21, 0
WoodSliderSound:
    db 3,$54,$42, 6,$55,$42, 4,$65,$32, 0
