; CH4 plays real movement and heartbeat, never setting wActionNoise.
; Heartbeat takes priority for six frames per strike. Pending movement
; resumes in the gap. Capture takes over CH4 after both are stopped.
SECTION "Movement effects", ROM0
PlayTraversalSound: ; B is the destination, wLocation is the source.
    ld hl,MapRoomDoorSound
    ld a,[wLocation]
    call OffsetHL
    ld a,[hl]
    cp 5 ; a creaky board only sounds on entry, not departure
    jr z,.destination
    and a
    jr nz,PlayMoveSound
.destination:
    ld hl,MapRoomDoorSound
    ld a,b
    call OffsetHL
    ld a,[hl]
    cp 5
    jr z,.creak
    and a
    jr nz,PlayMoveSound
    inc a ; no door: one footfall
    jr PlayMoveSound
.creak:
    ld a,[wCreakReady]
    and a
    ld a,1 ; a carefully inspected board is crossed with a normal footstep
    jr nz,PlayMoveSound
    ld a,NOISE_NOTICE_FRAMES
    ld [wNoiseNotice],a ; announce the actual noise even if unheard
    ld a,4
    ld [wActionNoise],a ; reliably heard in range, corridor target
    inc a
PlayMoveSound: ; A is 1=footstep, 2=wood, 3=fusuma, 4=wood slider, 5=creak.
    dec a
    add a
    ld hl,.cues
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ; Queue the newest movement if a heartbeat is currently sounding.
    ld a,[wHeartSoundFrames]
    and a
    jr z,ReadMoveSound
    ld a,l
    ld [wMoveSoundNext],a
    ld a,h
    ld [wMoveSoundNext+1],a
    xor a
    ld [wMoveSoundFrames],a
    inc a
    ld [wMoveSoundPending],a
    ret
.cues:
    dw FootstepSound, WoodDoorSound, FusumaSound, WoodSliderSound, CreakFloorSound

MoveSoundTick:
    ld hl,wHeartSoundFrames
    ld a,[hl]
    and a
    jr z,.movement
    dec [hl]
    ret nz
    ld a,[wHeartSoundNext]
    ld l,a
    ld a,[wHeartSoundNext+1]
    ld h,a
    jr ReadHeartSound
.movement:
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
    xor a
    ld [wMoveSoundPending],a
    ld a,[hli]
    and a
    jr z,StopMoveSound
    ld [wMoveSoundFrames],a
    call TriggerNoiseCue
    ld a,l
    ld [wMoveSoundNext],a
    ld a,h
    ld [wMoveSoundNext+1],a
    ret

StopMoveSound:
    xor a
    ld [wMoveSoundFrames],a
    ld [wMoveSoundPending],a
    ld a,[wHeartSoundFrames]
    and a
    ret nz ; heartbeat owns CH4
    ldh [rAUD4ENV],a
    ret

HeartbeatFirst:
    ld hl,OriginalFootstepSound
    jr StartHeartSound
HeartbeatSecond:
    ld hl,SecondHeartSound
StartHeartSound:
    ; Suspend the current movement segment and restart it in the gap.
    push hl
    ld a,[wMoveSoundFrames]
    and a
    jr z,.ready
    xor a
    ld [wMoveSoundFrames],a
    inc a
    ld [wMoveSoundPending],a
    ld a,[wMoveSoundNext]
    ld l,a
    ld a,[wMoveSoundNext+1]
    ld h,a
    dec hl
    dec hl
    dec hl
    ld a,l
    ld [wMoveSoundNext],a
    ld a,h
    ld [wMoveSoundNext+1],a
.ready:
    pop hl
ReadHeartSound:
    ld a,[hli]
    and a
    jr z,HeartSoundDone
    ld [wHeartSoundFrames],a
    call TriggerNoiseCue
    ld a,l
    ld [wHeartSoundNext],a
    ld a,h
    ld [wHeartSoundNext+1],a
    ret

StopHeartbeat:
    ld a,[wHeartSoundFrames]
    and a
    ret z ; do not cut an unrelated movement or capture cue
HeartSoundDone:
    xor a
    ld [wHeartSoundFrames],a
    ldh [rAUD4ENV],a
    ld a,[wMoveSoundPending]
    and a
    ret z
    ld a,[wMoveSoundNext]
    ld l,a
    ld a,[wMoveSoundNext+1]
    ld h,a
    jp ReadMoveSound

TriggerNoiseCue:
    ld a,[hli] ; noise clock/divisor, 15-bit LFSR
    ldh [rAUD4POLY],a
    ld a,[hli] ; envelope
    ldh [rAUD4ENV],a
    ld a,$80
    ldh [rAUD4GO],a
    ret

; Frames, noise period, volume envelope. Short downward footfall;
; latch and creak for a hinged door; diffuse paper and a soft wooden
; stop for a fusuma; more weight on the wooden slider's track.
FootstepSound:
    db 2,$34,$61, 2,$44,$31, 0
OriginalFootstepSound:
    db 2,$54,$a1, 4,$65,$61, 0
SecondHeartSound:
    db 2,$54,$81, 4,$65,$51, 0
WoodDoorSound:
    db 2,$33,$a2, 5,$56,$82, 4,$66,$62, 0
FusumaSound:
    db 3,$43,$52, 5,$44,$72, 3,$55,$51, 0
WoodSliderSound:
    db 3,$54,$92, 6,$55,$92, 4,$65,$72, 0

; A sharp board crack, then a short low wooden groan. All native CH4.
CreakFloorSound:
    db 3,$35,$c2, 5,$46,$b2, 5,$56,$a2, 6,$65,$72, 0
